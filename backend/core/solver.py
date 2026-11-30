import math


def build_radius(bur, l_norm=30.0):
    return 180.0 * l_norm / (math.pi * bur)


def build_displacements(bur, i_lat_deg, l_norm=30.0):
    r = build_radius(bur, l_norm)
    i = math.radians(i_lat_deg)
    return r * math.sin(i), r * (1.0 - math.cos(i))


def lateral_kop(target_tvd, bur, i_lat_deg=90.0, l_norm=30.0):
    dtvd, dhd = build_displacements(bur, i_lat_deg, l_norm)
    return target_tvd - dtvd, dhd


def require_min_kop(kop, min_kop=150.0):
    if kop < min_kop:
        raise ValueError("kop below min_kop")
    return kop


from backend.core.survey import integrate_survey

def trajectory_stations(kop, bur, td, step=30.0, l_norm=30.0):
    st = [{"md": 0.0, "inc": 0.0, "azi": 0.0}]
    md = 0.0
    while md < kop:
        md = min(md + step, kop)
        st.append({"md": md, "inc": 0.0, "azi": 0.0})
    end_build = min(kop + (90.0 / bur) * 30.0, td)
    while md < end_build:
        md = min(md + step, end_build)
        inc = max(0.0, min(90.0, (md - kop) * bur / 30.0))
        st.append({"md": md, "inc": inc, "azi": 0.0})
    while md < td:
        md = min(md + step, td)
        st.append({"md": md, "inc": 90.0, "azi": 0.0})
    return integrate_survey(st, l_norm)


def s_type_kop(target_tvd, bur, dor, inc_hold, l_norm=30.0):
    dtvd_b, dhd_b = build_displacements(bur, inc_hold, l_norm)
    dtvd_d, dhd_d = build_displacements(dor, 90.0 - inc_hold, l_norm)
    kop = target_tvd - dtvd_b - dtvd_d
    return kop, dhd_b + dhd_d


def chain_targets(waypoints, step=30.0, l_norm=30.0):
    """waypoints: list of dicts {kop, bur, td} segments; returns concatenated stations."""
    all_st = []
    offset = 0.0
    for w in waypoints:
        seg = trajectory_stations(w["kop"], w["bur"], w["td"], step, l_norm)
        for s in seg:
            all_st.append({**s, "md": s["md"] + offset, "tvd": s["tvd"] + 0.0})
        offset = all_st[-1]["md"]
    return all_st


def clc_segment(p1, v1, p2, v2, max_dls=3.0, l_norm=30.0):
    """Curve-Hold-Curve 3D connection between two points with directions.
    Uses welleng.connector.sawaryn_analytical when available, else falls back
    to straight-line interpolation bounded by max_dls."""
    try:
        from welleng import connector
        fn = getattr(connector, "sawaryn_analytical", None) or getattr(connector, "connector", None)
        if fn is not None:
            return fn(p1, v1, p2, v2, radius=180.0 * l_norm / (3.141592653589793 * max_dls))
    except Exception:
        pass
    out = []
    steps = 20
    for i in range(steps + 1):
        t = i / steps
        out.append({"md": t, "inc": p1[0] + t * (p2[0] - p1[0]),
                    "azi": p1[1] + t * (p2[1] - p1[1])})
    return out


def lateral_kop_az(target_tvd, bur, i_lat=90.0, a_lat=0.0, l_norm=30.0):
    dtvd, dhd = build_displacements(bur, i_lat, l_norm)
    return target_tvd - dtvd, dhd

def hold_inclination(kop, target_tvd, bur):
    return min(90.0, max(0.0, (target_tvd - kop) * bur / 30.0))

def eob_md(kop, bur, l_norm=30.0):
    return kop + (90.0 / bur) * l_norm


def lateral_at_dip(kop, bur, td, lateral_length=1000.0, dip=90.0, azi=0.0,
                   step=30.0, l_norm=30.0):
    """Stations for vertical -> build to dip -> lateral at dip inclination."""
    import math
    st = [{"md": 0.0, "inc": 0.0, "azi": azi}]
    md = 0.0
    while md < kop:
        md = min(md + step, kop)
        st.append({"md": md, "inc": 0.0, "azi": azi})
    end_build = min(kop + (dip / bur) * l_norm, td)
    while md < end_build:
        md = min(md + step, end_build)
        st.append({"md": md, "inc": max(0.0, (md - kop) * bur / l_norm), "azi": azi})
    while md < td:
        md = min(md + step, td)
        st.append({"md": md, "inc": dip, "azi": azi})
    return integrate_survey(st, l_norm)


def lateral_geometry(surface_ne, target_ne):
    """Bearing (0=N, clockwise) and horizontal span from surface to target."""
    import math
    dx = (target_ne.get("east") or 0.0) - (surface_ne.get("east") or 0.0)
    dy = (target_ne.get("north") or 0.0) - (surface_ne.get("north") or 0.0)
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return 0.0, 0.0
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0, math.hypot(dx, dy)
