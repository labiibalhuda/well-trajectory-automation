# Automated 3D Well Trajectory Design & Optimization System

A 100% local, offline-capable web app that designs and optimizes 3D directional
wellbore trajectories. One command launches a FastAPI server on
`http://127.0.0.1:8000` and opens the browser.

Built to the spec in [`PLAN.md`](PLAN.md), following the repository roles
mapped in its section 3.

---

## Quick start

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py
```

Then open <http://127.0.0.1:8000>. No Node, no bundler, no internet required —
Plotly is bundled in `frontend/vendor/`.

---

## What it does

| Area | Details |
|---|---|
| **Geodesy** | Auto UTM zone from Lat/Lon (pyproj), local N/E origin shift, RKB datum |
| **Survey math** | Minimum curvature interpolation, DLS, vertical section |
| **Solver** | J-type, S-type, dipping lateral, specified-target vertical/build/hold solving, station lists |
| **Optimizer** | Latin Hypercube sampling over (KOP, BUR), normalized multi-objective scoring, Top-3 selection with strategy separation |
| **UI** | Warm "1-look" 3-step layout, presets, Option A/B target modes, Unknown/Known HD, metric/imperial input and result conversion, 4 Plotly tabs, survey table |
| **Exports** | CSV survey, Markdown summary, standalone HTML report (Plotly inlined, opens offline in any browser) |
| **Edge cases** | Infeasible-DLS 422 with suggested BUR, azimuth wrap-around, zero-displacement vertical wells |

---

## Layout

```
backend/core/    geodesy · survey · solver · optimizer · exporter
backend/api/     /api/optimize, /api/export/{csv,md,html}
frontend/        index.html · styles.css · app.js · vendor/plotly.min.js
tests/           22 pytest cases (geodesy, survey, solver, optimizer, api)
```

---

## Run the tests

```bash
.venv/bin/pytest -q tests/
```

---

## Current state

Verified: **22 tests pass**; all endpoints 200; candidate spread honors the
PLAN section 2.4 separation rule (ΔKOP ≥ 25 m or ΔBUR ≥ 0.25 °/30m).
See [`CHECKPOINT.md`](CHECKPOINT.md) for the verified state and the remaining deltas.

---

## Credits & references

Core algorithms and the overall architecture follow these open-source projects,
each mapped to a distinct role in `PLAN.md` section 3:

| Reference | Role used here |
|---|---|
| [`asad1947/WellPathOptimizer`](https://github.com/asad1947/WellPathOptimizer) | Optimisation & simulation engine, multi-variable parameterisation, cost scoring — **primary reference** |
| [`jonnymaserati/welleng`](https://github.com/jonnymaserati/welleng) | 3D survey physics, Curve-Hold-Curve connectors, tortuosity metrics |
| [`pro-well-plan/well_profile`](https://github.com/pro-well-plan/well_profile) | Parametric J/S/Horizontal profiles and DLS-coloured plotting |
| [`Open-Source-Drilling-Community/Trajectory`](https://github.com/Open-Source-Drilling-Community/Trajectory) | Minimum curvature reference used for benchmark verification |
| [`aliakseis/WellTrajectoryCalculator`](https://github.com/aliakseis/WellTrajectoryCalculator) | Survey table and directional summary formatting |
| [`ashhorsman/trajectory-planner`](https://github.com/ashhorsman/trajectory-planner) | Multi-target waypoint chaining and interactive flow |

Thanks to the authors of those projects for publishing this work.

---

## License

MIT, except bundled third-party assets which keep their own licences
(Plotly in `frontend/vendor/` is MIT). The reference projects above are
MIT / Apache-2.0 by their respective authors.