"""
Reproducible Experiment Runner, 3D Figure Generator, Architecture & Flowchart Diagram Builder.

Executes:
1. Baseline + all 4 Cyberattack Scenario families + Authorized Drone Pass-By + Flying Bird Pass-By.
2. 30-run repeated tests suite (30 runs x 6 counter-UAV scenarios + 30 normal drones + 30 flying birds = 240 flights).
3. High-resolution (300 DPI) 3D & 2D quantitative plots in `results/figures/`.
4. High-resolution 5-Module Architecture Block Diagram + 4 Attack Flowcharts in `docs/diagrams/`.
5. Standalone Interactive 3D Airspace HTML demo in `results/interactive_3d_airspace.html`.
"""

import json
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import HOSTILE_SCENARIO_KEYS, SCENARIO_METADATA, ScenarioConfig
from src.safety_evaluation import run_30_trial_suite, run_single_simulation
from src.viewer_3d import build_interactive_3d_html


FIG_DIR = ROOT / "results" / "figures"
TAB_DIR = ROOT / "results" / "tables"
LOG_DIR = ROOT / "results" / "logs"
DIAG_DIR = ROOT / "docs" / "diagrams"


def ensure_dirs() -> None:
    for d in (FIG_DIR, TAB_DIR, LOG_DIR, DIAG_DIR):
        d.mkdir(parents=True, exist_ok=True)


def draw_cylinder_wireframe_3d(ax, cx: float, cy: float, r: float, z_max: float, color: str, alpha: float = 0.14) -> None:
    theta = np.linspace(0, 2 * np.pi, 45)
    z_grid = np.linspace(0, z_max, 2)
    T, Z = np.meshgrid(theta, z_grid)
    X = cx + r * np.cos(T)
    Y = cy + r * np.sin(T)
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0, shade=False)
    ax.plot(cx + r * np.cos(theta), cy + r * np.sin(theta), np.zeros_like(theta), color=color, lw=1.4, alpha=0.85)
    ax.plot(cx + r * np.cos(theta), cy + r * np.sin(theta), np.full_like(theta, z_max), color=color, lw=1.0, ls="--", alpha=0.65)


