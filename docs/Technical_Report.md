# Cyberattack-Based Anti-Drone System: 3D Simulation of Cyberattacks Against Unauthorized UAVs and Assessment of Mission Disruption

**Course Title:** Cyber Physical Systems Security (`CCY4301`)  
**Lecturer:** Dr. Ashraf Samy  
**Institution:** Arab Academy for Science, Technology & Maritime Transport (AASTMT) — College of Computing and Information Technology, Smart Village  
**Project Format:** Group Project (8 Students)  
**Team Members:** Mohamed Ibrahim Abdel-Samee (`231017996`) | Amr Ahmed Nady (`231017908`) | Ahmed Ayman Abdel-Aziz (`231027592`) | Mohamed Emad Al-Deen (`231027556`) | Jana Amir Kamal (`231007567`) | `[Member 6 Name]` (`[ID 6]`) | `[Member 7 Name]` (`[ID 7]`) | `[Member 8 Name]` (`[ID 8]`)

---

> **Academic, Legal, and Safety Disclaimer:**  
> Every signal, sensor stream, communication channel, cryptographic check, and counter-UAV perturbation presented in this report is **strictly simulated in offline software using synthetic datasets**. No real unmanned aerial vehicle (UAV), radio-frequency (RF) spectrum, Global Navigation Satellite System (GNSS) broadcast, third-party infrastructure, or operational aviation system was targeted, jammed, spoofed, or interfered with at any stage of this study. All numerical results reported herein are explicitly identified as **simulated measurements**.

---

## 1. Background and Problem Motivation

Low-altitude small unmanned aerial vehicles (sUAVs) have proliferated across logistics, inspection, and photography; however, their low cost and autonomous waypoint navigation also create acute security risks for critical industrial infrastructure, power-generation plants, and restricted government facilities. Traditional kinetic counter-UAV (C-UAS) methods—such as ballistic interception or net capture—introduce severe collateral hazards, including falling debris, fire risks over industrial equipment, and danger to personnel on the ground.

Unlike conventional UAV cybersecurity studies that focus solely on *detecting* attacks targeting a friendly drone, this project investigates the **defensive, authorized application of modeled cyberattack effects against an unauthorized intruding UAV** within a controlled 3D cyber-physical simulation. Specifically, we analyze how targeted perturbations to an intruding UAV's **navigation integrity**, **communication availability**, **telemetry freshness**, and **command authentication** channels can prevent completion of an unauthorized mission while preserving strict 3D physical flight safety constraints.

---

## 2. The UAV as a 3D Cyber-Physical System (CPS)

A quadrotor UAV is a tightly coupled closed-loop Cyber-Physical System in which digital computation and network messages directly govern continuous 3D physical motion. In **Module 1 (`src/uav_simulator.py`)**, we model five interacting CPS layers in a three-dimensional East-North-Up (ENU) coordinate frame $\mathbf{p}(k) = [x(k), y(k), z(k)]^\top \in \mathbb{R}^3$:

1. **Sensing Function:**  
   Generates synthetic 3D GNSS position measurements ($\sigma_{xy} = 0.45\text{ m}, \sigma_z = 0.27\text{ m}$), barometric altitude readings, and inertial measurement unit (IMU) translational velocity states.
2. **Navigation & State Estimation Function:**  
   Fuses IMU kinematic propagation with incoming GNSS or telemetry feedback through a complementary 3D state estimator (`alpha_gnss = 0.65`) to compute the UAV's onboard perceived position $\hat{\mathbf{p}}(k)$ and reported telemetry vector $\mathbf{p}_{\text{reported}}(k)$:
   $$\hat{\mathbf{p}}(k) = (1 - \alpha)\,\big(\hat{\mathbf{p}}(k-1) + \mathbf{v}_{\text{true}}(k-1)\Delta t\big) + \alpha\,\mathbf{p}_{\text{GNSS}}(k)$$
3. **Communication & Command Authentication Function:**  
   Models a wireless Command-and-Control (C2) link carrying periodic status telemetry and remote flight-mode commands. An onboard watchdog tracks consecutive link loss duration (`PACKET_LOSS` at $\ge 0.2\text{ s}$, `LINK_LOST` at $\ge 2.0\text{ s}$). For command security evaluation, the receiver implements configurable `HMAC-SHA256` message authentication (`require_command_auth` flag) with monotonic sequence-number verification.
