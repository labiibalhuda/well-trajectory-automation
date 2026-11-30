from fastapi import HTTPException
import uuid
JOBS = {}
from fastapi import APIRouter
from backend.models.schemas import TrajectoryDesignRequest
from backend.core.solver import lateral_kop, trajectory_stations
from backend.core.solver import lateral_at_dip
from backend.core.solver import lateral_geometry
from backend.core.optimizer import pick_top3
from backend.core.optimizer import lhs_candidates
from backend.core.optimizer import summarize
from backend.core.optimizer import lhs_candidates, score_pool, pick_top3, distinct3
from backend.core.geodesy import latlon_to_utm

router = APIRouter()

@router.post("/api/optimize")
def optimize(req: TrajectoryDesignRequest):
    from fastapi import HTTPException
    if req.constraints.max_dls < req.constraints.min_bur:
        raise HTTPException(status_code=422, detail={
            "message": "Max DLS too low for min BUR",
            "suggested_max_dls": req.constraints.min_bur})
    tvd = req.lateral_only.target_tvd or (req.targets[0].tvd if req.targets else 2000.0)
    if req.constraints.hd_mode == "KNOWN" and req.constraints.known_hd_to_heel:
        need = _solve_bur_for_hd(tvd, req.constraints.known_hd_to_heel,
                                 req.constraints.min_bur, req.constraints.max_dls)
        if need is None:
            raise HTTPException(status_code=422, detail={
                "message": "Cannot reach the specified HD to Heel",
                "suggested_max_dls": round(req.constraints.max_dls * 1.5, 2)})
        req.constraints.min_bur = round(max(req.constraints.min_bur, need - 0.25), 2)
        req.constraints.max_dls = round(need + 0.25, 2)
    surf = req.surface
    if surf.mode == "LATLON" and surf.latitude is not None and surf.longitude is not None:
        se, sn, _ = latlon_to_utm(surf.latitude, surf.longitude)
        for t in req.targets:
            loc = t.location
            if loc.mode == "LATLON" and loc.latitude is not None and loc.longitude is not None:
                te, tn, _ = latlon_to_utm(loc.latitude, loc.longitude)
                loc.north, loc.east = tn - sn, te - se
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
    if azi is None and req.targets:
        loc = req.targets[0].location
        azi, _span = lateral_geometry({"north": 0, "east": 0},
                                      {"north": loc.north or 0, "east": loc.east or 0})
    azi = azi or 0.0
    for c in picked:
        c["stations"] = lateral_at_dip(c["kop"], c["bur"], c["td"], lat, dip, azi)
        c["hold_inc"] = dip
        c["azi"] = azi
    rkb = req.constraints.rkb_elevation
    for c in picked:
        for s in c.get("stations", []):
            s["tvd"] = s["tvd"] + rkb
    dip = req.lateral_only.reservoir_dip_inc or 90.0
    for c in picked:
        c["eob"] = c["kop"] + (90.0 / c["bur"]) * 30.0
        c["hold_inc"] = dip
        c["dor"] = 0.0
        c["azi"] = azi
        c["lat"] = lat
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
        out.append(sc)
    JOBS[jid] = out
    return {"job_id": jid, "candidates": out}

from fastapi.responses import Response
from backend.core.exporter import stations_to_csv

@router.get("/api/export/csv")
def export_csv():
    stations = [{"md": 0, "inc": 0, "azi": 0, "tvd": 0, "north": 0, "east": 0, "vs": 0, "dls": 0, "section_type": "vertical"}]
    return Response(stations_to_csv(stations), media_type="text/csv")

from backend.core.exporter import summary_md

@router.get("/api/export/md")
def export_md():
    return Response(summary_md("Well-01", []), media_type="text/markdown")

from backend.core.exporter import report_html

@router.get("/api/export/html")
def export_html():
    return Response(report_html("Well-01", []), media_type="text/html")

@router.get("/api/export/{job_id}/{rank}/csv")
def export_job_csv(job_id: str, rank: int):
    job = JOBS.get(job_id)
    if not job or rank < 1 or rank > len(job):
        raise HTTPException(status_code=404, detail="job or rank not found")
    return Response(stations_to_csv(job[rank - 1].get("stations", [])), media_type="text/csv")

from backend.core.exporter import summary_md_rank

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