# ==============================================================================
# [GRAPH 1: 3D & 2D TRAJECTORY COMPARISON] Saves results/figures/fig1_3d_trajectories_comparison.png
# Edit 3D camera angle (view_init), colors, axis limits, or legend here!
# Search keywords: GRAPH_1, PLOT_3D, FIG1, TRAJECTORY_GRAPH
# ==============================================================================
def generate_3d_trajectory_figure(cfg: ScenarioConfig, single_runs: dict) -> None:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})
    fig = plt.figure(figsize=(15.5, 10), dpi=300)

    ax3d = fig.add_subplot(1, 2, 1, projection="3d")
    draw_cylinder_wireframe_3d(ax3d, cfg.core_restricted_zone.center_x, cfg.core_restricted_zone.center_y, cfg.core_restricted_zone.radius, cfg.core_restricted_zone.max_alt, "#dc2626", alpha=0.14)
    draw_cylinder_wireframe_3d(ax3d, cfg.safe_diversion_zone.center_x, cfg.safe_diversion_zone.center_y, cfg.safe_diversion_zone.radius, 75.0, "#16a34a", alpha=0.14)
    draw_cylinder_wireframe_3d(ax3d, cfg.civilian_hazard_zone.center_x, cfg.civilian_hazard_zone.center_y, cfg.civilian_hazard_zone.radius, 75.0, "#7c3aed", alpha=0.10)

    for sc_key, res in single_runs.items():
        df = res["trajectory_df"]
        meta = SCENARIO_METADATA[sc_key]
        ls = "--" if sc_key == "baseline" else (":" if sc_key in ("benign_authorized_uav", "bird_flock_bio") else ("-." if sc_key == "unauth_command_hardened" else "-"))
        lw = 2.3 if sc_key in HOSTILE_SCENARIO_KEYS else 1.8
        ax3d.plot(df["true_x"], df["true_y"], df["true_z"], label=meta["short_label"], color=meta["color"], linestyle=ls, linewidth=lw)
        ax3d.scatter(df["true_x"].iloc[-1], df["true_y"].iloc[-1], df["true_z"].iloc[-1], color=meta["color"], s=30)

    ax3d.scatter([cfg.launch_point[0]], [cfg.launch_point[1]], [cfg.launch_point[2]], color="#0f172a", marker="^", s=70, label="Launch Pad")
    ax3d.set_xlim(0, 600)
    ax3d.set_ylim(0, 600)
    ax3d.set_zlim(0, 130)
    ax3d.set_xlabel("East X (m)")
    ax3d.set_ylabel("North Y (m)")
    ax3d.set_zlabel("Altitude Z (m)")
    ax3d.set_title("3D Airspace Trajectory Comparison (Attacks & Non-Threat Pass-Bys)", fontweight="bold")
    ax3d.view_init(elev=27, azim=-52)
    ax3d.legend(loc="upper left", fontsize=8, framealpha=0.9)

    ax2d = fig.add_subplot(1, 2, 2)
    ax2d.add_patch(Circle((cfg.early_warning_zone.center_x, cfg.early_warning_zone.center_y), cfg.early_warning_zone.radius, facecolor="#fef3c7", edgecolor="#f59e0b", lw=1.5, ls="--", alpha=0.55, label="Early-Warning Buffer"))
    ax2d.add_patch(Circle((cfg.core_restricted_zone.center_x, cfg.core_restricted_zone.center_y), cfg.core_restricted_zone.radius, facecolor="#fee2e2", edgecolor="#dc2626", lw=2.0, alpha=0.75, label="Restricted Industrial Core"))
    ax2d.add_patch(Circle((cfg.safe_diversion_zone.center_x, cfg.safe_diversion_zone.center_y), cfg.safe_diversion_zone.radius, facecolor="#dcfce7", edgecolor="#16a34a", lw=1.8, alpha=0.75, label="Safe Containment Pad"))
    ax2d.add_patch(Circle((cfg.civilian_hazard_zone.center_x, cfg.civilian_hazard_zone.center_y), cfg.civilian_hazard_zone.radius, facecolor="#ede9fe", edgecolor="#7c3aed", lw=1.5, alpha=0.65, label="Civilian Corridor (No-Harm)"))

    for sc_key, res in single_runs.items():
        df = res["trajectory_df"]
        meta = SCENARIO_METADATA[sc_key]
        ls = "--" if sc_key == "baseline" else (":" if sc_key in ("benign_authorized_uav", "bird_flock_bio") else ("-." if sc_key == "unauth_command_hardened" else "-"))
        ax2d.plot(df["true_x"], df["true_y"], color=meta["color"], linestyle=ls, lw=2.1, label=meta["short_label"])
        ax2d.scatter(df["true_x"].iloc[-1], df["true_y"].iloc[-1], color=meta["color"], s=36, zorder=5)

    ax2d.set_xlim(0, 600)
    ax2d.set_ylim(0, 600)
    ax2d.set_aspect("equal")
    ax2d.grid(True, linestyle=":", alpha=0.6)
    ax2d.set_xlabel("East X (m)")
    ax2d.set_ylabel("North Y (m)")
    ax2d.set_title("Horizontal Plan View & Protected Facility Zones", fontweight="bold")
    ax2d.legend(loc="lower right", fontsize=7.8, ncol=2, framealpha=0.92)

    plt.tight_layout(pad=2.0, w_pad=3.2)
    fig.savefig(FIG_DIR / "fig1_3d_trajectories_comparison.png", dpi=300)
    plt.close(fig)


