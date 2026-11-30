# Automated 3D Well Trajectory Design & Optimization System — Master Implementation Plan

> **Target Execution Environment:** Claude Code (CLI / Agentic Coding Workflow)  
> **Deployment Model:** 100% Local Web Application (`http://127.0.0.1:8000`, Auto-Launched in Browser, Offline-Capable)  
> **Primary Reference:** `asad1947/WellPathOptimizer`  
> **Supporting References:** `jonnymaserati/welleng`, `pro-well-plan/well_profile`, `Open-Source-Drilling-Community/Trajectory`, `aliakseis/WellTrajectoryCalculator`, `ashhorsman/trajectory-planner`

---

## 1. Executive Summary & Local-First Web Architecture

This document defines the complete engineering specification, mathematical solver architecture, UI/UX design system, and phased build roadmap for an **Automated Well Trajectory Design & Optimization Local Web Application**.

### 1.1 Local Execution & Zero-Friction Setup
- **Single-Command Launch (`python run.py`):** Starts a local FastAPI (`uvicorn`) server on `http://127.0.0.1:8000` and automatically opens the user's default web browser once the server is ready.
- **Zero Node/npm Build Step:** The frontend is built with clean, modular HTML5, CSS3, and Vanilla ES6+ JavaScript served directly by FastAPI, eliminating frontend bundler errors during Claude Code execution and debugging.
- **100% Offline-Ready 3D Visualization:** Bundles `plotly.min.js` locally inside `frontend/vendor/plotly.min.js` so interactive 3D wellbore trajectories, vertical sections, plan views, and dogleg plots render instantly without internet access.
- **Dual Output Experience (Live Browser + Local File Downloads):**
  1. **Live Interactive Workspace (`localhost:8000`):** Immediate visual comparison of the **Top 3 Optimal Candidates**, interactive 3D trajectory inspection, and station-by-station survey previews.
  2. **One-Click Local Exports (`Downloads/`):**
     - **`.csv` Survey Table:** Clean directional survey (`MD, Inc, Azi, TVD, North, East, VS, DLS, Section`).
     - **`.md` Engineering Design Summary:** Structured technical report with candidate comparisons, datum/CRS metadata, and key directional milestones (`KOP`, `EOB`, `BUR`, `DOR`, `Hold Inc`, `Target Azi`, `HD to Heel`, `TD`, `Max DLS`, `Tortuosity`).
     - **Standalone `.html` Visual Report:** Self-contained single-file HTML report embedding the Top 3 comparison table and interactive Plotly 3D/2D charts so stakeholders can double-click and view results offline without running Python.

---

## 2. Gap Analysis: Missing Engineering & Computational Elements

To ensure every generated trajectory is physically drillable, geodetically accurate, and mathematically well-posed across all input combinations, the system addresses seven core domain requirements:

### 2.1 Geodetic CRS, Vertical Datum (`RKB`), & Unit Normalization
1. **Auto-UTM Geodetic Projection (`pyproj`):** When `Lat/Lon` (`WGS84 / EPSG:4326`) is entered instead of local `North/East`, the backend automatically detects the local UTM zone ($\text{zone} = \lfloor (\text{lon} + 180) / 6 \rfloor + 1$, `EPSG:326xx` North or `EPSG:327xx` South) and transforms coordinates into true metric Northing/Easting rather than using inaccurate flat-earth approximations.
2. **Vertical Datum (`RKB` Elevation):** Supports optional Rotary Kelly Bushing (`RKB`) elevation offset (default $0.0\text{ m}$) so surface elevation, casing shoes, `KOP`, and target `TVD` share a consistent vertical reference.
3. **Metric / Imperial Normalization:** Normalizes all inputs internally to SI (`meters`, `degrees`, `deg/30m`) and converts cleanly for `Imperial` (`feet`, `deg/100ft`) users in both the UI and exported files.

