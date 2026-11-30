# Checkpoint — 2026-11-29

## Verified state
- Server: **PID 2255679** on `0.0.0.0:8000`, relaunched via `keep_alive.py`
- Public: `http://43.133.153.116:8000` → health 200
- Tests: **19 passed** (+ `test_lateral_at_dip`, `test_score_pool_and_diverse`,
  `test_distinct3_separation`, `test_max_kop_and_hd_known`)
- Scenario matrix verified: baseline / KNOWN-HD / max_kop / RKB all correct,
  PLAN 2.4 separation (ΔKOP≥25 or ΔBUR≥0.25) satisfied in every case
- Job-scoped exports all 200: `/api/export/{job_id}/{rank}/{csv,md,html}`
- All endpoints 200: `/`, `/styles.css`, `/app.js`, `/vendor/plotly.min.js`,
  `/api/health`, `/api/optimize`, `/api/export/{csv,md,html}`
- 422 guard fires when `max_dls < min_bur` and returns `suggested_max_dls`
- `POST /api/optimize` returns PLAN §5.2 shape: `job_id`, per-candidate
  `rank`, `strategy_label`, `summary_parameters` (all 14 keys), `export_urls`,
  `stations` with `station_no` + `section_type`

## Implemented
- Phase 1: geodesy (UTM auto-zone, Lat/Lon→local N/E), min-curvature + integrate_survey
- Phase 2: J/lateral solver, `s_type_kop`, `chain_targets`, `clc_segment`,
  `trajectory_stations` (vertical→build→lateral)
- Phase 3: `lhs_candidates` (scipy LatinHypercube), `polish`, dedup Top-3 ranker
- Phase 4: CSV/MD/standalone-HTML exports (Plotly inlined, 4.5MB, offline-ok),
  job-id routes `/api/export/{job_id}/{rank}/{csv,md}`
- Phase 5: warm palette, header presets + unit switch, 3 numbered step cards,
  Option A/B target modes with `+ Add Target`, Unknown/Known HD toggle,
  Drilling Limits accordion, RKB + Well Name, 4 Plotly tabs, survey table
  (Station/Section + search), per-card CSV/MD/HTML links, click-to-highlight
- Phase 6: azimuth-wrap + zero-displacement tests, 422 guard, RKB offset,
  inline validation, "Apply Suggested Max DLS & Re-Run" banner

## Known remaining (the honest delta from PLAN)
1. Strategy labels are cosmetic: when two strategy winners coincide,
   `distinct3()` fills the 3rd slot by largest KOP spread, so r3 may be a
   gap-filler that no longer matches its "Deepest Safe KOP" label
2. `tolerance_radius` accepted but not enforced as a hit window
3. No welleng `sawaryn_analytical` closed-form use (own geometry + fallback wrapper)
4. Target `inclination` is read but still not used to bend the profile
   (azimuth and North/East now work — see below)

## Fixed: parameters that silently did nothing (reported by user)
Target `north`/`east` were accepted by the schema but consumed by nothing, so
editing them produced byte-identical output. Root cause: two enrichment blocks
in `optimize()` and the second one overwrote the derived values.
- `lateral_geometry()` derives bearing + span from the actual surface→target
  coordinates; azimuth now flows into stations and `target_azimuth`
- Removed the stale `azi = req.lateral_only.target_azimuth or 0.0` that clobbered it
- Regression test `test_target_coords_change_result` in `tests/test_api_exports.py`
- Verified live: north 2500/east 900 → azimuth 19.8° vs. north 800/east 0 → 0°

## Gotchas learned (do not regress)
- Write probe files to `/root/.hermes/cache/scratch`, never `/tmp` (Permission denied)
- Never launch two Claude Code jobs on the same file
- `--max-turns 4` for pure appends; `8-9` when the edit must locate an anchor
- Verify first line + line count after any full-file Replace
- Detach the server with `keep_alive.py`, not `python run.py` in-terminal