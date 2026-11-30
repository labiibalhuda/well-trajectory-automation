def pick_top3(cands):
    picks = []
    for key, rev in ((lambda c: c["td"], False), (lambda c: c["max_dls"], False), (lambda c: c["kop"], True)):
        rest = [c for c in cands if c not in picks]
        if rest:
            picks.append(max(rest, key=key) if rev else min(rest, key=key))
    while len(picks) < 3 and len(picks) < len(cands):
        for c in cands:
            if c not in picks:
                picks.append(c)
                break
    return picks[:3]

import numpy as np
from scipy.stats import qmc
from backend.core.solver import lateral_kop

def lhs_candidates(tvd, min_bur, max_dls, min_kop=150.0, n=64, seed=7):
    sampler = qmc.LatinHypercube(d=2, seed=seed)
    pts = sampler.random(n)
    burs = min_bur + pts[:, 0] * (max_dls - min_bur)
    out = []
    for bur in burs:
        kop, hd = lateral_kop(tvd, float(bur))
        if kop < min_kop:
            continue
        td = kop + (90.0 / bur) * 30.0 + 1000.0
        out.append({"td": td, "max_dls": float(bur), "kop": kop, "bur": float(bur), "hd": hd})
    return out

def polish(cands, key="td"):
    """Local refinement: nudge BUR slightly and keep the best by key."""
    best = min(cands, key=lambda c: c[key])
    out = list(cands)
    for d in (-0.05, 0.05):
        bur = best["bur"] + d
        if bur <= 0:
            continue
        kop = best["kop"]
        td = kop + (90.0 / bur) * 30.0 + 1000.0
        cand = dict(best, bur=bur, td=td, max_dls=bur)
        if cand not in out:
            out.append(cand)
    return out

def summarize(c, rank, labels=None):
    st = c.get("stations", [])
    cdl = sum(s.get("dls", 0) for s in st)
    n = max(1, len(st) - 1)
    label = (labels or ["Shortest Wellbore (Min TD)", "Smoothest Path (Min DLS)",
                        "Deepest Safe KOP (Balanced)"])[rank - 1]
    return {
        "rank": rank,
        "strategy_label": label,
        "summary_parameters": {
            "kop": c.get("kop", 0), "eob": c.get("eob", 0), "bur": c.get("bur", 0),
            "dor": c.get("dor", 0), "hold_inclination": c.get("hold_inc", 0),
            "target_azimuth": c.get("azi", 0), "hd_to_heel": c.get("hd", 0),
            "lateral_length": c.get("lat", 0), "td": c.get("td", 0),
            "final_tvd": st[-1]["tvd"] if st else 0,
            "max_dls": max((s.get("dls", 0) for s in st), default=0),
            "cumulative_dl": cdl, "tortuosity_index": round(cdl / n, 4),
            "fitness_score": c.get("score", 0)},
        "stations": st}

def score_pool(pool):
    """PLAN 6.3 Case C: attach normalized weighted score, lower is better."""
    if not pool:
        return []
    mx = lambda k: max(abs(c.get(k, 0.0)) for c in pool) or 1.0
    t, d, c_, k = mx("td"), mx("max_dls"), mx("cumulative_dl"), mx("kop")
    for c in pool:
        c["score"] = round(0.45 * c.get("td", 0) / t + 0.30 * c.get("max_dls", 0) / d
                           + 0.20 * c.get("cumulative_dl", 0) / c_
                           - 0.05 * c.get("kop", 0) / k, 6)
    return pool

def diverse(pool, want=3, dkop=25.0, dbur=0.25):
    """Greedy pick enforcing PLAN strategy-diversity separation in KOP or BUR."""
    out = []
    for c in sorted(pool, key=lambda x: x.get("score", 0)):
        if c in out:
            continue
        if all(abs(c["kop"] - o["kop"]) >= dkop or abs(c["bur"] - o["bur"]) >= dbur
               for o in out) or not out:
            out.append(c)
        if len(out) >= want:
            break
    return out

def distinct3(pool, dkop=25.0, dbur=0.25):
    """Pick 3 honoring PLAN 2.4 min-separation (KOP or BUR), strategy-seeded."""
    if len(pool) < 3:
        return list(pool)
    out = []
    seed = [min(pool, key=lambda c: c.get("td", 0)),
            min(pool, key=lambda c: c.get("max_dls", 0)),
            max(pool, key=lambda c: c.get("kop", 0))]
    for c in seed:
        if c not in out:
            out.append(c)
    for c in sorted(pool, key=lambda x: -abs(x["kop"] - out[0]["kop"])):
        if len(out) >= 3:
            break
        if c in out:
            continue
        if any(abs(c["kop"] - o["kop"]) < dkop and abs(c["bur"] - o["bur"]) < dbur
               for o in out):
            continue
        out.append(c)
    return out[:3]