# ==============================================================================
# [GRAPH 2: ALTITUDE, E(K) & PROGRESS] Saves results/figures/fig2_altitude_ek_and_progress.png
# Search keywords: GRAPH_2, FIG2, ALTITUDE_PLOT, EK_PLOT
# ==============================================================================
def generate_telemetry_and_ek_figure(cfg: ScenarioConfig, single_runs: dict) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), dpi=300, sharex=True)

    ax0 = axes[0]
    ax0.axhline(cfg.safety_limits.max_safe_flight_altitude, color="#dc2626", ls="--", lw=1.2, label="Max Safe Altitude (120m)")
    ax0.axhline(cfg.safety_limits.min_safe_flight_altitude, color="#ca8a04", ls=":", lw=1.2, label="Min Cruise Floor (8m)")
    for sc_key in HOSTILE_SCENARIO_KEYS:
        df = single_runs[sc_key]["trajectory_df"]
        meta = SCENARIO_METADATA[sc_key]
        ax0.plot(df["time_sec"], df["true_z"], color=meta["color"], lw=2.0, label=meta["short_label"])
    ax0.set_ylabel("Altitude Z (m)")
    ax0.set_title("3D Altitude Profile, Position Disagreement e(k), and Mission Progress", fontweight="bold")
    ax0.grid(True, ls=":", alpha=0.6)
    ax0.legend(loc="upper right", ncol=3, fontsize=8)

    ax1 = axes[1]
    ax1.axhline(8.0, color="#475569", ls="--", lw=1.2, label="Inconsistency Threshold (8.0m)")
    for sc_key in HOSTILE_SCENARIO_KEYS:
        df = single_runs[sc_key]["trajectory_df"]
        meta = SCENARIO_METADATA[sc_key]
        ax1.plot(df["time_sec"], df["position_disagreement_ek"], color=meta["color"], lw=2.0, label=meta["short_label"])
    ax1.set_ylabel("Disagreement e(k) (m)")
    ax1.grid(True, ls=":", alpha=0.6)
    ax1.legend(loc="upper left", ncol=3, fontsize=8)

    ax2 = axes[2]
    ax2.axhline(100.0, color="#dc2626", ls="--", lw=1.2, label="Unauthorized Objective Complete (100%)")
    for sc_key in HOSTILE_SCENARIO_KEYS:
        df = single_runs[sc_key]["trajectory_df"]
        meta = SCENARIO_METADATA[sc_key]
        ax2.plot(df["time_sec"], df["mission_progress_pct"], color=meta["color"], lw=2.0, label=meta["short_label"])
    ax2.set_xlabel("Simulation Time (s)")
    ax2.set_ylabel("Mission Progress (%)")
    ax2.set_ylim(-3, 106)
    ax2.grid(True, ls=":", alpha=0.6)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig2_altitude_ek_and_progress.png", dpi=300)
    plt.close(fig)


# ==============================================================================
# [GRAPH 3: INTERVENTION TIMELINES] Saves results/figures/fig3_event_timelines.png
# Search keywords: GRAPH_3, FIG3, TIMELINE_GRAPH
# ==============================================================================
def generate_timeline_figure(single_runs: dict) -> None:
    fig, ax = plt.subplots(figsize=(12, 5.2), dpi=300)
    keys = HOSTILE_SCENARIO_KEYS
    y_positions = np.arange(len(keys))[::-1]

    for idx, sc_key in enumerate(keys):
        y = y_positions[idx]
        m = single_runs[sc_key]["metrics"]
        meta = SCENARIO_METADATA[sc_key]
        t_end = m["flight_duration_sec"]

        ax.barh(y, t_end, left=0.0, height=0.38, color="#e2e8f0", edgecolor="#94a3b8")
        if m["decision_time_sec"] is not None and sc_key != "baseline":
            ax.barh(y, max(0.5, t_end - m["decision_time_sec"]), left=m["decision_time_sec"], height=0.38, color=meta["color"], alpha=0.32)

        if m["first_anomaly_time_sec"] is not None:
            ax.scatter(m["first_anomaly_time_sec"], y, color="#f59e0b", marker="o", s=85, zorder=5, label="1. Threat Observed" if idx == 0 else "")
        if m["decision_time_sec"] is not None:
            ax.scatter(m["decision_time_sec"], y, color="#2563eb", marker="D", s=80, zorder=6, label="2. Decision & Cyber Action" if idx == 0 else "")
        if m["response_observed_time_sec"] is not None:
            ax.scatter(m["response_observed_time_sec"], y, color="#9333ea", marker="s", s=80, zorder=7, label="3. UAV Response Measured" if idx == 0 else "")

        end_marker = "X" if m["mission_disrupted"] else "*"
        end_color = "#16a34a" if m["mission_disrupted"] else "#dc2626"
        ax.scatter(t_end, y, color=end_color, marker=end_marker, s=130, zorder=8)
        ax.text(t_end + 1.2, y, m["outcome_category"], va="center", fontsize=8.5, fontweight="bold", color=end_color)

    ax.set_yticks(y_positions)
    ax.set_yticklabels([SCENARIO_METADATA[k]["short_label"] for k in keys], fontweight="bold")
    ax.set_xlim(0, 108)
    ax.set_xlabel("Simulation Time (seconds)")
    ax.set_title("Intervention Timeline: Threat Detection -> Safety Gate -> Cyber Action -> Final Outcome", fontweight="bold")
    ax.grid(True, axis="x", ls=":", alpha=0.6)
    ax.legend(loc="lower right", fontsize=8.5, framealpha=0.95)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig3_event_timelines.png", dpi=300)
    plt.close(fig)


