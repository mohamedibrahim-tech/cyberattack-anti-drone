# Individual Contribution Statement (8-Student Team)

**Course Title:** Cyber Physical Systems Security (`CCY4301`)  
**Institution:** Arab Academy for Science, Technology & Maritime Transport (AASTMT) — College of Computing and Information Technology, Smart Village  
**Lecturer:** Dr. Ashraf Samy  
**Project Title:** *Cyberattack-Based Anti-Drone System: 3D Simulation of Cyberattacks Against Unauthorized UAVs and Assessment of Mission Disruption*

---

> **Instructions Before Submission:** Replace `[Student X Full Name]` and `[AASTMT Registration ID]` below with each group member's actual name and student ID, then have all members review their assigned module before the 10–15 minute presentation.

## Team Roster & Role Allocation Matrix

| # | Student Full Name | Registration ID | Primary System Module / Role | Core Technical & Documentation Responsibilities |
| :-: | :--- | :--- | :--- | :--- |
| **1** | `[Student 1 Full Name]` | `[ID 1]` | **Team Lead & 3D Target UAV CPS Architect** | Designed the 3D ENU airspace configuration (`src/config.py`) and implemented **Module 1: Target UAV 3D CPS Simulator** (`src/uav_simulator.py`), modeling 6-DoF translational kinematics, complementary state estimation, waypoint control, and baseline flight dynamics. Authored Report Sections 1 & 2. |
| **2** | `[Student 2 Full Name]` | `[ID 2]` | **3D Monitoring & Sensor Consistency Engineer** | Implemented **Module 2: 3D Monitoring Module** (`src/monitoring_module.py`), independent 3D reference radar tracking $\mathbf{p}_{\text{reference}}(k)$, real-time computation of 3D position disagreement $e(k) = \|\mathbf{p}_{\text{reported}}(k) - \mathbf{p}_{\text{reference}}(k)\|_2$, and inbound closing-velocity threat detection. Authored Report Section 3. |
| **3** | `[Student 3 Full Name]` | `[ID 3]` | **Navigation & Availability Cyber-Effect Specialist** | Implemented **GNSS/GPS Spoofing** (smooth 3D safe-diversion bias) and **Communication DoS / Jamming Effect** (synthetic packet loss, latency, and Loiter/RTH contingency trigger) inside **Module 3** (`src/cyberattack_simulator.py`). Designed Flowcharts 1 & 2 and authored Report Section 4.1–4.2. |
| **4** | `[Student 4 Full Name]` | `[ID 4]` | **Protocol Freshness & Command Authentication Specialist** | Implemented **Telemetry Replay Attack** (historical buffer injection) and **Unauthorized-Command Scenario** (testing unauthenticated C2 takeover vs. `HMAC-SHA256` cryptographic command verification) in `src/uav_simulator.py` and `src/cyberattack_simulator.py`. Designed Flowcharts 3 & 4 and authored Report Section 4.3–4.4. |
| **5** | `[Student 5 Full Name]` | `[ID 5]` | **Counter-UAV Decision Workflow & Audit Engineer** | Implemented **Module 4: Counter-UAV Decision Module** (`src/decision_module.py`), realizing the 6-stage safety-gated workflow (`Threat ID -> Auth/Safety Check -> Scenario Selection -> Response Measurement -> Outcome Assessment -> Structured Event Log`). Authored Report Section 5. |
| **6** | `[Student 6 Full Name]` | `[ID 6]` | **3D Safety Verification & Monte Carlo Analyst** | Implemented **Module 5: Safety & Evaluation Module** (`src/safety_evaluation.py`), monitoring 3D altitude floors/ceilings, dynamic speed/tilt stability, and Civilian Corridor exclusion across $N=30$ Monte Carlo trials per scenario. Generated quantitative comparison plots (`fig1`–`fig4`) and authored Report Section 6. |
| **7** | `[Student 7 Full Name]` | `[ID 7]` | **Machine Learning Threat Classifier Engineer** | Built, validated, and evaluated the optional **Random Forest Threat Classifier** (`src/safety_evaluation.py`) using strictly separated synthetic flight splits (60% Train / 20% Validation / 20% Held-out Test), producing Confusion Matrix, Precision, Recall, F1-score, and FPR (`fig5`). Authored Report Section 7. |
| **8** | `[Student 8 Full Name]` | `[ID 8]` | **3D Interactive Visualization, UI & Report Integration Lead** | Built the offline **3D Tactical Airspace Viewer** (`src/viewer_3d.py`), the interactive **Streamlit Demonstration Dashboard** (`app.py`), the Architecture Block Diagram, and integrated the final Technical Report, Safety/Legal Discussion (Section 8), and Presentation Deck. |

---

## Equal Participation Declaration

All eight (8) team members confirm that:
1. All project activities were strictly restricted to offline software simulation and synthetic datasets in full compliance with course academic, legal, and safety boundaries.
2. Each member contributed directly to software implementation, experimental verification, technical report writing, and final demonstration preparation.

| Member # | Signature / Confirmation | Date |
| :-: | :--- | :--- |
| 1 | `___________________________` | `December 2026` |
| 2 | `___________________________` | `December 2026` |
| 3 | `___________________________` | `December 2026` |
| 4 | `___________________________` | `December 2026` |
| 5 | `___________________________` | `December 2026` |
| 6 | `___________________________` | `December 2026` |
| 7 | `___________________________` | `December 2026` |
| 8 | `___________________________` | `December 2026` |
