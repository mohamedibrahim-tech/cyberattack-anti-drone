"""
Interactive 3D Anti-Drone Demonstration Dashboard (Streamlit).

Course: Cyber Physical Systems Security (CCY4301) — AASTMT Smart Village
Follows the exact Section 11 Expected Final Demonstration workflow:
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
      .safety-banner {
        background: #fefce8; color: #713f12; border-left: 4px solid #eab308;
        padding: 8px 14px; border-radius: 6px; font-size: 12.5px; margin-bottom: 12px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# Sidebar Controls
st.sidebar.title("Anti-Drone Control Panel")
st.sidebar.caption("Offline 3D Cyber-Physical Simulation")

scenario_options = list(SCENARIO_METADATA.keys())
selected_scenario = st.sidebar.selectbox(
    "Select Modeled Scenario",
    options=scenario_options,
    index=1,  # Default to GPS Spoofing for immediate visual impact
    format_func=lambda k: SCENARIO_METADATA[k]["label"],
)

seed_val = int(st.sidebar.number_input("Reproducible Random Seed", min_value=1, max_value=99999, value=42, step=1))
cruise_speed = float(st.sidebar.slider("Target UAV Nominal Speed (m/s)", min_value=8.0, max_value=16.0, value=11.5, step=0.5))
attack_end_sec = float(st.sidebar.slider("Intervention Window Limit (s)", min_value=45.0, max_value=85.0, value=85.0, step=5.0))
show_baseline_overlay = st.sidebar.checkbox("Overlay Baseline Reference Trajectory in 3D", value=True)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Academic & Legal Boundary:**\n"
    "100% synthetic software simulation. No real UAV, RF link, or GNSS signal is transmitted or interfered with."
)


@st.cache_data(show_spinner=False)
def execute_paired_simulation(scenario_key: str, seed: int, speed_mps: float, atk_end: float):
    cfg = ScenarioConfig(nominal_cruise_speed_mps=speed_mps, default_attack_end_sec=atk_end)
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


cfg, base_res, active_res = execute_paired_simulation(selected_scenario, seed_val, cruise_speed, attack_end_sec)
m = active_res["metrics"]
traj_df = active_res["trajectory_df"]
event_df = active_res["event_log_df"]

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
col1.metric(
    "Mission Outcome",
    "DISRUPTED" if m["mission_disrupted"] else "COMPLETED",
    delta="Protected Core Safe" if m["mission_disrupted"] else "Core Breached",
    delta_color="normal" if m["mission_disrupted"] else "inverse",
)
col2.metric(
    "Detection / Decision Delay",
    f"{m['detection_decision_delay_sec']:.2f} s" if m["detection_decision_delay_sec"] is not None else "0.00 s",
    delta=f"Decision @ {m['decision_time_sec']}s" if m["decision_time_sec"] is not None else "Baseline",
)
col3.metric(
    "Max Disagreement e(k)",
    f"{m['max_ek_m']:.2f} m",
    delta=f"Mean: {m['mean_ek_m']:.2f} m",
    delta_color="off",
)
col4.metric(
    "Mean 3D Path Deviation",
    f"{m['mean_3d_path_deviation_m']:.1f} m",
    delta=f"Max: {m['max_3d_path_deviation_m']:.1f} m",
    delta_color="off",
)
col5.metric(
    "3D Safety Compliance",
    "100% SAFE" if m["remained_safe"] else "VIOLATION",
    delta="0 Boundary Breaches" if m["remained_safe"] else f"{m['unsafe_step_count']} Unsafe Steps",
    delta_color="normal" if m["remained_safe"] else "inverse",
)

tab_3d, tab_telemetry, tab_bench, tab_arch = st.tabs([
    "1. Interactive 3D Airspace Demo",
    "2. Telemetry, e(k) & Decision Audit Log",
    "3. Multi-Trial Benchmark & ML Classifier",
    "4. Architecture, Flowcharts & Safety",
])

with tab_3d:
    left_3d, right_info = st.columns([2.35, 1.0])
    with left_3d:
        html_scene = build_interactive_3d_html(
            traj_df=traj_df,
            scenario_key=selected_scenario,
            config=cfg,
            baseline_df=base_res["trajectory_df"] if show_baseline_overlay else None,
            height_px=590,
        )
        components.html(html_scene, height=605, scrolling=False)

    with right_info:
        st.subheader("Scenario Assessment Summary")
        meta = SCENARIO_METADATA[selected_scenario]
        st.markdown(f"**Selected Scenario:** `{meta['label']}`")
        st.markdown(f"**Affected UAV Subsystem:** {meta['subsystem']}")
        st.markdown(f"**Targeted Security Property:** `{meta['cia_property']}`")
        st.markdown(f"**Outcome Classification:** `{m['outcome_category']}`")
        st.info(m["outcome_summary"])

        st.markdown("#### Baseline vs. Active Run (Matched Seed)")
        comp_df = pd.DataFrame([
            {
                "Metric": "Mission Completed",
                "Baseline": str(base_res["metrics"]["mission_completed"]),
                "Selected Scenario": str(m["mission_completed"]),
            },
            {
                "Metric": "Min Distance to Core (m)",
                "Baseline": f"{base_res['metrics']['min_dist_to_core_m']:.1f}",
                "Selected Scenario": f"{m['min_dist_to_core_m']:.1f}",
            },
            {
                "Metric": "Max e(k) Disagreement (m)",
                "Baseline": f"{base_res['metrics']['max_ek_m']:.2f}",
                "Selected Scenario": f"{m['max_ek_m']:.2f}",
            },
            {
                "Metric": "Final Control Mode",
                "Baseline": str(base_res["trajectory_df"]["control_mode"].iloc[-1]),
                "Selected Scenario": str(traj_df["control_mode"].iloc[-1]),
            },
            {
                "Metric": "Safety Violations",
                "Baseline": base_res["metrics"]["safety_violations"],
                "Selected Scenario": m["safety_violations"],
            },
        ])
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

with tab_telemetry:
    st.subheader("3D Flight State Estimates, Position Disagreement e(k), and Mission Progress")
    c_a, c_b = st.columns(2)
    with c_a:
        st.markdown("**3D Altitude Profile $z(t)$ vs. Baseline (meters)**")
        alt_chart = pd.DataFrame({
            "Time (s)": traj_df["time_sec"],
            "Selected Scenario Z (m)": traj_df["true_z"],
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
        st.markdown("**Mission Progress (%) Over Time**")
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

    st.download_button(
        "Download Full 3D Trajectory Telemetry CSV",
        data=traj_df.to_csv(index=False).encode("utf-8"),
        file_name=f"trajectory_{selected_scenario}_seed{seed_val}.csv",
        mime="text/csv",
    )

with tab_bench:
    st.subheader("Multi-Trial Quantitative Evaluation (Monte Carlo Suite, N = 30 Trials / Scenario)")
    mc_path = TAB_DIR / "monte_carlo_summary.csv"
    ml_path = TAB_DIR / "ml_and_detector_metrics.json"

    if mc_path.exists():
        mc_df = pd.read_csv(mc_path)
        st.dataframe(mc_df.drop(columns=["scenario_key"], errors="ignore"), use_container_width=True, hide_index=True)

    f1, f2 = st.columns(2)
    with f1:
        if (FIG_DIR / "fig1_3d_trajectories_comparison.png").exists():
            st.image(str(FIG_DIR / "fig1_3d_trajectories_comparison.png"), caption="3D & 2D Trajectory Comparison (Simulated)")
        if (FIG_DIR / "fig3_event_timelines.png").exists():
            st.image(str(FIG_DIR / "fig3_event_timelines.png"), caption="Intervention & Decision Timelines (Simulated)")
    with f2:
        if (FIG_DIR / "fig4_monte_carlo_comparison.png").exists():
            st.image(str(FIG_DIR / "fig4_monte_carlo_comparison.png"), caption="Monte Carlo Performance Measures (N=30 Trials/Scenario)")
        if (FIG_DIR / "fig2_altitude_ek_and_progress.png").exists():
            st.image(str(FIG_DIR / "fig2_altitude_ek_and_progress.png"), caption="Altitude, e(k) Disagreement, and Progress Profiles")

    st.markdown("---")
    st.subheader("Supervised ML Threat Classifier Evaluation (60% Train / 20% Validation / 20% Test)")
    if ml_path.exists():
        ml_data = json.loads(ml_path.read_text(encoding="utf-8"))
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Test Accuracy", f"{ml_data['accuracy']*100:.2f}%")
        m2.metric("Precision", f"{ml_data['precision']*100:.2f}%")
        m3.metric("Recall", f"{ml_data['recall']*100:.2f}%")
        m4.metric("F1-Score", f"{ml_data['f1_score']*100:.2f}%")
        m5.metric("False Positive Rate", f"{ml_data['false_positive_rate']*100:.2f}%")

        if (FIG_DIR / "fig5_ml_classifier_evaluation.png").exists():
            st.image(str(FIG_DIR / "fig5_ml_classifier_evaluation.png"), caption="Random Forest Classifier Confusion Matrix & Feature Importances (Held-Out Test Split)")

with tab_arch:
    st.subheader("System CPS Architecture & Modeled Cyberattack Flowcharts")
    if (DIAG_DIR / "architecture_block_diagram.png").exists():
        st.image(str(DIAG_DIR / "architecture_block_diagram.png"), caption="5-Module Cyberattack-Based Anti-Drone Architecture")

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