### 2.2 Mechanical & Drilling Constraints (Preventing Undrillable Paths)
1. **Maximum Dogleg Severity (`Max DLS`) & Minimum `BUR`:** Enforces a hard upper curvature bound (default $3.0^\circ/30\text{m}$ for conventional steerable assemblies, configurable up to $12.0^\circ/30\text{m}$) so the optimizer never picks a mathematically short trajectory with undrillable doglegs.
2. **Minimum & Maximum `KOP` (`Min KOP` / `Max KOP`):** Prevents kicking off inside shallow unconsolidated formations or above the surface casing shoe (default $\text{Min KOP} = 150\text{ m TVD}$).
3. **Automatic Profile Selection (`J-Type`, `S-Type`, `Horizontal / Build-Hold-Build`):**
   - **J-Type (`Vertical -> Build -> Hold`):** Single target with unconstrained entry inclination.
   - **S-Type (`Vertical -> Build -> Hold -> Drop`):** Single target specifying near-vertical entry (e.g., $\text{Inc} = 0^\circ$), automatically computing Drop-Off Rate (`DOR`).
   - **Horizontal / Multi-Target (`Vertical -> Build -> Tangent -> Landing Build -> Lateral`):** Sequential chaining through `Target 1 (Heel) -> Target 2 -> Target 3...`.
4. **Target Hit Tolerance Window:** Accepts a configurable geosteering hit radius (default $\pm 5.0\text{ m}$) so 3D multi-target chains remain feasible without failing on sub-millimeter floating-point residuals.

### 2.3 Resolving Underdetermined Input Modes
1. **"Unknown Target (Known Lateral Length)" Mode:** When target coordinates are unknown and only **Lateral Section Length ($L_{\text{lat}}$)** is entered, the UI captures (with sensible defaults):
   - **Target TVD** at Heel (*required*).
   - **Reservoir Dip Inclination ($I_{\text{lat}}$):** Defaults to $90.0^\circ$ (flat horizontal), editable for dipping beds ($60^\circ\text{--}120^\circ$).
   - **Target Azimuth ($A_{\text{lat}}$):** Optional. If entered, builds directly along that azimuth; if left blank, defaults to $0^\circ$ (North) for 2D vertical-plane design or sweeps $0^\circ\text{--}360^\circ$ when paired with multi-azimuth search.
2. **"Unknown Horizontal Displacement to Heel (`HD`)" Mode:**
   - When `HD to Heel` is **Known**, the trajectory is constrained to intersect that exact heel offset.
   - When `HD to Heel` is **Unknown**, the optimizer runs a **Latin Hypercube Sampling (LHS) batch simulation + local numerical refinement** across feasible $(\text{KOP}, \text{BUR})$ pairs, computing the resulting `HD to Heel` dynamically for each valid path and ranking the Top 3 candidates.

### 2.4 Top-3 Candidate Strategy Diversity
Rather than returning three nearly identical wells differing by $0.5\text{ m}$ in `KOP`, the ranker enforces **Strategy Diversity** across distinct engineering trade-offs:
- **Candidate #1 — Minimum Total Measured Depth (`Min TD`):** Shortest total wellbore length meeting all `Max DLS` and target bounds (lowest rig time & drilling cost).
- **Candidate #2 — Smoothest Borehole (`Lowest Peak DLS & Tortuosity`):** Minimizes peak `DLS` and cumulative dogleg ($\sum \text{DL}$), reducing torque, drag, and casing wear risk.
- **Candidate #3 — Deepest Safe KOP (`Balanced Trade-Off`):** Maximizes vertical section length (`deepest safe KOP`) for shallow anti-collision clearance while keeping `TD` and `DLS` within $10\%$ of optimal.

---

## 3. Reference Repository Mapping Strategy

Each reference repository is assigned a clean, non-overlapping role in the codebase:

| Reference Repository | Assigned Architectural Role | Specific Components / Patterns Used |
| :--- | :--- | :--- |
| **`asad1947/WellPathOptimizer`** *(Main Ref)* | **Optimization & Simulation Engine** | Multi-variable parameterization (`KOP`, `BUR`, `Hold Angle`, `DOR`), constrained search loop for unknown `HD`, and composite cost scoring. |
| **`jonnymaserati/welleng`** | **Core 3D Trajectory & Survey Physics** | `welleng.connector` (`sawaryn_analytical` closed-form Curve-Hold-Curve 3D solver), `welleng.survey.Survey` (Minimum Curvature interpolation), and tortuosity metrics. |
| **`pro-well-plan/well_profile`** | **Parametric Profile Templates & Visuals** | High-level `J`, `S`, and `Horizontal` parametric builders (`kop`, `eob`, `build_angle`) and DLS-colored 3D trajectory plotting. |
| **`Open-Source-Drilling-Community/Trajectory`** | **Minimum Curvature Reference & QA** | Standard Minimum Curvature equations ($\beta$, Ratio Factor $RF$) used for independent `pytest` benchmark verification. |
| **`aliakseis/WellTrajectoryCalculator`** | **Survey Table & Summary Formatting** | Standard station table structure (`MD, Inc, Azi, TVD, N, E, VS, DLS`) and directional summary output blocks. |
| **`ashhorsman/trajectory-planner`** | **Multi-Target Chaining & Interactive Flow** | Sequential waypoint chaining (`Surface -> Target 1 -> Target 2 -> Target 3`) and interactive parameter-to-3D-chart workflow. |