4. **Guidance & Control Function:**  
   Computes 3D velocity commands $\mathbf{v}_{\text{cmd}}(k)$ using perceived position error $\mathbf{e}_{\text{wp}}(k) = \mathbf{w}_i - \hat{\mathbf{p}}(k)$ (crucially operating on *estimated* state $\hat{\mathbf{p}}$, not physical ground truth $\mathbf{p}_{\text{true}}$). It incorporates a multi-mode contingency state machine:
   * `MISSION_TRACK` / `TARGET_LOITER`: Normal waypoint progression and target surveillance loiter.
   * `FAILSAFE_LOITER`: Station-keeping hover triggered after $2.2\text{ s}$ of C2 link outage.
   * `RETURN_TO_HOME` (`RTH`): Autonomous return to launch coordinates $(55, 60, 45)\text{ m}$ followed by vertical landing after $5.0\text{ s}$ of sustained link loss.
   * `SAFE_DIVERT_LAND`: Controlled transit at $42\text{ m}$ altitude to a designated containment pad followed by gentle descent ($-3.2\text{ m/s}$).
5. **Actuation & 3D Physical Plant:**  
   Integrates second-order translational dynamics ($\tau = 0.65\text{ s}$) subject to acceleration saturation ($8.5\text{ m/s}^2$), maximum airspeed ($20.5\text{ m/s}$), stochastic 3D wind gusts, and coupled roll/pitch/yaw attitude estimation $(\phi, \theta, \psi)$.

![System Architecture Block Diagram](diagrams/architecture_block_diagram.png)

---

## 3. Assumed 3D Anti-Drone Protection Scenario & Threat Model

### 3.1 Protected Facility & 3D Airspace Geometry
The simulated operational domain (`src/config.py`) spans a $600\text{ m} \times 600\text{ m} \times 130\text{ m}$ 3D volume partitioned into four cylindrical zones:

| 3D Airspace Volume | Center $(X, Y)$ | Radius | Altitude Band | Operational Purpose |
| :--- | :---: | :---: | :---: | :--- |
| **Restricted Industrial Core** | $(420\text{ m}, 420\text{ m})$ | $80\text{ m}$ | $0\text{–}120\text{ m}$ | High-security turbine hall, SCADA tower, and substation (strictly No-Fly). |
| **Outer Surveillance Buffer** | $(420\text{ m}, 420\text{ m})$ | $215\text{ m}$ | $0\text{–}130\text{ m}$ | Early-warning radar tracking and defensive authorization perimeter. |
| **Safe Containment & Landing Pad** | $(155\text{ m}, 445\text{ m})$ | $50\text{ m}$ | $0\text{–}120\text{ m}$ | Unpopulated open field designated for safe UAV diversion and recovery. |
| **Civilian Staff & Highway Corridor** | $(465\text{ m}, 175\text{ m})$ | $65\text{ m}$ | $0\text{–}120\text{ m}$ | Populated collateral-hazard zone where diverting or crashing a UAV is prohibited. |

### 3.2 Unauthorized UAV Mission, Security Objective, and Success/Failure Criteria
* **Simulated Unauthorized Mission:** An unpermitted quadrotor launches from $(55, 60, 0)\text{ m}$, climbs to $50\text{–}58\text{ m}$ ingress altitude (`WP0 -> WP1 -> WP2`), and attempts to reach `WP3` at $(420, 420, 48)\text{ m}$ directly above the Main Turbine Hall, maintaining a $5.0\text{ s}$ overhead loiter to complete unauthorized reconnaissance/payload delivery.
* **Defensive Security Objective:** Prevent the intruding UAV from completing its $5.0\text{ s}$ loiter inside the Restricted Industrial Core while maintaining 100% compliance with 3D physical safety limits.
* **Clear Success/Failure Criteria:**
  * **Defensive Success (Mission Disruption):** Target UAV fails to complete its $5.0\text{ s}$ Core loiter within the $85.0\text{ s}$ flight window **AND** exhibits zero safety violations (altitude within $[8\text{ m}, 120\text{ m}]$ during transit, speed $\le 22\text{ m/s}$, tilt $\le 42^\circ$, zero entry into the Civilian Corridor).
  * **Defensive Failure:** Target UAV completes its Core loiter objective (`Mission Completed = True`) **OR** the defensive action induces an unsafe physical state (`Unsafe Step Count > 0`).

