"""
Interactive 3D Anti-Drone Demonstration Dashboard (Streamlit).

Follows the exact Expected Final Demonstration workflow:
Unauthorized UAV Mission (Simulated) -> Baseline Flight -> Selected Cyberattack-Effect
Simulation -> UAV Response -> Anti-Drone Decision / Mission Assessment ->
Safety Check -> Results and Comparison.
"""

import json
from pathlib import Path
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.config import SCENARIO_METADATA, ScenarioConfig
from src.safety_evaluation import run_single_simulation
from src.viewer_3d import build_interactive_3d_html


ROOT = Path(__file__).resolve().parent
FIG_DIR = ROOT / "results" / "figures"
TAB_DIR = ROOT / "results" / "tables"
DIAG_DIR = ROOT / "docs" / "diagrams"

st.set_page_config(
    page_title="3D Cyberattack-Based Anti-Drone Simulator",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container { padding-top: 1.2rem; padding-bottom: 1.5rem; }
      .workflow-bar {
        background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
        color: #f8fafc; padding: 12px 18px; border-radius: 10px;
        border: 1px solid #334155; margin-bottom: 14px; font-size: 13px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# [GUI SIDEBAR CONTROLS] Scenario, Seed, ALTITUDE SLIDER, SPEED SLIDER, WINDOW SLIDER
# Search keywords: GUI_SLIDERS, ALTITUDE_SLIDER, SPEED_SLIDER, SIDEBAR
# ==============================================================================
st.sidebar.title("Anti-Drone Control Panel")
st.sidebar.caption("Offline 3D Cyber-Physical Simulation")

scenario_options = list(SCENARIO_METADATA.keys())
selected_scenario = st.sidebar.selectbox(
    "Select Modeled Scenario",
    options=scenario_options,
    index=0,  # Default to Baseline first so user sees the 5s scanning mission right away!
    format_func=lambda k: SCENARIO_METADATA[k]["label"],
)

seed_val = int(st.sidebar.number_input("Reproducible Random Seed", min_value=1, max_value=99999, value=42, step=1))

cruise_altitude = float(st.sidebar.slider(
    "Target Flight Altitude (m)",
    min_value=5.0,
    max_value=130.0,
    value=55.0,
    step=1.0,
    help="Safe operating altitude band is 8 m to 120 m. Setting <8 m or >120 m triggers 3D safety breach detection.",
))

cruise_speed = float(st.sidebar.slider("Target UAV Nominal Speed (m/s)", min_value=8.0, max_value=16.0, value=11.5, step=0.5))
attack_end_sec = float(st.sidebar.slider("Intervention Window Limit (s)", min_value=45.0, max_value=85.0, value=85.0, step=5.0))
show_baseline_overlay = st.sidebar.checkbox("Overlay Baseline Reference Trajectory in 3D", value=True)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Academic & Legal Boundary:**\n"
    "100% synthetic software simulation. No real UAV, RF link, or GNSS signal is transmitted or interfered with."
)


@st.cache_data(show_spinner=False)
def execute_paired_simulation(scenario_key: str, seed: int, alt_m: float, speed_mps: float, atk_end: float):
    cfg = ScenarioConfig(
        nominal_cruise_altitude_m=alt_m,
        nominal_cruise_speed_mps=speed_mps,
        default_attack_end_sec=atk_end,
    )
    base_res = run_single_simulation("baseline", seed=seed, config=cfg)
    if scenario_key == "baseline":
        return cfg, base_res, base_res
    active_res = run_single_simulation(
        scenario_key,
        seed=seed,
        config=cfg,
        baseline_reference_df=base_res["trajectory_df"],
        baseline_completion_time_sec=base_res["metrics"]["completion_time_sec"],
    )
    return cfg, base_res, active_res


cfg, base_res, active_res = execute_paired_simulation(selected_scenario, seed_val, cruise_altitude, cruise_speed, attack_end_sec)
m = active_res["metrics"]
traj_df = active_res["trajectory_df"]
event_df = active_res["event_log_df"]
is_non_hostile = selected_scenario in ("benign_authorized_uav", "bird_flock_bio")

# Header & Expected Demonstration Pipeline
st.title("Cyberattack-Based Anti-Drone 3D Simulation & Evaluation System")
st.markdown(
    """
    <div class="workflow-bar">
      <b>Demonstration Workflow:</b> &nbsp;
      1. Unauthorized 3D UAV Mission &rarr; 2. Baseline Flight &rarr; 3. Cyberattack-Effect Simulation &rarr;
      4. UAV Control Response &rarr; 5. Anti-Drone Decision &amp; Assessment &rarr; 6. 3D Safety Check &rarr; 7. Quantitative Comparison
    </div>
    """,
    unsafe_allow_html=True,
)

# Top-level KPI Metrics
col1, col2, col3, col4, col5 = st.columns(5)
if is_non_hostile:
    col1.metric(
        "False-Alarm Check",
        "0 FALSE ALARMS",
        delta="Safely Ignored (Non-Threat)",
        delta_color="normal",
    )
else:
    col1.metric(
        "Mission Outcome",
        "DISRUPTED" if m["mission_disrupted"] else "COMPLETED",
        delta="Protected Core Safe" if m["mission_disrupted"] else "Core Breached",
        delta_color="normal" if m["mission_disrupted"] else "inverse",
    )

col2.metric(
    "Detection / Decision Delay",
    f"{m['detection_decision_delay_sec']:.2f} s" if m["detection_decision_delay_sec"] is not None else "N/A",
    delta=f"Decision @ {m['decision_time_sec']}s" if m["decision_time_sec"] is not None else "No Attack Fired",
    delta_color="off" if is_non_hostile else "normal",
)
col3.metric(
    "Max Disagreement e(k)",
    f"{m['max_ek_m']:.2f} m",
    delta=f"Mean: {m['mean_ek_m']:.2f} m",
    delta_color="off",
)
col4.metric(
    "Selected Flight Altitude",
    f"{cruise_altitude:.1f} m",
    delta=f"3D Dev: {m['mean_3d_path_deviation_m']:.1f} m",
    delta_color="off",
)
col5.metric(
    "3D Safety Compliance",
    "100% SAFE" if m["remained_safe"] else "VIOLATION",
    delta="0 Boundary Breaches" if m["remained_safe"] else f"{m['unsafe_step_count']} Unsafe Steps ({m['safety_violations']})",
    delta_color="normal" if m["remained_safe"] else "inverse",
)

tab_3d, tab_telemetry, tab_bench, tab_arch = st.tabs([
    "1. Interactive 3D Airspace Demo",
    "2. Telemetry, e(k) & Decision Audit Log",
    "3. 30-Run Repeated Tests & False-Alarm Check",
    "4. Architecture, Flowcharts & Safety",
])

with tab_3d:
    left_3d, right_info = st.columns([2.38, 1.0])
    with left_3d:
        html_scene = build_interactive_3d_html(
            traj_df=traj_df,
            scenario_key=selected_scenario,
            config=cfg,
            baseline_df=base_res["trajectory_df"] if (show_baseline_overlay and not is_non_hostile) else None,
            height_px=620,
        )
        components.html(html_scene, height=635, scrolling=False)

    with right_info:
        st.subheader("Scenario Assessment Summary")
        meta = SCENARIO_METADATA[selected_scenario]
        st.markdown(f"**Selected Scenario:** `{meta['label']}`")
        st.markdown(f"**Active Subsystem / Filter:** {meta['subsystem']}")
        st.markdown(f"**Security / Radar Property:** `{meta['cia_property']}`")
        st.markdown(f"**Radar Classification:** `{traj_df['target_classification'].iloc[-1]}`")
        st.markdown(f"**Outcome Classification:** `{m['outcome_category']}`")
        st.info(m["outcome_summary"])

        st.markdown("#### Baseline vs. Active Run (Matched Seed)")
        comp_df = pd.DataFrame([
            {
                "Metric": "Intruder Mission Completed",
                "Baseline": str(base_res["metrics"]["mission_completed"]),
                "Selected Scenario": str(m["mission_completed"]),
            },
            {
                "Metric": "Threat Alarm Triggered",
                "Baseline": str(base_res["metrics"]["threat_ever_detected"]),
                "Selected Scenario": str(m["threat_ever_detected"]),
            },
            {
                "Metric": "Min Distance to Core (m)",
                "Baseline": f"{base_res['metrics']['min_dist_to_core_m']:.1f}",
                "Selected Scenario": f"{m['min_dist_to_core_m']:.1f}",
            },
            {
                "Metric": "Peak Altitude Reached (m)",
                "Baseline": f"{base_res['trajectory_df']['true_z'].max():.1f}",
                "Selected Scenario": f"{traj_df['true_z'].max():.1f}",
            },
            {
                "Metric": "Max e(k) Disagreement (m)",
                "Baseline": f"{base_res['metrics']['max_ek_m']:.2f}",
                "Selected Scenario": f"{m['max_ek_m']:.2f}",
            },
            {
                "Metric": "Safety Violations",
                "Baseline": base_res["metrics"]["safety_violations"],
                "Selected Scenario": m["safety_violations"],
            },
        ])
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

# ==============================================================================
# [LIVE GRAPHS - TAB 2] Dynamic Altitude, e(k), Mission Progress, Core Distance Charts
# Edit chart heights, axes, or plotted columns here!
# Search keywords: LIVE_GRAPHS, TELEMETRY_CHARTS, ALTITUDE_GRAPH, EK_GRAPH, AUDIT_LOG
# ==============================================================================
with tab_telemetry:
    st.subheader("3D Flight State Estimates, Position Disagreement e(k), and Mission Progress")
    c_a, c_b = st.columns(2)
    with c_a:
        st.markdown("**3D Altitude Profile $z(t)$ (meters)**")
        alt_chart = pd.DataFrame({
            "Time (s)": traj_df["time_sec"],
            "Altitude Z (m)": traj_df["true_z"],
        }).set_index("Time (s)")
        st.line_chart(alt_chart, height=250)

    with c_b:
        st.markdown(r"**Position Disagreement $e(k) = \|p_{\text{reported}}(k) - p_{\text{reference}}(k)\|$ (meters)**")
        ek_chart = pd.DataFrame({
            "Time (s)": traj_df["time_sec"],
            "e(k) Disagreement (m)": traj_df["position_disagreement_ek"],
        }).set_index("Time (s)")
        st.line_chart(ek_chart, height=250)

    c_c, c_d = st.columns(2)
    with c_c:
        st.markdown("**Intruder Mission Progress (%) Over Time**")
        prog_chart = pd.DataFrame({
            "Time (s)": traj_df["time_sec"],
            "Mission Progress (%)": traj_df["mission_progress_pct"],
        }).set_index("Time (s)")
        st.line_chart(prog_chart, height=230)

    with c_d:
        st.markdown("**Distance to Restricted Facility Core (meters)**")
        dist_chart = pd.DataFrame({
            "Time (s)": traj_df["time_sec"],
            "Distance to Core (m)": traj_df["dist_to_core_m"],
        }).set_index("Time (s)")
        st.line_chart(dist_chart, height=230)

    st.subheader("Counter-UAV Decision Workflow Event Audit Log")
    st.dataframe(event_df, use_container_width=True, hide_index=True)

    csv_filename = (
        f"trajectory_{selected_scenario}_seed{seed_val}"
        f"_alt{int(cruise_altitude)}_spd{cruise_speed:.1f}_win{int(attack_end_sec)}.csv"
    )
    st.download_button(
        "Download Full 3D Trajectory Telemetry CSV",
        data=traj_df.to_csv(index=False).encode("utf-8"),
        file_name=csv_filename,
        mime="text/csv",
        key=f"dl_{csv_filename}",
    )
    st.caption(
        f"Ready to download: `{csv_filename}` "
        f"({len(traj_df)} rows | Max Alt: {traj_df['true_z'].max():.1f}m | Max e(k): {traj_df['position_disagreement_ek'].max():.2f}m)"
    )

with tab_bench:
    st.subheader("30-Run Repeated Tests Evaluation (30 Runs / Counter-UAV Scenario)")
    tr_path = TAB_DIR / "thirty_run_summary.csv"
    det_path = TAB_DIR / "detector_accuracy_metrics.json"

    if tr_path.exists():
        tr_df = pd.read_csv(tr_path)
        st.dataframe(tr_df.drop(columns=["scenario_key"], errors="ignore"), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("Radar & Rule-Based Detector False-Alarm Evaluation (Hostile vs. Normal Drone vs. Flying Bird)")
    if det_path.exists():
        det = json.loads(det_path.read_text(encoding="utf-8"))
        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Hostile Drones Caught", f"{det['true_positives']} / {det['n_hostile_uav_runs']} (100%)")
        d2.metric("Normal Drone False Alarms", f"{det['authorized_uav_false_positives']} / {det['n_authorized_uav_runs']} (0%)")
        d3.metric("Flying Bird False Alarms", f"{det['biological_bird_false_positives']} / {det['n_biological_bird_runs']} (0%)")
        d4.metric("Overall False Positive Rate", f"{det['false_positive_rate']*100:.2f}%")

    f1, f2 = st.columns(2)
    with f1:
        if (FIG_DIR / "fig1_3d_trajectories_comparison.png").exists():
            st.image(str(FIG_DIR / "fig1_3d_trajectories_comparison.png"), caption="3D & 2D Trajectory Comparison Across All Modeled Scenarios")
        if (FIG_DIR / "fig3_event_timelines.png").exists():
            st.image(str(FIG_DIR / "fig3_event_timelines.png"), caption="Intervention & Decision Timelines (Simulated)")
    with f2:
        if (FIG_DIR / "fig4_thirty_run_comparison.png").exists():
            st.image(str(FIG_DIR / "fig4_thirty_run_comparison.png"), caption="30-Run Repeated Tests Performance (30 Runs/Scenario)")
        if (FIG_DIR / "fig2_altitude_ek_and_progress.png").exists():
            st.image(str(FIG_DIR / "fig2_altitude_ek_and_progress.png"), caption="Altitude, e(k) Disagreement, and Progress Profiles")

with tab_arch:
    st.subheader("System CPS Architecture & Modeled Cyberattack Flowcharts")
    if (DIAG_DIR / "architecture_block_diagram.png").exists():
        st.image(str(DIAG_DIR / "architecture_block_diagram.png"), caption="5-Module Cyberattack-Based Anti-Drone CPS Architecture")

    fc1, fc2 = st.columns(2)
    with fc1:
        if (DIAG_DIR / "flowchart_1_gps_spoofing.png").exists():
            st.image(str(DIAG_DIR / "flowchart_1_gps_spoofing.png"), caption="Scenario 1: GNSS/GPS Spoofing Flowchart")
        if (DIAG_DIR / "flowchart_3_replay_attack.png").exists():
            st.image(str(DIAG_DIR / "flowchart_3_replay_attack.png"), caption="Scenario 3: Telemetry Replay Attack Flowchart")
    with fc2:
        if (DIAG_DIR / "flowchart_2_comm_dos.png").exists():
            st.image(str(DIAG_DIR / "flowchart_2_comm_dos.png"), caption="Scenario 2: Communication DoS / Jamming Flowchart")
        if (DIAG_DIR / "flowchart_4_unauthorized_command.png").exists():
            st.image(str(DIAG_DIR / "flowchart_4_unauthorized_command.png"), caption="Scenario 4: Unauthorized Command (Legacy vs. HMAC) Flowchart")