---

## 4. UI/UX Specification: Warm Aesthetic & "1-Look, 1-Attempt" Usability

The frontend (`frontend/index.html`, `frontend/styles.css`, `frontend/app.js`) must be engineered so **any user—whether a senior directional driller, geologist, or first-time reviewer—understands the entire workflow in 1 look and generates a valid Top-3 trajectory result on their very first attempt**.

### 4.1 Warm, Professional Color Palette & Typography
Avoid harsh pure-black (`#000000`) or sterile hospital-white interfaces. Use a warm, high-contrast editorial-engineering palette inspired by sunlit sandstone, architectural drafting paper, terracotta, and deep slate-teal:

```css
:root {
  /* Warm Surface & Canvas Hierarchy */
  --bg-canvas: #FAF7F2;           /* Warm Alabaster / Drafting Paper background */
  --bg-surface: #FFFFFF;          /* Crisp Ivory elevated cards & panels */
  --bg-subtle: #F3EDE2;           /* Warm Sand secondary containers & table headers */
  --bg-hover: #EBE2D3;            /* Soft Limestone interactive hover state */

  /* Warm Borders & Dividers */
  --border-subtle: #E6DDD0;       /* Gentle card & input borders */
  --border-strong: #CFC2AF;       /* Focused input & active divider borders */

  /* High-Contrast Warm Typography */
  --text-primary: #231F1C;        /* Deep Espresso Charcoal (WCAG AAA contrast) */
  --text-secondary: #5C534A;      /* Warm Umber for labels & descriptions */
  --text-muted: #8A7F73;          /* Muted Taupe for units & helper hints */

  /* Brand & Engineering Accents */
  --accent-primary: #C85A32;      /* Terracotta / Burnt Sienna (Primary CTA & Candidate #1) */
  --accent-primary-hover: #AE4823;/* Deep Terracotta hover */
  --accent-secondary: #2A6F68;    /* Deep Mineral Teal (Candidate #2 & 3D Section Accent) */
  --accent-tertiary: #C98A2C;     /* Warm Ochre / Amber Gold (Candidate #3 & Target Markers) */

  /* Semantic Status Colors */
  --status-success-bg: #E8F3EE;
  --status-success-text: #236348;
  --status-warning-bg: #FDF3E3;
  --status-warning-text: #9A6016;
  --status-error-bg: #FCECEB;
  --status-error-text: #A8322D;

  /* Typography & Radii */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, monospace;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --shadow-card: 0 2px 8px rgba(35, 31, 28, 0.05), 0 1px 2px rgba(35, 31, 28, 0.04);
}
```

- **Tabular Numerals (`font-variant-numeric: tabular-nums`):** Applied to all depth, inclination, azimuth, and coordinate readouts so numbers align cleanly vertically.

### 4.2 Layout Architecture: "1-Look" Split-Screen Dashboard
1. **Top Header Bar (`64px` height):**
   - **Left:** Application title + concise subtitle (*"Automated 3D Directional Wellbore Trajectory Designer"*).
   - **Center/Right — 1-Click Scenario Presets (Guarantees 1-Attempt Success):** Three warm pill buttons that immediately load realistic, pre-validated field examples into the form:
     - `Preset 1: Horizontal Pad Well (Unknown HD)` *(Pre-loaded on initial page open so users can click Run immediately!)*
     - `Preset 2: Multi-Target Directional (Targets 1 -> 2 -> 3)`
     - `Preset 3: Lateral-Only Mode (Unknown Target)`
   - **Far Right — Global Unit Pill Switch:** `[ Metric (m, °/30m) | Imperial (ft, °/100ft) ]` that converts labels and default values smoothly.

