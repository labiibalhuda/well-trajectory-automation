from fastapi import HTTPException
import uuid
import math
JOBS = {}
from fastapi import APIRouter
from backend.models.schemas import TrajectoryDesignRequest
from backend.core.solver import lateral_kop, trajectory_stations, lateral_at_dip, lateral_geometry
from backend.core.optimizer import lhs_candidates, score_pool, pick_top3, distinct3, summarize
from backend.core.geodesy import latlon_to_utm
from fastapi.responses import Response
from backend.core.exporter import stations_to_csv, summary_md, report_html, summary_md_rank

router = APIRouter()

@router.post("/api/optimize")
def optimize(req: TrajectoryDesignRequest):
    from fastapi import HTTPException
    if req.constraints.max_dls < req.constraints.min_bur:
        raise HTTPException(status_code=422, detail={
            "message": "Max DLS too low for min BUR",
            "suggested_max_dls": req.constraints.min_bur})
    surf = req.surface
    # Convert every target to offsets from the surface location. NE inputs are
    # project-grid coordinates; LATLON inputs are converted to the same local
    # UTM grid before offsets are calculated.
    if surf.mode == "LATLON" and surf.latitude is not None and surf.longitude is not None:
        se, sn, _ = latlon_to_utm(surf.latitude, surf.longitude)
        for target in req.targets:
            loc = target.location
            if loc.mode == "LATLON" and loc.latitude is not None and loc.longitude is not None:
                te, tn, _ = latlon_to_utm(loc.latitude, loc.longitude)
                loc.north, loc.east = tn - sn, te - se
            elif loc.north is not None and loc.east is not None:
                loc.north, loc.east = loc.north - sn, loc.east - se
    else:
        sn, se = surf.north or 0.0, surf.east or 0.0
        for target in req.targets:
            loc = target.location
            if loc.mode == "NE" and loc.north is not None and loc.east is not None:
                loc.north, loc.east = loc.north - sn, loc.east - se
            elif loc.mode == "LATLON" and loc.latitude is not None and loc.longitude is not None:
                te, tn, _ = latlon_to_utm(loc.latitude, loc.longitude)
                loc.north, loc.east = tn - sn, te - se

    if not req.lateral_only.enabled and req.targets:
        cands = _specified_target_candidates(req)
        if not cands:
            raise HTTPException(status_code=422, detail={
                "message": "No feasible trajectory found for the specified target(s). "
                           "Check target coordinates, TVD, inclination, KOP and BUR/DLS limits.",
                "hint": "For a vertical-to-hold profile, targets must be reachable within the selected build-rate range."
            })
        score_pool(cands)
        # A trajectory that actually reaches every specified waypoint must rank
        # ahead of a shorter but geometrically invalid profile.
        hit_candidates = [candidate for candidate in cands if candidate.get("within_tolerance")]
        miss_candidates = [candidate for candidate in cands if not candidate.get("within_tolerance")]
        ranked_pool = hit_candidates if len(hit_candidates) >= 3 else hit_candidates + miss_candidates
        picked = distinct3(ranked_pool, 25.0, 0.25)
        if len(picked) < 3:
            picked = picked + [candidate for candidate in ranked_pool if candidate not in picked]
        picked = picked[:3]
    else:
        tvd = req.lateral_only.target_tvd or 2000.0
        _d = min(req.lateral_only.reservoir_dip_inc or 90.0, 180.0)
        _s = math.sin(math.radians(_d)) or 1.0
        _need = req.constraints.min_kop + 180.0*30.0/(math.pi*req.constraints.max_dls)*_s
        if tvd < _need:
            raise HTTPException(status_code=422, detail={
                "message": "Target TVD too shallow for this profile.",
                "required_tvd": round(_need, 1),
                "suggested_max_dls": round(180.0*30.0*_s/(math.pi*max(tvd-req.constraints.min_kop,1.0)), 2)})
        if req.constraints.hd_mode == "KNOWN" and req.constraints.known_hd_to_heel:
            need = _solve_bur_for_hd(tvd, req.constraints.known_hd_to_heel,
                                     req.constraints.min_bur, req.constraints.max_dls)
            if need is None:
                raise HTTPException(status_code=422, detail={
                    "message": "Cannot reach the specified HD to Heel",
                    "suggested_max_dls": round(req.constraints.max_dls * 1.5, 2)})
            req.constraints.min_bur = round(max(req.constraints.min_bur, need - 0.25), 2)
            req.constraints.max_dls = round(need + 0.25, 2)
        lat = req.lateral_only.lateral_length or 1000.0
        pool = [c for c in lhs_candidates(tvd, req.constraints.min_bur,
                 req.constraints.max_dls, req.constraints.min_kop, n=48)
                if req.constraints.max_kop is None or c["kop"] <= req.constraints.max_kop]
        if len(pool) >= 3:
            cands = pool
        else:
            burs = [req.constraints.min_bur, req.constraints.max_dls]
            cands = []
            for bur in burs:
                kop, hd = lateral_kop(tvd, bur)
                td = kop + (90.0 / bur) * 30.0 + lat
                stations = trajectory_stations(kop, bur, td)
                cands.append({"td": td, "max_dls": bur, "kop": kop, "bur": bur, "hd": hd, "stations": stations})
            mid = (burs[0] + burs[1]) / 2.0
            kop, hd = lateral_kop(tvd, mid)
            td = kop + (90.0 / mid) * 30.0 + lat
            stations = trajectory_stations(kop, mid, td)
            cands.append({"td": td, "max_dls": mid, "kop": kop, "bur": mid, "hd": hd, "stations": stations})
        score_pool(cands)
        picked = distinct3(cands, 25.0, 0.25)
        if len(picked) < 3:
            picked = pick_top3(cands)
        dip = req.lateral_only.reservoir_dip_inc or 90.0
        azi = req.lateral_only.target_azimuth
        if azi is None:
            azi = 0.0
        for c in picked:
            c["stations"] = lateral_at_dip(c["kop"], c["bur"], c["td"], lat, dip, azi)
            c["hold_inc"] = dip
            c["azi"] = azi
        for c in picked:
            c["hit_error_m"] = float(_hit_error(c, req))
            c["within_tolerance"] = bool(c["hit_error_m"] <= 5.0)

    rkb = req.constraints.rkb_elevation
    for c in picked:
        for s in c.get("stations", []):
            s["tvd"] = s["tvd"] + rkb
    for c in picked:
        c["eob"] = c["kop"] + (90.0 / c["bur"]) * 30.0
        c["dor"] = 0.0
        c["lat"] = c.get("lat", req.lateral_only.lateral_length or 0.0)
    jid = uuid.uuid4().hex
    out = []
    for i, c in enumerate(picked, 1):
        for j, s in enumerate(c.get("stations", []), 1):
            s["station_no"] = j
            s.setdefault("section_type", "vertical" if s["md"] < c.get("kop", 0)
                         else ("build" if s["md"] < c.get("eob", c.get("kop", 0)) else "lateral"))
        sc = summarize(c, i)
        sc["export_urls"] = {"csv": f"/api/export/{jid}/{i}/csv",
                             "md": f"/api/export/{jid}/{i}/md",
                             "html": f"/api/export/{jid}/{i}/html"}
        sc["hit_error_m"] = c.get("hit_error_m", 0.0)
        sc["within_tolerance"] = c.get("within_tolerance", True)
        if "target_errors_m" in c:
            sc["target_errors_m"] = c["target_errors_m"]
        out.append(sc)
    JOBS[jid] = out
    return {"job_id": jid, "candidates": out}