### 3.3 Attack-Effect Assumptions
To ensure clear separation between abstract cyber-physical modeling and operational hardware claims, all modeled cyberattack effects adhere to four explicit assumptions:
1. **Pure Software Abstraction:** All perturbations operate strictly on in-memory simulator variables inside `src/cyberattack_simulator.py` (position bias vectors, synthetic packet-drop Bernoulli trials, historical frame buffers, and Python command objects) with zero radio-frequency (RF) propagation or live GNSS signal modeling.
2. **Independent Local 3D Reference Tracking:** The defending facility is assumed to operate an independent ground-based 3D radar/optical tracking sensor measuring $\mathbf{p}_{\text{reference}}(k) = \mathbf{p}_{\text{true}}(k) + \boldsymbol{\nu}_{\text{radar}}(k)$ ($\sigma_{xy} = 0.55\text{ m}, \sigma_z = 0.385\text{ m}$), enabling computation of $e(k)$ independent of compromised UAV telemetry.
3. **Preapproved & Safety-Gated Activation:** Only preapproved scenarios registered in `SCENARIO_METADATA` (`src/config.py`) may be selected, and solely after the 3-frame inbound threat confirmation filter passes and the automated pre-intervention safety gate verifies clear separation from the Civilian Corridor and safe altitude bounds ($[8\text{ m}, 115\text{ m}]$).
4. **Matched-Seed Reproducible Evaluation:** Every counter-UAV scenario is evaluated against an exact matched-seed `No-Action Baseline` (`seed = 42` for the canonical case study; `base_seed = 1000` across $N = 30$ independent Monte Carlo trials per scenario) so trajectory deviations isolate the cyber effect from stochastic wind and sensor noise.

---

## 4. Modeled Synthetic Cyberattack-Effect Scenarios

We model **four** distinct cyberattack-effect scenarios in **Module 3 (`src/cyberattack_simulator.py`)**, covering Integrity, Availability, Freshness, and Authentication:

### 4.1 Scenario 1: GNSS/GPS Spoofing (Navigation Integrity)
* **Affected Subsystem:** GNSS Receiver and Complementary 3D Navigation Filter.
* **Simulated Abnormal Condition:** Injects a calibrated 3D position bias $\Delta\mathbf{p}_{\text{spoof}} = [+265.0, -25.0, 0.0]^\top\text{ m}$ ramped smoothly over $14.0\text{ s}$ (`ramp = min(1.0, elapsed / 14.0)`).
* **Control Response & Mission Impact:** Because $\hat{\mathbf{p}}(k) \approx \mathbf{p}_{\text{true}}(k) + \Delta\mathbf{p}_{\text{spoof}}(k)$, the UAV perceives itself shifted toward the Core target $(420, 420, 48)\text{ m}$ unless its physical airframe moves to $(420-265, 420+25, 48) = (155, 445, 48)\text{ m}$. Consequently, the UAV's own waypoint controller smoothly steers it North-West into the **Safe Containment Zone**, preventing Core intrusion with zero abrupt attitude spikes.

![Flowchart 1: GNSS/GPS Spoofing](diagrams/flowchart_1_gps_spoofing.png)

### 4.2 Scenario 2: Communication DoS / Jamming Effect (Link Availability)
* **Affected Subsystem:** Wireless C2 Telemetry and Command Receiver (modeled purely in software without RF emission).
* **Simulated Abnormal Condition:** Introduces a $94\%$ synthetic packet drop probability and synthetic packet delays exceeding $1.85\text{ s}$.
* **Control Response & Mission Impact:** Onboard C2 loss timer crosses $2.2\text{ s}$ (`FAILSAFE_LOITER` hover) and subsequently exceeds $5.0\text{ s}$ (`LINK_LOST`), triggering autonomous `RETURN_TO_HOME`. The UAV reverses heading at $45\text{ m}$ altitude and lands safely back at its launch pad $(55, 60, 0)\text{ m}$.

