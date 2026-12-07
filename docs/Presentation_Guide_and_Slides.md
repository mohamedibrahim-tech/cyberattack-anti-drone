# 10–15 Minute Group Presentation & Live Demonstration Guide

**Course:** Cyber Physical Systems Security (`CCY4301`) — Lecturer: Dr. Ashraf Samy  
**Project:** *Cyberattack-Based Anti-Drone System (3D Simulation & Mission Disruption Evaluation)*  
**Team Size:** 8 Students (approx. **1.5 minutes per speaker** + **3 minutes Live 3D Demo**)

---

## Speaker Schedule & Timing Plan (Total: ~13.5 Minutes)

| Time Window | Presenter | Slide(s) | Topic |
| :--- | :--- | :-: | :--- |
| `00:00 – 01:30` | **Member 1** | 1–2 | Problem Statement, Defensive Anti-Drone Concept, and UAV as a 3D Cyber-Physical System (CPS). |
| `01:30 – 02:45` | **Member 2** | 3 | Assumed Restricted Industrial Scenario (3D Zones) & Module 2 Monitoring ($e(k)$ Position Disagreement). |
| `02:45 – 04:15` | **Member 3** | 4 | Modeled Attacks 1 & 2: GNSS/GPS Spoofing (Safe 3D Diversion) & Communication DoS / Jamming Effect. |
| `04:15 – 05:45` | **Member 4** | 5 | Modeled Attacks 3 & 4: Telemetry Replay Attack & Unauthorized Command (Legacy vs. HMAC-SHA256 Hardened). |
| `05:45 – 07:00` | **Member 5** | 6 | Module 4 Counter-UAV Decision Workflow & Pre-Intervention Safety Gate + Audit Event Log. |
| `07:00 – 10:00` | **Member 8** | *Live Demo* | **Live 3D Streamlit Demonstration** following the exact Section 11 7-step demonstration sequence. |
| `10:00 – 11:30` | **Member 6** | 7–8 | Quantitative Monte Carlo Comparison ($N=30$ Trials/Scenario) & 3D Physical Safety Verification. |
| `11:30 – 12:30` | **Member 7** | 9 | Optional Supervised ML Threat Classifier (60/20/20 Split, Confusion Matrix, Precision/Recall/F1/FPR). |
| `12:30 – 13:30` | **Member 1 / 8** | 10 | Limitations, Unintended Risk Mitigation, Academic/Legal Boundaries, and Conclusion. |

---

## Slide-by-Slide Content (English)

### Slide 1 — Title Slide
* **Title:** Cyberattack-Based Anti-Drone System: 3D Simulation of Cyberattacks Against Unauthorized UAVs and Assessment of Mission Disruption
* **Subtitle:** Course `CCY4301` — Cyber Physical Systems Security | Lecturer: Dr. Ashraf Samy | AASTMT Smart Village
* **Team:** Mohamed Ibrahim Abdel-Samee (`231017996`), Amr Ahmed Nady (`231017908`), Ahmed Ayman Abdel-Aziz (`231027592`), Mohamed Emad Al-Deen (`231027556`), Jana Amir Kamal (`231007567`), `[Member 6 Name] ([ID 6])`, `[Member 7 Name] ([ID 7])`, `[Member 8 Name] ([ID 8])`

### Slide 2 — Defensive Concept & The UAV as a 3D Cyber-Physical System
* **Core Shift:** Rather than passively detecting attacks on a friendly drone, we evaluate **authorized, non-kinetic synthetic cyber effects** to neutralize an **unauthorized intruding UAV** without kinetic debris or unsafe crashes.
* **5 Tightly Coupled CPS Layers Modeled in 3D (`src/uav_simulator.py`):**
  1. **Sensing:** 3D GNSS receiver, barometric altimeter, and IMU velocity sensors.
  2. **Navigation:** Complementary 3D state estimator producing $\hat{\mathbf{p}}(k)$.
  3. **Communication:** Wireless C2 telemetry & command link with sequence freshness and optional `HMAC-SHA256` authentication.
  4. **Control:** Closed-loop 3D waypoint tracker + contingency state machine (`LOITER`, `RTH`, `SAFE_DIVERT`).
  5. **Actuation & 3D Plant:** 6-DoF translational dynamics $(x, y, z)$ with attitude tilt and aerodynamic drag.
* **Visual:** Show `docs/diagrams/architecture_block_diagram.png`.

### Slide 3 — 3D Protected Industrial Airspace & Monitoring Module
* **3D Airspace ($600\text{ m} \times 600\text{ m} \times 130\text{ m}$):**
  * **Red Core Restricted Zone:** Industrial power plant at $(420, 420)$, $R = 80\text{ m}$, $H = 120\text{ m}$.
  * **Amber Early-Warning Buffer:** Surveillance perimeter ($R = 215\text{ m}$).
  * **Green Safe Containment Pad:** Unpopulated diversion landing zone at $(155, 445)$, $R = 50\text{ m}$.
  * **Purple Civilian Corridor:** Staff quarters & highway exclusion zone at $(465, 175)$, $R = 65\text{ m}$.
* **Monitoring Consistency Metric (Simulated):**
  $$e(k) = \| \mathbf{p}_{\text{reported}}(k) - \mathbf{p}_{\text{reference}}(k) \|_2$$
  Large $e(k) > 8.0\text{ m}$ flags navigation/telemetry inconsistency (not proof of a single attack type).

### Slide 4 — Scenarios 1 & 2: GNSS Spoofing & Communication DoS
* **Scenario 1 — GNSS/GPS Spoofing (Integrity):**
  * Smoothly ramps a calibrated 3D offset $[+265, -25, 0]\text{ m}$ over $14\text{ s}$.
  * UAV perceives drift toward the Core and steers physically North-West into the **Green Safe Containment Zone** (`100%` disruption, `0` safety breaches).