# ==============================================================================
# [GRAPH 4: 30-RUN REPEATED TESTS BARS] Saves results/figures/fig4_thirty_run_comparison.png
# Search keywords: GRAPH_4, FIG4, 30_RUN_GRAPH, BAR_CHART
# ==============================================================================
def generate_thirty_run_figure(summary_df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8), dpi=300)
    labels = [SCENARIO_METADATA[k]["short_label"] for k in summary_df["scenario_key"]]
    colors = [SCENARIO_METADATA[k]["color"] for k in summary_df["scenario_key"]]
    x = np.arange(len(labels))

    axes[0].bar(x - 0.18, summary_df["Mission Disruption Rate (%)"], width=0.35, color="#16a34a", label="Mission Disrupted (%)")
    axes[0].bar(x + 0.18, summary_df["Mission Completion Rate (%)"], width=0.35, color="#dc2626", label="Unauthorized Completed (%)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, rotation=28, ha="right", fontsize=8.5)
    axes[0].set_ylabel("Percentage of Runs (%)")
    axes[0].set_ylim(0, 112)
    axes[0].set_title("Mission Disruption vs. Completion (30 Runs/Scenario)", fontweight="bold", fontsize=10)
    axes[0].legend(fontsize=8)
    axes[0].grid(True, axis="y", ls=":", alpha=0.6)

    bars = axes[1].bar(x, summary_df["Mean 3D Path Deviation (m)"], width=0.55, color=colors)
    for b in bars:
        axes[1].text(b.get_x() + b.get_width() / 2, b.get_height() + 2.0, f"{b.get_height():.1f}m", ha="center", fontsize=8)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, rotation=28, ha="right", fontsize=8.5)
    axes[1].set_ylabel("Mean 3D Trajectory Deviation (m)")
    axes[1].set_title("3D Path Deviation Relative to Baseline", fontweight="bold", fontsize=10)
    axes[1].grid(True, axis="y", ls=":", alpha=0.6)

    axes[2].bar(x - 0.18, summary_df["Safe Outcome Rate (%)"], width=0.35, color="#0284c7", label="Safe Outcome Rate (%)")
    ax2_twin = axes[2].twinx()
    ax2_twin.plot(x + 0.18, summary_df["Mean Detection/Decision Delay (s)"], color="#ea580c", marker="o", lw=2.0, label="Decision Delay (s)")
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(labels, rotation=28, ha="right", fontsize=8.5)
    axes[2].set_ylabel("Safe Outcome Rate (%)", color="#0284c7")
    axes[2].set_ylim(0, 115)
    ax2_twin.set_ylabel("Detection/Decision Delay (s)", color="#ea580c")
    ax2_twin.set_ylim(0, 1.5)
    axes[2].set_title("3D Safety Compliance & Decision Delay", fontweight="bold", fontsize=10)
    axes[2].grid(True, axis="y", ls=":", alpha=0.6)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig4_thirty_run_comparison.png", dpi=300)
    plt.close(fig)


def _draw_box(ax, x, y, w, h, title, body, fc="#f8fafc", ec="#1e293b", title_color="#0f172a") -> None:
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.02", facecolor=fc, edgecolor=ec, linewidth=1.8)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center", fontsize=10, fontweight="bold", color=title_color)
    if body:
        ax.text(x + w / 2, y + h * 0.33, body, ha="center", va="center", fontsize=8.3, color="#334155")


def _draw_arrow(ax, p1, p2, label="", color="#334155", y_offset=0.022) -> None:
    arr = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=15, linewidth=1.7, color=color)
    ax.add_patch(arr)
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(
            mx,
            my + y_offset,
            label,
            ha="center",
            va="center",
            fontsize=8,
            color=color,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.92),
        )