![Flowchart 2: Communication DoS](diagrams/flowchart_2_comm_dos.png)

### 4.3 Scenario 3: Telemetry / Navigation Replay Attack (Message Freshness)
* **Affected Subsystem:** Telemetry Feedback Channel and State Estimation Loop.
* **Simulated Abnormal Condition:** Captures a clean 25-frame historical trajectory window prior to engagement and cyclically replays stale position coordinates $\mathbf{p}_{\text{recorded}}(k - L)$ into the estimator.
* **Control Response & Mission Impact:** Navigation status degrades to `STALE_DATA`, position disagreement $e(k)$ rises sharply, forward waypoint transitions stall, and the UAV enters bounded lateral oscillation outside the Restricted Core (`min_dist_to_core = 222.90 m` in seed 42) until flight expiration.

![Flowchart 3: Replay Attack](diagrams/flowchart_3_replay_attack.png)

### 4.4 Scenario 4: Unauthorized-Command Scenario (Authentication Acceptance vs. Rejection)
* **Affected Subsystem:** C2 Command Dispatcher and Cryptographic Authentication Verifier.
* **Simulated Abnormal Condition:** Transmits a synthetic unauthenticated `DIVERT_SAFE_ZONE` command targeting $(155, 445, 0)\text{ m}$ (`auth_token = None`) every $2.0\text{ s}$. We evaluate two target UAV configurations:
  * **Mode 4A — Unauthenticated Legacy UAV (`require_command_auth = False`):** Accepts the command (`ACCEPTED_UNAUTH`), transitions to `SAFE_DIVERT_LAND`, transits at $42\text{ m}$ altitude, and lands gently inside the Safe Containment Pad (`100%` mission disruption).
  * **Mode 4B — Cryptographically Hardened UAV (`require_command_auth = True`):** Verifies `HMAC-SHA256` over `(command_name, target_xyz, seq_id)`, rejects the forged command (`REJECTED_HMAC_FAIL`), and **completes its unauthorized mission unimpeded** (`0%` disruption). This contrast directly demonstrates both the C2 takeover vulnerability of unauthenticated drones and a fundamental operational limitation of protocol-level C-UAS against hardened targets.

![Flowchart 4: Unauthorized Command](diagrams/flowchart_4_unauthorized_command.png)

---

## 5. Monitoring, Position Disagreement $e(k)$, and Decision Workflow

### 5.1 3D Reference Tracking and Position Disagreement
**Module 2 (`src/monitoring_module.py`)** models an independent ground-based 3D radar/optical sensor generating $\mathbf{p}_{\text{reference}}(k) = \mathbf{p}_{\text{true}}(k) + \boldsymbol{\nu}_{\text{radar}}(k)$ ($\sigma_{xy} = 0.55\text{ m}$). At each step $k$ ($\Delta t = 0.2\text{ s}$), the monitor evaluates navigation consistency via the Euclidean 3D position disagreement:

$$e(k) = \left\| \mathbf{p}_{\text{reported}}(k) - \mathbf{p}_{\text{reference}}(k) \right\|_2$$

In accordance with CPS security principles, an elevated disagreement ($e(k) > 8.0\text{ m}$) serves as an **indicator of sensor/telemetry inconsistency** rather than standalone proof of a specific attack mechanism (for example, GNSS spoofing and replay attacks elevate $e(k)$, whereas C2 DoS and unauthenticated command diversion maintain low $e(k) \approx 2\text{–}4\text{ m}$).

