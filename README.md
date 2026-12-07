# Cyberattack-Based Anti-Drone 3D Simulation System (`CCY4301`)

**Course Title:** Cyber Physical Systems Security (`CCY4301`)  
**Lecturer:** Dr. Ashraf Samy  
**Institution:** Arab Academy for Science, Technology & Maritime Transport (AASTMT) — College of Computing and Information Technology, Smart Village  
**Project Format:** Group Project (8 Students)

---

## 1. Overview & Academic Safety Boundary

This repository implements an offline, reproducible **3D Cyberattack-Based Anti-Drone Simulation and Evaluation Framework**. Unlike passive intrusion-detection systems aimed at friendly drones, this project models the **defensive use of controlled synthetic cyberattack effects** against an unauthorized UAV approaching a restricted industrial energy facility.

> **Strict Safety, Legal & Ethical Boundary:**  
> All modules, signals, channels, and counter-UAV actions in this project are **100% abstract offline software models** operating on synthetic telemetry datasets. No real UAV, GNSS signal, RF spectrum, third-party infrastructure, or operational aviation system is transmitted to, jammed, spoofed, or interfered with.

---

## 2. Implemented System Modules (5 Required Modules)

| Module | Source File | Implemented Functionality |
| :--- | :--- | :--- |
| **1. Target UAV Simulator (3D CPS)** | `src/uav_simulator.py` | 3D ENU kinematics & second-order dynamics $(x, y, z)$, roll/pitch/yaw estimation, complementary navigation filter, waypoint guidance, contingency state machine (`FAILSAFE_LOITER`, `RETURN_TO_HOME`, `SAFE_DIVERT_LAND`), and optional `HMAC-SHA256` command verification. |
| **2. Monitoring Module** | `src/monitoring_module.py` | Independent 3D radar/optical reference tracking $\mathbf{p}_{\text{reference}}(k)$, real-time 3D position disagreement $e(k) = \|\mathbf{p}_{\text{reported}}(k) - \mathbf{p}_{\text{reference}}(k)\|_2$, C2 link health monitoring, and inbound threat confirmation. |
| **3. Cyberattack-Effect Simulator** | `src/cyberattack_simulator.py` | Offline synthetic injection of **4 cyberattack scenarios**: (1) **GNSS/GPS Spoofing**, (2) **Communication DoS / Jamming Effect**, (3) **Telemetry Replay Attack**, and (4) **Unauthorized-Command Injection** (tested against both Legacy Unauthenticated and `HMAC-SHA256` Hardened UAVs). |
| **4. Counter-UAV Decision Module** | `src/decision_module.py` | 6-stage safety-gated workflow: `Threat Identification -> Authorization & 3D Safety Check -> Scenario Selection -> UAV Response Measurement -> Mission Outcome Assessment -> Event Audit Log` (plus No-Action Baseline). |
| **5. Safety & Evaluation Module** | `src/safety_evaluation.py` | Continuous 3D geofence, altitude floor/ceiling ($[8\text{ m}, 120\text{ m}]$), speed/tilt stability, and Civilian Corridor exclusion checks; $N=30$ Monte Carlo benchmark suite; and a supervised **Random Forest Threat Classifier** (60% Train / 20% Validation / 20% Held-out Test). |

---

## 3. Repository Structure

```text
.
├── app.py                                      # Interactive 3D Streamlit Live Demonstration Dashboard
├── requirements.txt                            # Python dependencies (offline-ready)
├── README.md                                   # Setup and reproducibility guide
├── src/
│   ├── config.py                               # 3D airspace zones, buildings, waypoints, safety limits
│   ├── uav_simulator.py                        # Module 1: 3D Target UAV CPS Simulator + HMAC verifier
│   ├── monitoring_module.py                    # Module 2: 3D Monitoring & e(k) consistency analyzer
│   ├── cyberattack_simulator.py                # Module 3: 4 synthetic cyberattack-effect injectors
│   ├── decision_module.py                      # Module 4: 6-stage Counter-UAV Decision & Event Logger
│   ├── safety_evaluation.py                    # Module 5: 3D Safety checks, Monte Carlo & ML Classifier
│   └── viewer_3d.py                            # Pure offline HTML5/JS Interactive 3D Airspace Engine
├── scripts/
│   └── generate_all_outputs.py                 # Reproduces all CSV logs, 300-DPI 3D plots & flowcharts
├── docs/
│   ├── Technical_Report.md                     # Complete Technical Report (Markdown)
│   ├── Technical_Report_PrintReady.html        # Print-to-PDF formatted Technical Report with figures
│   ├── Presentation_Guide_and_Slides.md        # 10-15 min Group Presentation script & slide breakdown
│   ├── Presentation_Deck.html                  # Interactive HTML slide deck for presentation
│   ├── Individual_Contribution_Statement.md    # 8-student role and responsibility matrix
│   └── diagrams/                               # Architecture Block Diagram + 4 Scenario Flowcharts
└── results/
    ├── interactive_3d_airspace.html            # Standalone double-clickable 3D interactive airspace demo
    ├── figures/                                # 300-DPI 3D/2D comparison plots & ML Confusion Matrix
    ├── tables/                                 # Reproducible Monte Carlo & single-run CSV/JSON tables
    └── logs/                                   # Step-by-step trajectory & decision audit CSV logs
```

---

## 4. Quick Setup & Reproducible Execution

### Prerequisites
Python 3.10+ with `numpy`, `pandas`, `matplotlib`, `scikit-learn`, and `streamlit`:

```powershell
pip install -r requirements.txt
```

### Step 1: Reproduce All Simulation Trials, Tables, Diagrams & 3D Plots
```powershell
python scripts/generate_all_outputs.py
```
This deterministic script (fixed seeds `42`, `1000`, `2026`) regenerates all CSV logs in `results/logs/`, summary benchmarks in `results/tables/`, 300-DPI figures in `results/figures/`, architecture/flowcharts in `docs/diagrams/`, and the standalone 3D viewer `results/interactive_3d_airspace.html`.

### Step 2: Launch the Interactive 3D Live Demonstration Dashboard
```powershell
python -m streamlit run app.py
```
*(Or simply double-click `run_demo.bat` on Windows.)*
Open the local URL displayed in the terminal (default `http://localhost:8501`) to interactively rotate the 3D airspace, switch between the **Baseline** and all **4 Cyberattack Scenarios**, inspect real-time $e(k)$ disagreement and altitude profiles, and audit the Counter-UAV Decision Event Log.

*(Tip: You can also open `results/interactive_3d_airspace.html` directly in any web browser with zero server required.)*