2. **Left Control Rail (`420px` fixed width on desktop, stacked on mobile) — 3 Numbered Visual Cards:**
   Organized into **3 clear numbered steps** with progressive disclosure so the screen is never cluttered:
   - **Step 1: Surface Location**
     - Segmented toggle: `[ Local North / East ]` vs `[ Lat / Lon (WGS84) ]`
     - Clean 2-column inputs with inline unit badges (`m` or `deg`) and optional `Well Name` / `RKB Elevation` (collapsed under *"Optional Datum"*).
   - **Step 2: Target Definition**
     - Clear 2-option mode cards:
       - **Option A — Specific Target(s) (`Target 1, 2, 3...`):** Shows Target 1 card with `North/East` (or `Lat/Lon`), `Target TVD`, and side-by-side optional `Inc (°)` / `Azi (°)` labeled *"Auto if blank"*. Includes a prominent `+ Add Target Waypoint` button and clean `×` remove buttons for Targets 2+.
       - **Option B — Unknown Target (Known Lateral Length):** Replaces target coordinates with 3 crystal-clear inputs: `Lateral Section Length` (required), `Target TVD` (required), `Reservoir Dip Inc` (default `90.0°`), and `Target Azimuth` (optional, *"Auto if blank"*).
   - **Step 3: KOP & Horizontal Displacement (`HD to Heel`)**
     - Segmented toggle: `[ Unknown HD (Auto-Simulate KOP) ]` vs `[ Known HD to Heel ]`
       - When **Unknown HD** is active, displays an informative warm banner: *"Engine will simulate feasible KOP & BUR pairs to find the Top 3 optimal trajectories."*
       - When **Known HD** is active, reveals the `HD to Heel` numeric input.
     - **Collapsible Accordion (`Drilling Limits & Solver Settings` — closed by default with summary pill `Max DLS: 3.0°/30m · Min KOP: 150m`):** Keeps advanced bounds (`Min KOP`, `Max DLS`, `Min BUR`, `Tolerance`, `Simulation Runs`) accessible in 1 click without intimidating first-time users.
   - **Sticky Primary Action Button at Bottom of Rail:**
     - Full-width warm Terracotta CTA button: **`Generate Top 3 Trajectories`** (with live loading spinner and progress indicator during simulation).

3. **Right Results Workspace (`1fr` fluid width):**
   - **Section A — Top-3 Candidate Decision Cards (3-Column Grid):**
     - Displays **Candidate #1 (Terracotta badge)**, **Candidate #2 (Teal badge)**, and **Candidate #3 (Ochre badge)** side by side.
     - Each card shows at a glance:
       - **Rank & Plain-English Strategy Title:** e.g., `#1 · Shortest Wellbore (Min TD)`, `#2 · Smoothest Path (Min DLS)`, `#3 · Deepest Safe KOP`
       - **6 Headline KPIs in a clean 2x3 mini-grid:** `KOP`, `BUR`, `TD`, `HD to Heel`, `Max DLS`, `Hold Inc`
       - **Card Footer Actions:**
         - Clicking anywhere on a card highlights its trajectory boldly in the 3D/2D charts and loads its survey table below.
         - Three compact icon-labeled download buttons right on every card: **`CSV`**, **`MD`**, **`HTML`**.
   - **Section B — Interactive Visualization Panel (Tabbed View):**
     - Clean tab bar: `[ 3D Trajectory ]` · `[ Vertical Section (TVD vs VS) ]` · `[ Plan View (N vs E) ]` · `[ Dogleg Severity (DLS vs MD) ]`
     - Plots all 3 candidates simultaneously (Terracotta `#C85A32`, Teal `#2A6F68`, Ochre `#C98A2C`) with Target spheres/markers and `KOP`/`EOB` annotations.
   - **Section C — Expandable Survey Station Table (`Selected Candidate`):**
     - Clean tabular survey viewer (`Station, MD, Inc, Azi, TVD, North, East, VS, DLS, Section`) with search/scroll and top-right export buttons.

### 4.3 "1-Attempt" Error Prevention Guardrails
- **Real-Time Inline Validation:** Before the user even clicks `Generate`, validate numeric bounds in JavaScript (e.g., if `Min KOP >= Target TVD`, highlight the field in soft warm coral with an exact plain-English fix: *"Min KOP (600 m) must be shallower than Target TVD (500 m)"*).
- **Actionable Backend Error Cards:** If `Max DLS` is physically too tight to reach the target depth/offset, display a warm amber advisory banner explaining the exact minimum required `BUR` (e.g., *"Target cannot be reached within Max DLS 1.5°/30m. Increase Max DLS to at least 3.45°/30m or reduce target offset."*) with a **1-Click "Apply Suggested Max DLS & Re-Run"** button.

---

## 5. Input & Output Data Contracts (Pydantic Models)

Implement in `backend/models/schemas.py`:

### 5.1 Input Schema (`TrajectoryDesignRequest`)
```python
from typing import List, Optional, Literal
from pydantic import BaseModel, Field

class CoordinatePoint(BaseModel):
    mode: Literal["NE", "LATLON"] = "NE"
    north: Optional[float] = None       # meters (or ft if unit_system="imperial")
    east: Optional[float] = None        # meters (or ft)
    latitude: Optional[float] = None    # decimal degrees (-90 to 90)
    longitude: Optional[float] = None   # decimal degrees (-180 to 180)

class TargetInput(BaseModel):
    name: str = "Target 1"
    location: CoordinatePoint
    tvd: float = Field(..., gt=0, description="True Vertical Depth at target")
    inclination: Optional[float] = Field(None, ge=0, le=180, description="Optional entry inclination (deg)")
    azimuth: Optional[float] = Field(None, ge=0, lt=360, description="Optional entry azimuth (deg)")
    tolerance_radius: float = Field(5.0, ge=0, description="Allowable hit tolerance")

class LateralOnlyConfig(BaseModel):
    enabled: bool = False
    lateral_length: Optional[float] = Field(None, gt=0, description="Required horizontal/lateral section length")
    target_tvd: Optional[float] = Field(None, gt=0, description="Reservoir TVD at Heel")
    reservoir_dip_inc: float = Field(90.0, ge=60, le=120, description="Lateral inclination (90 = flat horizontal)")
    target_azimuth: Optional[float] = Field(None, ge=0, lt=360, description="Optional lateral azimuth; defaults/sweeps if None")

class DrillingConstraints(BaseModel):
    unit_system: Literal["metric", "imperial"] = "metric"
    rkb_elevation: float = 0.0
    min_kop: float = Field(150.0, ge=0)
    max_kop: Optional[float] = None
    max_dls: float = Field(3.0, gt=0, description="deg/30m (metric) or deg/100ft (imperial)")
    min_bur: float = Field(1.0, gt=0)
    station_interval: float = Field(30.0, gt=0, description="Survey output step (30m or 100ft)")
    hd_mode: Literal["KNOWN", "UNKNOWN"] = "UNKNOWN"
    known_hd_to_heel: Optional[float] = Field(None, ge=0)
    simulation_budget: int = Field(500, ge=50, le=5000)

class TrajectoryDesignRequest(BaseModel):
    well_name: str = "Well-01"
    surface: CoordinatePoint = CoordinatePoint(mode="NE", north=0.0, east=0.0)
    targets: List[TargetInput] = []
    lateral_only: LateralOnlyConfig = LateralOnlyConfig()
    constraints: DrillingConstraints = DrillingConstraints()
```

### 5.2 Output Schema (`CandidateTrajectoryResult` & `OptimizationResponse`)
- **`job_id`**: Unique UUID cached in memory so export endpoints serve instant downloads without recomputation.
- **`candidates`**: List of up to 3 `CandidateTrajectoryResult` objects, each containing:
  - `rank`: `1`, `2`, or `3`
  - `strategy_label`: `"Shortest Wellbore (Min TD)"`, `"Smoothest Path (Min DLS)"`, `"Deepest Safe KOP (Balanced)"`
  - `summary_parameters`: `kop`, `eob`, `bur`, `dor`, `hold_inclination`, `target_azimuth`, `hd_to_heel`, `lateral_length`, `td`, `final_tvd`, `max_dls`, `cumulative_dl`, `tortuosity_index`, `fitness_score`
  - `stations`: List of survey stations (`station_no`, `md`, `inc`, `azi`, `tvd`, `north`, `east`, `vs`, `dls`, `section_type`)
  - `export_urls`:
    - `csv`: `/api/export/{job_id}/{rank}/csv`
    - `md`: `/api/export/{job_id}/{rank}/md`
    - `html`: `/api/export/{job_id}/{rank}/html`

---

## 6. Mathematical & Algorithmic Engine Specification

### 6.1 Geodetic Coordinate Transformation (`backend/core/geodesy.py`)
1. When `surface.mode == "LATLON"`, compute the local UTM EPSG code automatically:
   $$\text{zone} = \left\lfloor \frac{\text{lon} + 180}{6} \right\rfloor + 1$$
   Use `EPSG:326{zone}` (Northern Hemisphere) or `EPSG:327{zone}` (Southern Hemisphere) via `pyproj.Transformer.from_crs("EPSG:4326", epsg, always_xy=True)`.