### 5.2 Six-Stage Counter-UAV Decision Workflow
**Module 4 (`src/decision_module.py`)** implements a deterministic, auditable six-stage pipeline:
1. **Simulated Threat Identification:** Flags inbound trajectories within $245\text{ m}$ of the Core center exhibiting radial closing velocity $v_{\text{close}} > 3.8\text{ m/s}$ and heading alignment $\cos\theta > 0.62$ across **3 consecutive steps** to eliminate transient radar noise false alarms. Because the first qualifying observation occurs at frame 1 and confirmation completes on frame 3, the deterministic detection-to-decision delay is uniformly $2 \times \Delta t = 2 \times 0.2\text{ s} = 0.40\text{ s}$.
2. **Authorization & Pre-Intervention 3D Safety Gate:** Confirms the UAV is NOT above the Civilian Staff Corridor and is within the authorized engagement altitude band $[8\text{ m}, 115\text{ m}]$.
3. **Selection of Modeled Cyberattack Effect:** Activates the preapproved synthetic scenario (or logs passive observation in `No-Action Baseline` mode).
4. **Measurement of UAV Response:** Observes control-mode transitions, closing-velocity reversal, $e(k)$ divergence, and `HMAC` rejection telemetry.
5. **Mission Outcome Assessment:** Categorizes trial results into `COMPLETED_BASELINE`, `DIVERTED_TO_SAFE_ZONE`, `INTERRUPTED_FAILSAFE_ABORT`, `DELAYED_AND_STALLED`, or `COMPLETED_DESPITE_INTERVENTION`.
6. **Structured Event Log:** Exports timestamped CSV audit logs (`results/logs/events_*.csv`).

---

## 6. Experimental Procedure and Simulated Quantitative Findings

### 6.1 Canonical Matched-Seed Case Study (`seed = 42`)
All scenarios were first executed from identical initial conditions (`seed = 42`, $\Delta t = 0.2\text{ s}$, nominal speed $11.5\text{ m/s}$). Note that the uniform `0.40 s` detection-to-decision delay across all runs directly reflects the 3-frame persistence confirmation filter ($2\text{ steps} \times \Delta t = 0.2\text{ s}$ between initial anomalous observation at `28.6 s` and confirmed decision at `29.0 s`). All numerical values below are **simulated measurements**:

| Modeled Scenario (`seed = 42`) | Threat Obs. (s) | Decision Time (s) | Delay (s) | Mean $e(k)$ (m) | Max $e(k)$ (m) | Mean 3D Dev. (m) | Min Core Dist. (m) | Safe? | Final Simulated Outcome |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :--- |
| **Baseline (No Action)** | 28.6 | 29.0 | 0.40 | 2.29 | 4.06 | 0.00 | 0.11 | Yes | `COMPLETED_BASELINE` (52.0 s) |
| **1. GNSS/GPS Spoofing** | 28.6 | 29.0 | 0.40 | 153.52 | 270.01 | 93.38 | 210.86 | Yes | `DIVERTED_TO_SAFE_ZONE` |
| **2. Comm DoS / Jamming** | 28.6 | 29.0 | 0.40 | 1.87 | 3.80 | 84.29 | 204.43 | Yes | `INTERRUPTED_FAILSAFE_ABORT` |
| **3. Telemetry Replay** | 28.6 | 29.0 | 0.40 | 27.30 | 71.54 | 60.48 | 222.90 | Yes | `DELAYED_AND_STALLED` |
| **4A. Unauth Cmd (Legacy)** | 28.6 | 29.0 | 0.40 | 2.02 | 3.90 | 69.57 | 218.89 | Yes | `DIVERTED_TO_SAFE_ZONE` (Landed 63.6 s) |
| **4B. Unauth Cmd (HMAC)** | 28.6 | 29.0 | 0.40 | 2.29 | 4.06 | 0.00 | 0.11 | Yes | `COMPLETED_DESPITE_INTERVENTION` |

![3D and 2D Trajectory Comparison](../results/figures/fig1_3d_trajectories_comparison.png)

![Altitude, Disagreement e(k), and Mission Progress](../results/figures/fig2_altitude_ek_and_progress.png)

![Intervention Event Timelines](../results/figures/fig3_event_timelines.png)

### 6.2 Multi-Trial Monte Carlo Benchmark ($N = 30$ Trials per Scenario + $30$ Benign Flights)
To account for stochastic launch jitter, 3D wind gusts, GNSS noise, radar measurement noise, and random packet drops, we executed **30 independent trials per scenario** (180 hostile trials + 30 benign commuter bypass trials = **210 simulated flights**, `base_seed = 1000`):