* **Scenario 2 — Communication DoS / Jamming Effect (Availability):**
  * Models $94\%$ synthetic packet loss and $>1.8\text{ s}$ link latency (strictly in software).
  * Triggers `FAILSAFE_LOITER` at $2.2\text{ s}$ and `RETURN_TO_HOME` at $5.0\text{ s}$, safely aborting the intrusion.
* **Visuals:** `flowchart_1_gps_spoofing.png` & `flowchart_2_comm_dos.png`.

### Slide 5 — Scenarios 3 & 4: Replay Attack & Unauthorized Command
* **Scenario 3 — Telemetry Replay Attack (Freshness):**
  * Injects a cyclical 25-frame historical telemetry buffer, freezing perceived forward progress (`STALE_DATA`) and stalling the UAV harmlessly outside the Core Zone.
* **Scenario 4 — Unauthorized-Command Scenario (Authentication):**
  * Injects unauthenticated `DIVERT_SAFE_ZONE` C2 command:
    * **Mode 4A (Legacy Unauthenticated UAV):** Command **accepted** (`ACCEPTED_UNAUTH`) $\rightarrow$ UAV diverts at $42\text{ m}$ and lands safely on the Green Pad (`100%` disruption).
    * **Mode 4B (`HMAC-SHA256` Hardened UAV):** Command **rejected** (`REJECTED_HMAC_FAIL`) $\rightarrow$ UAV completes unauthorized mission (`0%` disruption), proving both **C2 takeover risk** on legacy drones and the **operational limit** of command injection against cryptographically hardened drones!

### Slide 6 — Counter-UAV Decision Workflow & Pre-Intervention Safety Gate
* **6-Stage Pipeline (`src/decision_module.py`):**
  1. `Threat Identification` (inbound closing speed $> 3.8\text{ m/s}$, $\cos\theta > 0.62$ for 3 consecutive frames).
  2. `Authorization & 3D Safety Check` (blocks intervention if UAV is above Civilian Corridor or outside $[8\text{ m}, 115\text{ m}]$ altitude).
  3. `Selection of Preapproved Cyberattack Effect` (supports No-Action Baseline).
  4. `Measurement of UAV Response` ($e(k)$ shift, mode transition, HMAC audit).
  5. `Mission Outcome Assessment` (`DIVERTED`, `INTERRUPTED`, `DELAYED_AND_STALLED`, or `COMPLETED`).
  6. `Timestamped Event Log`.

### Live Demonstration Script (3 Minutes inside `streamlit run app.py`)
Follow Section 11 step-by-step on screen:
1. Select **Baseline** $\rightarrow$ show unauthorized 3D UAV penetrating the Red Cylinder and completing its $5\text{ s}$ target loiter at $t = 52.0\text{ s}$.
2. Switch to **GNSS/GPS Spoofing** $\rightarrow$ orbit the 3D camera, point out the yellow $e(k)$ discrepancy vector, and watch the UAV smoothly divert into the Green Containment Cylinder.
3. Switch to **Communication DoS** $\rightarrow$ show `LINK_LOST` triggering `RETURN_TO_HOME` back to the launch pad.
4. Switch to **Unauthorized Command (Unauthenticated)** vs. **(HMAC-Hardened)** $\rightarrow$ open **Tab 2** Event Log to highlight `ACCEPTED_UNAUTH` vs. `REJECTED_HMAC_FAIL`.
5. Open **Tab 3** to show the 30-trial Monte Carlo benchmark and ML Confusion Matrix.

### Slides 7 & 8 — Quantitative Findings ($N = 30$ Simulated Trials / Scenario)
* **Baseline & HMAC-Hardened Command:** `100%` Unauthorized Mission Completion, `0%` Disruption.
* **GPS Spoofing, Comm DoS, Replay, Legacy Command:** `100%` Mission Disruption Rate (`0%` Unauthorized Completion), `0.40 s` Mean Detection-to-Decision Delay, and `100%` 3D Safety Compliance across all 180 simulated hostile trials.
* **Rule-Based Detector Labeled Evaluation:** `0%` False Negative Rate (30/30 hostile caught) and `0%` False Positive Rate (0/30 benign commuter flights misclassified).
* **Visuals:** `fig1_3d_trajectories_comparison.png` & `fig4_monte_carlo_comparison.png`.

### Slide 9 — Supervised ML Threat Classifier (Optional AI Enhancement)
* **Dataset & Anti-Leakage Split:** 240 independent synthetic 3D flights split **before** feature extraction into **144 Train (60%) / 48 Validation (20%) / 48 Held-Out Test (20%)**.
* **Held-Out Test Results (`RandomForestClassifier`):**
  * Confusion Matrix: `TP = 24, TN = 20, FP = 4, FN = 0`
  * **Recall:** `100.0%` | **Accuracy:** `91.67%` | **Precision:** `85.71%` | **F1-Score:** `92.31%` | **FPR:** `16.67%`
* **Visual:** `fig5_ml_classifier_evaluation.png`.

### Slide 10 — Limitations, Unintended Risks & Responsible Boundaries
* **Operational Limitations:**
  * Hardened UAVs using `HMAC-SHA256` + anti-spoofing INS/visual odometry resist C2 injection and naive GPS spoofing.
  * Aggressive step-change spoofing can induce tilt instability or push a drone toward civilian structures—mitigated here via our **14-second smooth spoofing ramp** and **pre-intervention Civilian Corridor gate**.
* **Academic & Legal Compliance:** Strictly offline synthetic simulation; real-world deployment belongs exclusively to legally authorized national defense authorities.