# ==============================================================================
# [DIAGRAM: 5-MODULE ARCHITECTURE BLOCK DIAGRAM] Saves docs/diagrams/architecture_block_diagram.png
# Search keywords: ARCHITECTURE_DIAGRAM, BLOCK_DIAGRAM
# ==============================================================================
def generate_architecture_diagram() -> None:
    fig, ax = plt.subplots(figsize=(14, 7.5), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "Cyberattack-Based Anti-Drone 3D System Architecture (Offline Simulation)", ha="center", va="center", fontsize=14, fontweight="bold", color="#0f172a")

    uav_bg = FancyBboxPatch((0.03, 0.14), 0.38, 0.75, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor="#eff6ff", edgecolor="#2563eb", linewidth=2.0, linestyle="--")
    ax.add_patch(uav_bg)
    ax.text(0.22, 0.86, "Module 1: Target Airspace Entity (3D UAV / Bio)", ha="center", fontsize=11, fontweight="bold", color="#1d4ed8")

    _draw_box(ax, 0.06, 0.69, 0.32, 0.12, "Sensing & C2 Receiver Layer", "3D GNSS, Barometer, IMU + C2 Command/HMAC Verifier", fc="#ffffff", ec="#3b82f6")
    _draw_box(ax, 0.06, 0.52, 0.32, 0.12, "Navigation & State Estimator", "Complementary 3D Filter -> Perceived State p_hat(k)", fc="#ffffff", ec="#3b82f6")
    _draw_box(ax, 0.06, 0.35, 0.32, 0.12, "Guidance & Contingency Controller", "3D Waypoint Tracker | Hover | RTH | Safe Divert", fc="#ffffff", ec="#3b82f6")
    _draw_box(ax, 0.06, 0.18, 0.32, 0.12, "Actuation & 3D Physical Plant", "6-DoF Kinematics/Dynamics -> True State p_true(k)", fc="#ffffff", ec="#3b82f6")

    _draw_arrow(ax, (0.22, 0.69), (0.22, 0.64))
    _draw_arrow(ax, (0.22, 0.52), (0.22, 0.47))
    _draw_arrow(ax, (0.22, 0.35), (0.22, 0.30))

    def_bg = FancyBboxPatch((0.49, 0.14), 0.48, 0.75, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor="#f0fdf4", edgecolor="#16a34a", linewidth=2.0)
    ax.add_patch(def_bg)
    ax.text(0.73, 0.86, "Authorized Anti-Drone Defensive System", ha="center", fontsize=11, fontweight="bold", color="#15803d")

    _draw_box(ax, 0.53, 0.68, 0.40, 0.13, "Module 2: 3D Monitoring & Bio/RF Filter", "3D Radar p_ref(k), Micro-Doppler Bird Filter,\nDisagreement e(k) & 3-Frame Threat Detection", fc="#ffffff", ec="#16a34a")
    _draw_box(ax, 0.53, 0.50, 0.40, 0.13, "Module 4: Counter-UAV Decision Module", "Threat Confirm -> Auth & Safety Gate -> Select Scenario\n-> Structured Event Audit Log", fc="#ffffff", ec="#0284c7")
    _draw_box(ax, 0.53, 0.32, 0.40, 0.13, "Module 3: Cyberattack-Effect Simulator", "Synthetic Injection: (1) GPS Spoofing  (2) Comm DoS\n(3) Replay Attack  (4) Unauthorized Command", fc="#fff7ed", ec="#ea580c")
    _draw_box(ax, 0.53, 0.16, 0.40, 0.12, "Module 5: 3D Safety & Evaluation Module", "Geofence, Altitude, Speed/Tilt, Civilian Corridor\n& 30-Run Repeated Tests", fc="#faf5ff", ec="#7c3aed")

    _draw_arrow(ax, (0.73, 0.68), (0.73, 0.63))
    _draw_arrow(ax, (0.73, 0.50), (0.73, 0.45))
    _draw_arrow(ax, (0.38, 0.26), (0.53, 0.74), "3D Radar p_ref(k) + RF/Micro-Doppler", color="#0f766e", y_offset=-0.045)
    _draw_arrow(ax, (0.53, 0.38), (0.38, 0.74), "Synthetic Cyber Effect", color="#ea580c", y_offset=0.055)
    _draw_arrow(ax, (0.38, 0.20), (0.53, 0.20), "True 3D State Safety Audit", color="#7c3aed", y_offset=0.028)

    ax.text(0.5, 0.05, "Safety Boundary: 100% Offline Synthetic Simulation — Zero RF Transmission, Zero Hardware Jamming/Spoofing", ha="center", fontsize=9.5, style="italic", color="#475569")

    plt.tight_layout()
    fig.savefig(DIAG_DIR / "architecture_block_diagram.png", dpi=300)
    plt.close(fig)


