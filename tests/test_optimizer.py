from backend.core.optimizer import pick_top3

def test_pick_top3():
    cands = [
        {"td": 3000, "max_dls": 3.0, "kop": 200},
        {"td": 3100, "max_dls": 1.5, "kop": 180},
        {"td": 3200, "max_dls": 2.0, "kop": 400},
    ]
    out = pick_top3(cands)
    assert out[0]["td"] == 3000
    assert out[1]["max_dls"] == 1.5
    assert out[2]["kop"] == 400

def test_lhs_candidates():
    from backend.core.optimizer import lhs_candidates
    pool = lhs_candidates(2000.0, 1.0, 3.0, min_kop=150.0, n=32, seed=3)
    assert len(pool) >= 3
    assert all(c["kop"] >= 150.0 for c in pool)
    assert all(1.0 <= c["bur"] <= 3.0 for c in pool)

def test_score_pool_and_diverse():
    from backend.core.optimizer import score_pool, diverse
    pool = [
        {"td": 3300, "max_dls": 3.0, "cumulative_dl": 90, "kop": 1423, "bur": 3.0},
        {"td": 3966, "max_dls": 1.0, "cumulative_dl": 30, "kop": 307, "bur": 1.0},
        {"td": 3320, "max_dls": 2.5, "cumulative_dl": 60, "kop": 1300, "bur": 2.5},
    ]
    score_pool(pool)
    assert all("score" in c for c in pool)
    out = diverse(pool, 3, dkop=25.0, dbur=0.25)
    assert len(out) <= 3
    for a, b in zip(out, out[1:]):
        assert abs(a["kop"] - b["kop"]) >= 25.0 or abs(a["bur"] - b["bur"]) >= 0.25

def test_distinct3_separation():
    from backend.core.optimizer import distinct3
    pool = [{"td": 3300, "max_dls": 3.0, "kop": 1470, "bur": 3.24, "score": 0.1},
            {"td": 3305, "max_dls": 3.0, "kop": 1468, "bur": 3.23, "score": 0.2},
            {"td": 3966, "max_dls": 1.0, "kop": 307, "bur": 1.0, "score": 0.3},
            {"td": 3320, "max_dls": 2.5, "kop": 1300, "bur": 2.5, "score": 0.4}]
    out = distinct3(pool, dkop=25.0, dbur=0.25)
    assert len(out) == 3
    for a, b in zip(out, out[1:]):
        assert abs(a["kop"] - b["kop"]) >= 25.0 or abs(a["bur"] - b["bur"]) >= 0.25