2. Transform surface and all targets to planar `(Easting, Northing)` in meters.
3. Shift origin so `Surface = (0.0, 0.0)` local `(North, East)` while preserving global UTM coordinates and grid convergence metadata for the exported reports.

### 6.2 Minimum Curvature Survey Calculation (`backend/core/survey.py`)
Between consecutive stations $i-1$ and $i$ with measured depth step $\Delta \text{MD} = \text{MD}_i - \text{MD}_{i-1}$, inclinations $I_1, I_2$, and azimuths $A_1, A_2$ (in radians):
$$\cos(\beta) = \cos(I_2 - I_1) - \sin(I_1)\sin(I_2)\bigl(1 - \cos(A_2 - A_1)\bigr)$$
$$\text{RF} = \begin{cases} 1, & \beta < 10^{-7} \\ \dfrac{2}{\beta}\tan\left(\dfrac{\beta}{2}\right), & \beta \ge 10^{-7} \end{cases}$$
$$\Delta N = \frac{\Delta \text{MD}}{2}\bigl(\sin I_1 \cos A_1 + \sin I_2 \cos A_2\bigr)\cdot \text{RF}$$
$$\Delta E = \frac{\Delta \text{MD}}{2}\bigl(\sin I_1 \sin A_1 + \sin I_2 \sin A_2\bigr)\cdot \text{RF}$$
$$\Delta \text{TVD} = \frac{\Delta \text{MD}}{2}\bigl(\cos I_1 + \cos I_2\bigr)\cdot \text{RF}$$
$$\text{DLS} = \frac{\beta \cdot (180 / \pi)}{\Delta \text{MD}} \times L_{\text{norm}} \quad (L_{\text{norm}} = 30\text{ m or } 100\text{ ft})$$

### 6.3 Multi-Mode Trajectory Solver (`backend/core/solver.py`)

#### Case A: Multi-Target & Single-Target Known Coordinates
1. **Waypoint Assembly:** Construct ordered nodes $[P_0(\text{Surface}), P_1(\text{KOP}), P_2(\text{Target 1}), \dots, P_{k+1}(\text{Target } k)]$.
2. **Entry Vector Inference (when Target `Inc` or `Azi` is `None`):**
   - If `Target 2` exists after `Target 1` (e.g., `Heel -> Toe` lateral), infer `Target 1` azimuth from vector $\vec{P_2 - P_1}$ and inclination from $\arccos(\Delta \text{TVD}_{12} / \Delta \text{MD}_{12})$ so the wellbore lands tangent to the reservoir bed.
   - If `Target 1` is the terminal target and `Inc/Azi` are `None`, solve for a minimum-energy **J-Type (`Vertical -> Build -> Hold`)** profile where tangent inclination $I_{\text{hold}}$ achieves exact closure between `KOP` and `Target 1`.
3. **3D Segment Connection (`welleng.connector`):**
   - Connect consecutive waypoints $(P_i, \vec{v}_i) \to (P_{i+1}, \vec{v}_{i+1})$ using `welleng`'s closed-form **Curve-Hold-Curve (`sawaryn_analytical`)** solver bounded by $R_{\min} = \frac{180 \cdot L_{\text{norm}}}{\pi \cdot \text{Max\_DLS}}$.
   - Validate every segment against `max_dls` and target `tolerance_radius`.

#### Case B: Unknown Target — Known Lateral Length Mode
1. Given `lateral_length` ($L_{\text{lat}}$), `target_tvd`, `reservoir_dip_inc` ($I_{\text{lat}}$), and `target_azimuth` ($A_{\text{lat}}$, defaulting to $0^\circ$ if omitted):
2. Compute build radius $R = \frac{180 \cdot L_{\text{norm}}}{\pi \cdot \text{BUR}}$.
3. Compute vertical and horizontal displacement consumed by the build curve from vertical ($0^\circ$) to $I_{\text{lat}}$:
   $$\Delta \text{TVD}_{\text{build}} = R \sin(I_{\text{lat}}), \qquad \Delta \text{HD}_{\text{build}} = R\bigl(1 - \cos(I_{\text{lat}})\bigr)$$
4. Check $\text{KOP} = \text{Target\_TVD} - \Delta \text{TVD}_{\text{build}} \ge \text{Min\_KOP}$, set $\text{HD}_{\text{heel}} = \Delta \text{HD}_{\text{build}}$, and append the lateral section of length $L_{\text{lat}}$ at $(I_{\text{lat}}, A_{\text{lat}})$.