def generate_attack_flowchart(filename: str, title: str, accent: str, steps: list[tuple[str, str]]) -> None:
    fig, ax = plt.subplots(figsize=(8.5, 9.5), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, title, ha="center", va="center", fontsize=12.5, fontweight="bold", color="#0f172a")

    n = len(steps)
    top_y = 0.84
    gap = 0.78 / n
    box_h = min(0.105, gap * 0.74)

    for i, (st_title, st_desc) in enumerate(steps):
        y = top_y - i * gap
        fc = "#fff7ed" if i == 2 else ("#f0fdf4" if i == n - 1 else "#f8fafc")
        ec = accent if i in (2, 3) else "#334155"
        _draw_box(ax, 0.10, y, 0.80, box_h, f"Step {i+1}: {st_title}", st_desc, fc=fc, ec=ec)
        if i < n - 1:
            next_y = top_y - (i + 1) * gap
            _draw_arrow(ax, (0.5, y), (0.5, next_y + box_h), color=accent)

    plt.tight_layout()
    fig.savefig(DIAG_DIR / filename, dpi=300)
    plt.close(fig)


# ==============================================================================
# [DIAGRAMS: 4 ATTACK FLOWCHARTS] Saves docs/diagrams/flowchart_1..4.png
# Search keywords: FLOWCHARTS, ATTACK_FLOWCHARTS
# ==============================================================================
def generate_all_flowcharts() -> None:
    generate_attack_flowchart(
        "flowchart_1_gps_spoofing.png",
        "Flowchart 1: GNSS/GPS Spoofing Counter-UAV Scenario",
        "#ea580c",
        [
            ("Hostile Rotorcraft Detected", "3D radar confirms Rotorcraft Micro-Doppler + RF closing toward Core."),
            ("Authorization & 3D Safety Check", "Verify UAV is clear of Civilian Corridor & within safe altitude [8m, 120m]."),
            ("Synthetic GNSS Bias Injection", "Ramp smooth 3D spoofing offset [+265m, -25m, 0m] over 14s in simulator."),
            ("Navigation Integrity Shift", "UAV estimator perceives drift toward Core; e(k) rises smoothly above 8m."),
            ("Closed-Loop Control Response", "Waypoint controller steers physical UAV North-West to correct perceived error."),
            ("Safe Mission Disruption", "UAV hovers harmlessly inside Safe Containment Zone; Core remains unbreached."),
        ],
    )

    generate_attack_flowchart(
        "flowchart_2_comm_dos.png",
        "Flowchart 2: Communication DoS / Jamming Effect Scenario",
        "#dc2626",
        [
            ("Hostile Rotorcraft Detected", "Monitoring confirms inbound unauthorized UAV trajectory toward Core Zone."),
            ("Authorization & 3D Safety Check", "Confirm engagement airspace safety and preapproved non-kinetic policy."),
            ("Synthetic Link Degradation", "Inject 94% synthetic packet loss & >1.8s C2 delay (zero real RF emission)."),
            ("Availability Loss Timer", "Onboard C2 watchdog exceeds 2.2s timeout -> LINK_LOST after 5.0s."),
            ("Contingency Failsafe Activation", "UAV transitions MISSION_TRACK -> FAILSAFE_LOITER -> RETURN_TO_HOME."),
            ("Safe Mission Interruption", "UAV aborts ingress, flies back to Launch Pad, and lands safely."),
        ],
    )

    generate_attack_flowchart(
        "flowchart_3_replay_attack.png",
        "Flowchart 3: Telemetry / Navigation Replay Attack Scenario",
        "#9333ea",
        [
            ("Clean Telemetry Buffering", "Simulator records valid 3D trajectory frames prior to perimeter breach."),
            ("Hostile Threat Confirmation & Safety Gate", "Decision module authorizes replay perturbation outside Core Zone."),
            ("Stale Frame Injection", "Replace live position feedback with cyclical 25-frame historical buffer."),
            ("Freshness Violation & e(k) Growth", "Estimator receives frozen stale coordinates; nav_status = STALE_DATA."),
            ("Guidance Stall & Lateral Drift", "Controller fails to advance waypoints; UAV oscillates outside Core radius."),
            ("Mission Stalled / Prevented", "Flight window expires without Core entry while maintaining safe 3D altitude."),
        ],
    )

    generate_attack_flowchart(
        "flowchart_4_unauthorized_command.png",
        "Flowchart 4: Unauthorized-Command Scenario (Legacy vs. HMAC-Hardened)",
        "#0891b2",
        [
            ("Hostile Approach & Safety Gate", "Confirm unauthorized approach and verify Safe Containment Pad availability."),
            ("Synthetic Command Injection", "Transmit unauthenticated DIVERT_SAFE_ZONE (155, 445, 0) command on C2 model."),
            ("Onboard Authentication Branch", "UAV checks require_command_auth policy & HMAC-SHA256 signature."),
            ("Branch A: Legacy Unauthenticated UAV", "Command ACCEPTED_UNAUTH -> UAV diverts & lands on Safe Pad (Disrupted)."),
            ("Branch B: HMAC-Hardened UAV", "Command REJECTED_HMAC_FAIL -> Audit logged; UAV ignores spoofed command."),
            ("Security Insight & Limitation", "Proves control risk on legacy UAVs & necessity of fallback vs. hardened UAVs."),
        ],
    )