@router.get("/api/export/csv")
def export_csv():
    stations = [{"md": 0, "inc": 0, "azi": 0, "tvd": 0, "north": 0, "east": 0, "vs": 0, "dls": 0, "section_type": "vertical"}]
    return Response(stations_to_csv(stations), media_type="text/csv")

@router.get("/api/export/md")
def export_md():
    return Response(summary_md("Well-01", []), media_type="text/markdown")

@router.get("/api/export/html")
def export_html():
    return Response(report_html("Well-01", []), media_type="text/html")

@router.get("/api/export/{job_id}/{rank}/csv")
def export_job_csv(job_id: str, rank: int):
    job = JOBS.get(job_id)
    if not job or rank < 1 or rank > len(job):
        raise HTTPException(status_code=404, detail="job or rank not found")
    return Response(stations_to_csv(job[rank - 1].get("stations", [])), media_type="text/csv")

@router.get("/api/export/{job_id}/{rank}/md")
def export_job_md(job_id: str, rank: int):
    job = JOBS.get(job_id)
    if not job or rank < 1 or rank > len(job):
        raise HTTPException(status_code=404, detail="job or rank not found")
    return Response(summary_md_rank("Well-01", job[rank - 1]), media_type="text/markdown")

@router.get("/api/export/{job_id}/{rank}/html")
def export_job_html(job_id: str, rank: int):
    job = JOBS.get(job_id)
    if not job or rank < 1 or rank > len(job):
        raise HTTPException(status_code=404, detail="job or rank not found")
    return Response(report_html("Well-01", [job[rank - 1]]), media_type="text/html")