#### Case C: "Unknown HD" Batch Simulation & Top-3 Optimization (`backend/core/optimizer.py`)
1. Generate candidate pairs $(\text{KOP}_j, \text{BUR}_j)$ via **Latin Hypercube Sampling (LHS)** across $\text{KOP} \in [\text{Min\_KOP}, \text{Target\_1\_TVD} - 30]$ and $\text{BUR} \in [\text{Min\_BUR}, \text{Max\_DLS}]$.
2. Evaluate each candidate trajectory, recording its resulting `HD_to_heel`, peak `DLS`, `TD`, and cumulative dogleg, then polish the best feasible basins with `scipy.optimize.minimize`.
3. Rank using normalized multi-objective fitness:
   $$J = w_1 \tilde{\text{TD}} + w_2 \tilde{\text{DLS}}_{\max} + w_3 \tilde{\text{DL}}_{\text{cum}} - w_4 \tilde{\text{KOP}}$$
4. Select **3 Diverse Top Candidates** enforcing minimum separation ($\Delta \text{KOP} \ge 25\text{ m}$ or $\Delta \text{BUR} \ge 0.25^\circ/30\text{m}$) so the user always sees three genuinely distinct drilling strategies.

---

## 7. Project Structure & Offline Dependencies

```text
well-trajectory-automation/
├── CLAUDE.md                        # Claude Code instructions, run commands & conventions
├── README.md                        # Quick-start guide
├── requirements.txt                 # Python dependencies
├── run.py                           # One-command local server + auto-browser launcher
├── backend/
│   ├── main.py                      # FastAPI app, static file mount & startup checks
│   ├── models/
│   │   └── schemas.py               # Pydantic input/output models
│   ├── core/
│   │   ├── geodesy.py               # Lat/Lon <-> UTM N/E, unit conversions
│   │   ├── survey.py                # Minimum Curvature interpolation & DLS/VS math
│   │   ├── solver.py                # J/S/Horizontal & welleng CLC multi-target solver
│   │   ├── optimizer.py             # Unknown-HD batch simulator & Top-3 ranker
│   │   └── exporter.py              # Downloadable .csv, .md & standalone .html reports
│   └── api/
│       └── routes.py                # POST /api/optimize, GET /api/export/{job_id}/{rank}/{fmt}
├── frontend/
│   ├── index.html                   # Warm, 1-look split-screen engineering interface
│   ├── styles.css                   # Warm Alabaster/Terracotta/Teal design tokens
│   ├── app.js                       # Presets, inline validation, API client & Plotly charts
│   └── vendor/
│       └── plotly.min.js            # Local offline Plotly bundle (zero CDN dependency)
└── tests/
    ├── test_geodesy.py              # Lat/Lon <-> UTM round-trip & convergence tests
    ├── test_survey.py               # Minimum curvature benchmark tests
    ├── test_solver.py               # J-well, S-well, multi-target & lateral-only tests
    ├── test_optimizer.py            # Unknown-HD batch simulation & Top-3 diversity tests
    └── test_api_exports.py          # End-to-end API & CSV/MD/HTML download tests
```

### Core Python Dependencies (`requirements.txt`)
```text
fastapi>=0.115.0
uvicorn>=0.30.0
pydantic>=2.9.0
numpy>=1.26.0
scipy>=1.13.0
pandas>=2.2.0
pyproj>=3.6.0
welleng>=0.30.0
pytest>=8.3.0
```

---

## 8. Phased Execution & Debugging Roadmap for Claude Code

Execute and verify each phase sequentially. **Do not advance to the next phase until `pytest` passes for the current phase.**