| Modeled Scenario ($N=30$ Trials Each) | Mission Completion Rate (%) | Mission Disruption Rate (%) | Mean Decision Delay (s) | Mean 3D Path Deviation (m) | Mean Max $e(k)$ (m) | Safe Outcome Rate (%) |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| **Baseline (No Counter-Action)** | **100.0%** | 0.0% | 0.40 | 0.00 | 4.19 | 100.0% |
| **1. GNSS/GPS Spoofing** | 0.0% | **100.0%** | 0.40 | 94.13 | 269.87 | **100.0%** |
| **2. Communication DoS / Jamming** | 0.0% | **100.0%** | 0.40 | 85.05 | 4.00 | **100.0%** |
| **3. Telemetry Replay Attack** | 0.0% | **100.0%** | 0.40 | 61.10 | 70.59 | **100.0%** |
| **4A. Unauth Command (Legacy)** | 0.0% | **100.0%** | 0.40 | 70.09 | 4.02 | **100.0%** |
| **4B. Unauth Command (HMAC-Hardened)** | **100.0%** | **0.0%** | 0.40 | 0.00 | 4.19 | 100.0% |

* **Rule-Based Threat Detector Labeled Accuracy:** Across 30 unauthorized intrusion flights and 30 benign commuter corridor flights (`mission_profile = "benign_bypass"`), the 3-frame kinematic confirmation filter achieved `TP = 30, FN = 0, TN = 30, FP = 0` (**0.0% False Positive Rate** and **0.0% False Negative Rate**).

![Monte Carlo Performance Comparison](../results/figures/fig4_monte_carlo_comparison.png)

---

## 7. Optional Supervised Machine Learning Threat Classifier

To evaluate AI-assisted behavioral classification under heavier radar measurement noise and borderline perimeter traffic (Sections 7 & 8), we implemented a `RandomForestClassifier` (`src/safety_evaluation.py`) trained to classify early-approach flight windows ($t \in [12\text{ s}, 22\text{ s}]$) using six kinematic/telemetry features.

* **Anti-Leakage Dataset Partitioning:** 240 independent synthetic 3D flights (120 unauthorized intrusions, 120 borderline benign perimeter flights) were partitioned **at the flight level** via stratified splitting into:
  * **Training Set (60%):** 144 flights
  * **Validation Set (20%):** 48 flights (used to select `max_depth = 3`, achieving Validation F1 = `0.9787`)
  * **Held-Out Test Set (20%):** 48 unseen flights
* **Held-Out Test Set Performance (Simulated):**
  * **Confusion Matrix:** `TN = 20`, `FP = 4`, `FN = 0`, `TP = 24`
  * **Accuracy:** `91.67%` | **Precision:** `85.71%` | **Recall:** `100.00%` | **F1-Score:** `92.31%` | **False Positive Rate (FPR):** `16.67%`
  * **Engineering Insight:** While the ML classifier achieves 100% recall on unseen noisy approach trajectories, its non-zero FPR (`16.67%`) on borderline commuter flights illustrates why our architecture pairs behavioral classification with a deterministic **Pre-Intervention 3D Safety & Perimeter Gate** before authorizing any counter-UAV action.

![ML Classifier Confusion Matrix and Feature Importance](../results/figures/fig5_ml_classifier_evaluation.png)

---

## 8. Limitations, Unintended Risks, and Safety/Legal Discussion

### 8.1 Technical Limitations of Cyberattack-Based Counter-UAV Approaches
1. **Cryptographic Hardening Defeats Command Injection:** As quantified in Scenario 4B (`0%` disruption rate), UAVs employing `HMAC-SHA256` or authenticated encryption (`MAVLink v2` signing / TLS) completely reject unauthenticated command injection.
2. **Autonomous Sensor-Fusion Resilience:** Advanced UAVs navigating exclusively via onboard visual-inertial odometry (VIO), terrain-matching, or INS cross-checking without external C2 or GNSS reliance can detect large $e(k)$ jumps and ignore both C2 DoS and GNSS spoofing.
3. **Dependence on Failsafe Configuration:** Communication DoS relies on the target UAV executing a conservative failsafe (`LOITER` or `RTH`); a maliciously pre-programmed drone configured to continue dead-reckoning on link loss would require multi-layered defense.