def _specified_target_candidates(req):
    # shortcut: one vertical/build/hold plane; upgrade to segmented CLC for
    # non-collinear waypoints or targets that require changing inclination.
    """Build vertical -> constant-BUR -> hold candidates that hit the final target.

    Intermediate targets are checked against the resulting 3-D survey, so a
    multi-target plan is accepted only when the same well path passes them.
    """
    from backend.core.solver import build_displacements, lateral_at_dip
    targets = req.targets
    if not targets:
        return []
    final = targets[-1]
    north = final.location.north
    east = final.location.east
    if north is None or east is None:
        return []
    hd = math.hypot(north, east)
    azi = (math.degrees(math.atan2(east, north)) + 360.0) % 360.0 if hd else 0.0
    dip = final.inclination if final.inclination is not None else 90.0
    # A specified target azimuth takes precedence, but it must still geometrically
    # point toward the target within the target tolerance.
    if final.azimuth is not None:
        azi = final.azimuth
    c = req.constraints
    lo, hi = c.min_bur, c.max_dls
    if hi < lo:
        return []
    candidates = []
    samples = max(2, min(c.simulation_budget, 240))
    for j in range(samples + 1):
        bur = lo + (hi - lo) * j / samples
        build_md = dip * 30.0 / bur
        build_v, build_h = build_displacements(bur, dip)
        cos_dip, sin_dip = math.cos(math.radians(dip)), math.sin(math.radians(dip))
        if abs(sin_dip) < 1e-7:
            continue
        # Solve the target TVD and the build/hold geometry together. If the
        # resulting KOP violates the requested minimum, clamp KOP and preserve
        # target TVD; the miss is then reported rather than hidden.
        hold_from_hd = (hd - build_h) / sin_dip
        if abs(cos_dip) < 1e-7:
            hold_md = max(0.0, hold_from_hd)
            kop = final.tvd - build_v
        else:
            kop = final.tvd - build_v - max(0.0, hold_from_hd) * cos_dip
            if kop < c.min_kop:
                kop = c.min_kop
                hold_md = (final.tvd - kop - build_v) / cos_dip
            else:
                hold_md = max(0.0, hold_from_hd)
        if hold_md < -1e-6:
            continue
        hold_md = max(0.0, hold_md)
        if kop < c.min_kop or (c.max_kop is not None and kop > c.max_kop):
            continue
        td = kop + build_md + hold_md
        stations = lateral_at_dip(kop, bur, td, hold_md, dip, azi,
                                  step=c.station_interval)
        # lateral_at_dip returns offsets from surface; evaluate actual target hit.
        end = stations[-1]
        endpoint_error = math.sqrt((end["north"]-north)**2 +
                                   (end["east"]-east)**2 +
                                   (end["tvd"]-final.tvd)**2)
        waypoint_errors = []
        all_waypoints_hit = True
        for target in targets:
            tn, te = target.location.north, target.location.east
            if tn is None or te is None:
                all_waypoints_hit = False
                waypoint_errors.append(float("inf"))
                continue
            err = _distance_to_trajectory(stations, tn, te, target.tvd)
            waypoint_errors.append(err)
            nearest = min(stations, key=lambda st:
                (st["north"]-tn)**2 + (st["east"]-te)**2 + (st["tvd"]-target.tvd)**2)
            if err > target.tolerance_radius:
                all_waypoints_hit = False
            if target.inclination is not None and abs(nearest["inc"]-target.inclination) > 1.0:
                all_waypoints_hit = False
            if target.azimuth is not None:
                az_diff = abs((nearest["azi"]-target.azimuth+180.0) % 360.0 - 180.0)
                if az_diff > 1.0:
                    all_waypoints_hit = False
        if c.max_kop is not None and kop > c.max_kop:
            continue
        candidates.append({
            "td": td, "max_dls": bur, "kop": kop, "bur": bur,
            "hd": build_h, "stations": stations, "hold_inc": dip,
            "azi": azi, "lat": hold_md, "hit_error_m": endpoint_error,
            "target_errors_m": waypoint_errors,
            "within_tolerance": all_waypoints_hit
        })
    return candidates


def _distance_to_trajectory(stations, north, east, tvd):
    """Shortest 3-D distance to the piecewise-linear survey, not just a station."""
    point = (north, east, tvd)
    best = float("inf")
    for a, b in zip(stations, stations[1:]):
        av = (a["north"], a["east"], a["tvd"])
        bv = (b["north"], b["east"], b["tvd"])
        v = tuple(bv[i] - av[i] for i in range(3))
        w = tuple(point[i] - av[i] for i in range(3))
        vv = sum(x*x for x in v)
        t = 0.0 if vv == 0 else max(0.0, min(1.0, sum(w[i]*v[i] for i in range(3))/vv))
        d2 = sum((point[i] - (av[i] + t*v[i]))**2 for i in range(3))
        best = min(best, math.sqrt(d2))
    return best if len(stations) > 1 else float("inf")


def _solve_bur_for_hd(tvd, hd, min_bur, max_dls):
    """BUR in [min_bur, max_dls] whose lateral_kop HD best matches the request."""
    from backend.core.solver import lateral_kop
    best, best_gap = None, None
    bur = min_bur
    while bur <= max_dls:
        kop, got = lateral_kop(tvd, bur)
        gap = abs(got - hd)
        if best_gap is None or gap < best_gap:
            best, best_gap = bur, gap
        bur = round(bur + 0.05, 2)
    return best


def _hit_error(cand, req):
    """3D distance from the terminal station to the requested target, metres."""
    st = cand.get("stations") or []
    if not st:
        return 0.0
    last = st[-1]
    tgt = req.targets[0] if req.targets else None
    tvd = (req.lateral_only.target_tvd if req.lateral_only.enabled
           else (tgt.tvd if tgt else last["tvd"]))
    dt = last["tvd"] - tvd
    dn = de = 0.0
    if tgt and tgt.location and tgt.location.north is not None:
        dn = last["north"] - tgt.location.north
        de = last["east"] - tgt.location.east
    return (dn * dn + de * de + dt * dt) ** 0.5