### Phase 1: Project Scaffolding, Geodesy & Minimum Curvature Core
1. Create the directory structure, `requirements.txt`, `CLAUDE.md`, and `run.py` (which launches `uvicorn` on `127.0.0.1:8000` and opens `http://127.0.0.1:8000` in the user's browser).
2. Download or bundle `plotly.min.js` into `frontend/vendor/plotly.min.js` for offline operation.
3. Implement `backend/models/schemas.py`, `backend/core/geodesy.py`, and `backend/core/survey.py`.
4. **Verification Gate:** `pytest tests/test_geodesy.py tests/test_survey.py` passes with `< 1e-4 m` error against SPE minimum curvature benchmarks.

### Phase 2: Analytical Trajectory Solver (`J`, `S`, Multi-Target & Lateral-Only)
1. Implement `backend/core/solver.py` wrapping `welleng.connector` (`sawaryn_analytical`) with clean geometric builders for 2D/3D `J-Type`, `S-Type`, `Horizontal` multi-target chains, and `Lateral-Only` mode.
2. Implement automatic entry `Inclination` and `Azimuth` inference when optional target angles are omitted.
3. **Verification Gate:** `pytest tests/test_solver.py` passes for single-target vertical entry, 3-target horizontal lateral (`Heel -> Mid -> Toe`), and unknown-target `1,000 m` lateral length mode.

### Phase 3: "Unknown HD" Batch Simulator & Top-3 Diverse Ranker
1. Implement `backend/core/optimizer.py` with LHS batch simulation over `(KOP, BUR)` when `hd_mode == "UNKNOWN"`, `scipy.optimize` local polishing, and `Max DLS` / `Min KOP` enforcement.
2. Implement the 3-strategy diversity selector (`Shortest Wellbore`, `Smoothest Path`, `Deepest Safe KOP`).
3. **Verification Gate:** `pytest tests/test_optimizer.py` confirms 3 distinct valid candidates are returned in `< 2.0 s` for 500 simulations.

### Phase 4: Local `.csv`, `.md`, and Standalone `.html` Export Engine
1. Implement `backend/core/exporter.py`:
   - **`.csv` Export:** Full station-by-station directional survey table.
   - **`.md` Export:** Markdown engineering summary comparing all 3 candidates (`KOP`, `BUR`, `EOB`, `Hold Inc`, `Target Azi`, `HD to Heel`, `TD`, `Max DLS`, `Tortuosity`) plus input datum/CRS metadata.
   - **Standalone `.html` Export:** Self-contained warm-styled HTML report embedding the Top 3 comparison table and interactive Plotly 3D/2D charts (inlining the local `plotly.min.js` bundle so the downloaded file works completely offline).
2. Implement FastAPI endpoints (`POST /api/optimize`, `GET /api/export/{job_id}/{rank}/{fmt}`).

### Phase 5: Warm-Themed "1-Look, 1-Attempt" Web Frontend
1. Implement `frontend/index.html`, `frontend/styles.css`, and `frontend/app.js` adhering strictly to Section 4's warm color palette (`#FAF7F2` canvas, `#FFFFFF` cards, `#C85A32` terracotta primary, `#2A6F68` mineral teal secondary, `#C98A2C` ochre tertiary).
2. Pre-populate **Preset 1 (Horizontal Pad Well — Unknown HD)** on initial page load so a user can immediately see how inputs map to fields and click **`Generate Top 3 Trajectories`** on their very first attempt.
3. Wire all 3 preset buttons, coordinate mode toggles (`N/E` vs `Lat/Lon`), dynamic `+ Add Target` list, `Unknown Target (Lateral Length)` mode, `Unknown HD` toggle, interactive Plotly tabs (`3D`, `Vertical Section`, `Plan View`, `DLS`), and `CSV` / `MD` / `HTML` download buttons.

### Phase 6: End-to-End Verification & Edge-Case Hardening
1. **Infeasible `Max DLS` Guard:** Return a structured `422` response containing the exact minimum required `BUR` so the UI displays a warm advisory banner with a **1-Click "Apply Suggested Max DLS & Re-Run"** button.
2. **Azimuth Wrap-Around (`359° -> 1°`):** Ensure angular interpolation handles `0°/360°` crossings smoothly.
3. **Zero-Displacement Vertical Well:** Handle `(N=0, E=0, Inc=0°)` gracefully without division-by-zero errors.
4. **Full End-to-End Test:** Run `pytest` across all test files and verify `python run.py` serves the UI cleanly on `http://127.0.0.1:8000`.

---

## 9. Kickoff Prompt for Claude Code

Save this file as `PLAN.md` in your project root, open your terminal in that folder, run `claude`, and paste:

```text
Read PLAN.md thoroughly. Initialize the project structure and implement Phases 1 through 6 step-by-step. Follow the exact warm color palette and "1-look, 1-attempt" UI/UX layout in Section 4, bundle plotly.min.js locally in frontend/vendor/, and create run.py to auto-launch http://127.0.0.1:8000 in the browser. After each phase, write and run the corresponding pytest suite, fix any failing tests or edge cases immediately, and verify all inputs (NE/LatLon, Multi-Target, Unknown-Target Lateral Length, Unknown-HD simulation) and all three local export formats (CSV, MD, standalone HTML).
```