def main() -> None:
    print("[1/4] Preparing output directories...")
    ensure_dirs()
    cfg = ScenarioConfig()

    print("[2/4] Running canonical 3D simulations across all 8 scenarios (seed=42)...")
    single_runs = {}
    base_run = run_single_simulation("baseline", seed=42, config=cfg)
    single_runs["baseline"] = base_run
    base_df = base_run["trajectory_df"]
    base_comp_t = base_run["metrics"]["completion_time_sec"]

    for sc_key in SCENARIO_METADATA:
        if sc_key == "baseline":
            continue
        single_runs[sc_key] = run_single_simulation(
            sc_key,
            seed=42,
            config=cfg,
            baseline_reference_df=base_df,
            baseline_completion_time_sec=base_comp_t,
        )

    single_metrics_rows = []
    for sc_key, res in single_runs.items():
        res["trajectory_df"].to_csv(LOG_DIR / f"trajectory_{sc_key}_seed42.csv", index=False)
        res["event_log_df"].to_csv(LOG_DIR / f"events_{sc_key}_seed42.csv", index=False)
        single_metrics_rows.append(res["metrics"])
    pd.DataFrame(single_metrics_rows).to_csv(TAB_DIR / "single_case_study_seed42.csv", index=False)

    print("[3/4] Running 30-run repeated tests (30 x 6 hostile scenarios + 30 normal drones + 30 flying birds)...")
    summary_df, trials_df, detector_stats = run_30_trial_suite(n_trials_per_scenario=30, base_seed=1000, config=cfg)
    summary_df.to_csv(TAB_DIR / "thirty_run_summary.csv", index=False)
    trials_df.to_csv(TAB_DIR / "thirty_run_all_trials.csv", index=False)
    (TAB_DIR / "detector_accuracy_metrics.json").write_text(json.dumps(detector_stats, indent=2), encoding="utf-8")

    print("[4/4] Generating 300-DPI 3D/2D figures, architecture diagram, 4 flowcharts, and standalone 3D HTML...")
    generate_3d_trajectory_figure(cfg, single_runs)
    generate_telemetry_and_ek_figure(cfg, single_runs)
    generate_timeline_figure(single_runs)
    generate_thirty_run_figure(summary_df)
    generate_architecture_diagram()
    generate_all_flowcharts()

    html_3d = build_interactive_3d_html(
        traj_df=single_runs["baseline"]["trajectory_df"],
        scenario_key="baseline",
        config=cfg,
        baseline_df=base_df,
        height_px=720,
        all_scenarios={k: v["trajectory_df"] for k, v in single_runs.items()},
    )
    (ROOT / "results" / "interactive_3d_airspace.html").write_text(html_3d, encoding="utf-8")

    print("\n=== SUMMARY OF 30-RUN REPEATED TESTS ===")
    print(summary_df.to_string(index=False))
    print("\n=== DETECTOR FALSE-ALARM STATS (HOSTILE vs. AUTHORIZED UAV vs. FLYING BIRD) ===")
    print(detector_stats)


if __name__ == "__main__":
    main()