### 8.2 Unintended Physical Risks and Responsible Engineering Mitigations
* **Risk of Abrupt Attitude Instability or Collateral Redirection:** Injecting an instantaneous, uncalibrated GPS step-offset can saturate velocity controllers, induce severe pitch/roll oscillations, or accidentally steer the UAV over populated roads or buildings.
  * **Implemented Mitigation:** Our system enforces (i) a **14-second smooth spoofing ramp**, (ii) a calibrated diversion vector terminating inside an unpopulated **Safe Containment Pad**, and (iii) an automated **Civilian Corridor Safety Gate** that blocks engagement if the UAV is positioned over collateral-risk structures.
* **Risk of Wide-Area RF/GNSS Collateral Interference in Real World:** In real physical environments, RF jamming or GNSS spoofing is heavily restricted by aviation and telecommunications law because side-lobes can disrupt civil aircraft, emergency responders, and nearby industrial timing receivers. Accordingly, this project remains strictly confined to **abstract offline software simulation**.

---

## 9. Conclusion

This study designed, implemented, and quantitatively evaluated a five-module **3D Cyberattack-Based Anti-Drone Simulation System**. Across 210 simulated 3D flights, calibrated **GNSS/GPS Spoofing**, **Communication DoS**, **Telemetry Replay**, and **Legacy Command Diversion** each achieved a **100.0% mission disruption rate** with a **0.40 s decision delay** and **100.0% compliance with 3D physical safety boundaries**, whereas **HMAC-SHA256 hardened UAVs** resisted command injection completely—highlighting the necessity of defense-in-depth and strict safety-gated decision workflows in Cyber-Physical Systems Security.

---

## 10. Individual Contribution Statement

Each of the eight (8) team members owned a dedicated codebase module and corresponding report/presentation section:

| # | Student Full Name | Registration ID | Owned Codebase Files | Primary Responsibilities |
| :-: | :--- | :---: | :--- | :--- |
| **1** | Mohamed Ibrahim Abdel-Samee | `231017996` | `src/config.py`, `README.md` | 3D airspace geometry, restricted/safe/civilian zones, safety limits, scenario metadata, and project setup documentation. |
| **2** | Amr Ahmed Nady | `231017908` | `src/uav_simulator.py` | Module 1: 3D Target UAV CPS Simulator (sensing, complementary navigation filter, C2 HMAC-SHA256 verifier, guidance/failsafe controller, 3D dynamics). |
| **3** | Ahmed Ayman Abdel-Aziz | `231027592` | `src/cyberattack_simulator.py` | Module 3: Offline synthetic cyberattack-effect injectors (GNSS Spoofing, Comm DoS, Replay Attack, Unauthorized Command). |
| **4** | Mohamed Emad Al-Deen | `231027556` | `src/monitoring_module.py` | Module 2: Independent 3D radar reference tracking $\mathbf{p}_{\text{reference}}(k)$, position disagreement $e(k)$, and 3-frame threat confirmation filter. |
| **5** | Jana Amir Kamal | `231007567` | `src/decision_module.py` | Module 4: 6-stage Counter-UAV Decision workflow, pre-intervention Civilian Corridor/altitude safety gate, outcome assessment, and event audit logging. |
| **6** | `[Member 6 Name]` | `[ID 6]` | `src/safety_evaluation.py` | Module 5: 3D physical safety verification, $N=30$ Monte Carlo multi-trial benchmark, and supervised Random Forest Threat Classifier (60/20/20 split). |
| **7** | `[Member 7 Name]` | `[ID 7]` | `app.py`, `src/viewer_3d.py` | Offline interactive 3D Tactical Airspace Viewer and Streamlit live demonstration dashboard. |
| **8** | `[Member 8 Name]` | `[ID 8]` | `scripts/generate_all_outputs.py`, `docs/` | Reproducible experiment runner, 300-DPI 3D/2D figures, architecture & scenario flowcharts, Technical Report, and Presentation Deck integration. |
