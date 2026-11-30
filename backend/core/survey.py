import math
def min_curvature_step(md1, inc1, azi1, md2, inc2, azi2, l_norm=30.0):
    dmd = md2 - md1
    i1, i2, a1, a2 = map(math.radians, (inc1, inc2, azi1, azi2))
    cb = max(-1.0, min(1.0, math.cos(i2-i1) - math.sin(i1)*math.sin(i2)*(1-math.cos(a2-a1))))
    b = math.acos(cb)
    rf = 1.0 if b < 1e-7 else (2.0/b)*math.tan(b/2.0)
    dn = dmd/2*(math.sin(i1)*math.cos(a1)+math.sin(i2)*math.cos(a2))*rf
    de = dmd/2*(math.sin(i1)*math.sin(a1)+math.sin(i2)*math.sin(a2))*rf
    dt = dmd/2*(math.cos(i1)+math.cos(i2))*rf
    dls = 0.0 if dmd==0 else b*(180/math.pi)/dmd*l_norm
    return {"dN": dn, "dE": de, "dTVD": dt, "dls": dls, "beta": b, "rf": rf}

def integrate_survey(stations, l_norm=30.0):
    n = e = tvd = 0.0
    prev = stations[0]
    out = [{**prev, "north": 0.0, "east": 0.0, "tvd": 0.0, "dls": 0.0, "vs": 0.0}]
    for st in stations[1:]:
        s = min_curvature_step(prev["md"], prev["inc"], prev["azi"], st["md"], st["inc"], st["azi"], l_norm)
        n += s["dN"]; e += s["dE"]; tvd += s["dTVD"]
        out.append({**st, "north": n, "east": e, "tvd": tvd, "dls": s["dls"], "vs": (n*n+e*e)**0.5})
        prev = st
    return out
