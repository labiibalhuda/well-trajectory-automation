from backend.core.solver import lateral_kop

def test_lateral_kop_90():
    kop, hd = lateral_kop(2000.0, 3.0)
    assert abs(kop - 1427.04) < 0.1
    assert abs(hd - 572.96) < 0.1

def test_require_min_kop():
    import pytest
    from backend.core.solver import require_min_kop
    assert require_min_kop(200.0) == 200.0
    with pytest.raises(ValueError):
        require_min_kop(10.0)

def test_s_type_kop_positive():
    from backend.core.solver import s_type_kop
    kop, hd = s_type_kop(2000.0, 3.0, 3.0, 60.0)
    assert kop > 150.0
    assert hd > 0

def test_lateral_at_dip():
    from backend.core.solver import lateral_at_dip
    st = lateral_at_dip(1427.0, 3.0, 3327.0, lateral_length=1000.0, dip=90.0)
    assert len(st) > 3
    assert abs(st[-1]["inc"] - 90.0) < 1e-9
    assert st[-1]["tvd"] > 1990

def test_max_kop_and_hd_known():
    from fastapi.testclient import TestClient
    from backend.main import app
    c = TestClient(app)
    base = {"lateral_only": {"enabled": True, "target_tvd": 2000,
                             "lateral_length": 1000}}
    mk = dict(base, constraints={"max_dls": 3.0, "min_bur": 1.0,
                                 "min_kop": 150, "max_kop": 600})
    r = c.post("/api/optimize", json=mk)
    assert r.status_code == 200
    assert all(cand["summary_parameters"]["kop"] <= 600 for cand in r.json()["candidates"])
    hk = dict(base, constraints={"max_dls": 3.0, "min_bur": 1.0,
                                "hd_mode": "KNOWN", "known_hd_to_heel": 573.0})
    assert c.post("/api/optimize", json=hk).status_code == 200
