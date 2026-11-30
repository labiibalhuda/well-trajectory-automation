from fastapi.testclient import TestClient
from backend.main import app

c = TestClient(app)

def test_csv_export():
    r = c.get("/api/export/csv")
    assert r.status_code == 200
    assert "station_no" in r.text

def test_job_404():
    assert c.get("/api/export/none/1/csv").status_code == 404

def test_optimize_returns_stations():
    d = c.post("/api/optimize", json={}).json()
    assert len(d["candidates"]) == 3
    assert all(x.get("stations") for x in d["candidates"])

def test_target_coords_change_result():
    base = {"targets": [{"name": "Target 1",
                         "location": {"mode": "NE", "north": 800, "east": 0},
                         "tvd": 2000}],
            "constraints": {"max_dls": 3.0}}
    moved = {"targets": [{"name": "Target 1",
                          "location": {"mode": "NE", "north": 2500, "east": 900},
                          "tvd": 2000, "inclination": 30}],
             "constraints": {"max_dls": 3.0}}
    a = TestClient(app).post("/api/optimize", json=base).json()
    b = TestClient(app).post("/api/optimize", json=moved).json()
    fa = [(c["summary_parameters"]["kop"], c["summary_parameters"]["target_azimuth"]) for c in a["candidates"]]
    fb = [(c["summary_parameters"]["kop"], c["summary_parameters"]["target_azimuth"]) for c in b["candidates"]]
    assert fa != fb, "target north/east/azimuth had no effect on the result"
