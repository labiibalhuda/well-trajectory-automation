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



def test_specified_target_is_hit_and_surface_offsets_are_applied():
    payload = {
        "surface": {"mode": "NE", "north": 100, "east": 50},
        "targets": [{"location": {"mode": "NE", "north": 1100, "east": 50},
                     "tvd": 2000, "tolerance_radius": 5}],
        "constraints": {"min_kop": 150, "min_bur": 1, "max_dls": 3}
    }
    response = c.post("/api/optimize", json=payload)
    assert response.status_code == 200
    best = response.json()["candidates"][0]
    assert best["within_tolerance"] is True
    assert best["hit_error_m"] <= 5


def test_aligned_intermediate_and_final_targets_are_checked():
    payload = {
        "targets": [
            {"name": "Heel", "location": {"mode": "NE", "north": 700, "east": 0},
             "tvd": 2000, "tolerance_radius": 5},
            {"name": "TD", "location": {"mode": "NE", "north": 1000, "east": 0},
             "tvd": 2000, "tolerance_radius": 5}
        ],
        "constraints": {"min_kop": 150, "min_bur": 1, "max_dls": 3}
    }
    response = c.post("/api/optimize", json=payload)
    assert response.status_code == 200
    assert response.json()["candidates"][0]["within_tolerance"] is True
    assert max(response.json()["candidates"][0]["target_errors_m"]) <= 5
