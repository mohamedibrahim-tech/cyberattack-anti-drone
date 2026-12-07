# Individual Contribution Statement (8-Student Team)

**Course Title:** Cyber Physical Systems Security (`CCY4301`)  
**Institution:** Arab Academy for Science, Technology & Maritime Transport (AASTMT) — College of Computing and Information Technology, Smart Village  
**Lecturer:** Dr. Ashraf Samy  
**Project Title:** *Cyberattack-Based Anti-Drone System: 3D Simulation of Cyberattacks Against Unauthorized UAVs and Assessment of Mission Disruption*

---

> **Instructions Before Submission:** Replace `[Student X Full Name]` and `[AASTMT Registration ID]` below with each group member's actual name and student ID, then have all members review their assigned module before the 10–15 minute presentation.

## Team Roster & Role Allocation Matrix

| # | Student Full Name | Registration ID | Owned Codebase Files | Core Technical & Documentation Responsibilities |
| :-: | :--- | :--- | :--- | :--- |
| **1** | Mohamed Ibrahim Abdel-Samee | `231017996` | `src/config.py`, `README.md` | Defined the 3D ENU airspace configuration, restricted/safe/civilian cylindrical zones, 3D industrial facility buildings, physical safety limits, scenario metadata, and reproducible setup documentation (`README.md`). |
| **2** | Amr Ahmed Nady | `231017908` | `src/uav_simulator.py` | Implemented **Module 1: Target UAV 3D CPS Simulator**, modeling 3D sensing, complementary navigation estimation, `HMAC-SHA256` command verification, waypoint/failsafe control, and 3D physical dynamics. |
| **3** | Ahmed Ayman Abdel-Aziz | `231027592` | `src/cyberattack_simulator.py` | Implemented **Module 3: Cyberattack-Effect Simulator** covering all 4 synthetic scenarios: GNSS/GPS Spoofing, Communication DoS / Jamming Effect, Telemetry Replay Attack, and Unauthorized Command Injection. |
| **4** | Mohamed Emad Al-Deen | `231027556` | `src/monitoring_module.py` | Implemented **Module 2: 3D Monitoring Module**, modeling independent 3D radar reference tracking $\mathbf{p}_{\text{reference}}(k)$, computing position disagreement $e(k) = \|\mathbf{p}_{\text{reported}}(k) - \mathbf{p}_{\text{reference}}(k)\|_2$, and 3-frame inbound threat detection. |
| **5** | Jana Amir Kamal | `231007567` | `src/decision_module.py` | Implemented **Module 4: Counter-UAV Decision Module**, realizing the 6-stage safety-gated workflow (`Threat ID -> Auth/Safety Check -> Scenario Selection -> Response Measurement -> Outcome Assessment -> Structured Event Audit Log`). |
| **6** | `[Member 6 Name]` | `[ID 6]` | `src/safety_evaluation.py` | Implemented **Module 5: Safety & Evaluation Module**, monitoring 3D altitude/speed/Civilian Corridor safety constraints, running the $N=30$ Monte Carlo benchmark, and building the supervised Random Forest Threat Classifier (60/20/20 split). |
| **7** | `[Member 7 Name]` | `[ID 7]` | `app.py`, `src/viewer_3d.py` | Built the offline **3D Tactical Airspace Viewer** (`src/viewer_3d.py`) and the interactive **Streamlit Live Demonstration Dashboard** (`app.py`) following the Section 11 demonstration pipeline. |
| **8** | `[Member 8 Name]` | `[ID 8]` | `scripts/generate_all_outputs.py`, `docs/` | Built the reproducible experiment & figure generator (`scripts/generate_all_outputs.py`), generated all 300-DPI 3D/2D plots, architecture diagram, 4 attack flowcharts, Technical Report, and Presentation Deck. |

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
