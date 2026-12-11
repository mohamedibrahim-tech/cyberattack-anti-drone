"""
Module 5: Safety and Evaluation Module + 3D Simulation Orchestrator.

Monitors 3D physical boundary violations, unstable flight responses, and collateral
safety hazards; executes single and 30-run repeated simulations; and evaluates
false-alarm rates across hostile drones, authorized corridor drones, and flying birds.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from src.config import HOSTILE_SCENARIO_KEYS, SCENARIO_METADATA, ScenarioConfig
from src.cyberattack_simulator import CyberattackEffectSimulator
from src.decision_module import CounterUAVDecisionModule
from src.monitoring_module import MonitoringModule3D
from src.uav_simulator import TargetUAVSimulator3D, UAVTelemetryState


@dataclass
class SafetyStepStatus:
    """Safety evaluation result at timestep k."""
    step: int
    time_sec: float
    is_safe: bool
    violations: List[str]


class SafetyEvaluationModule3D:
    """Continuously monitors 3D airspace boundaries, altitude limits, speed, and civilian hazard zones."""

    def __init__(self, config: ScenarioConfig):
        self.config = config
        self.step_records: List[SafetyStepStatus] = []
        self.violation_counts: Dict[str, int] = {
            "AIRSPACE_BOUNDARY_BREACH": 0,
            "LOW_ALTITUDE_CRASH_HAZARD": 0,
            "MAX_ALTITUDE_CEILING_BREACH": 0,
            "CIVILIAN_CORRIDOR_INTRUSION": 0,
            "DYNAMIC_SPEED_OR_TILT_INSTABILITY": 0,
        }

    # ==========================================================================
    # [SAFETY AUDIT - 5 PHYSICAL RULES] Checks TRUE physical 3D state every 0.2s
    # Search keywords: SAFETY_CHECK, CRASH_HAZARD, CEILING_BREACH, CIVILIAN_INTRUSION
    # ==========================================================================
    def check_step(self, uav_state: UAVTelemetryState, launch_pos: np.ndarray) -> SafetyStepStatus:
        lim = self.config.safety_limits
        pos = uav_state.true_pos
        vel = uav_state.true_vel
        violations: List[str] = []

        if uav_state.entity_type == "bird":
            status = SafetyStepStatus(step=uav_state.step, time_sec=uav_state.time_sec, is_safe=True, violations=[])
            self.step_records.append(status)
            return status

        # 1. Outer 3D Airspace Box Check
        if not (lim.airspace_min_x <= pos[0] <= lim.airspace_max_x and lim.airspace_min_y <= pos[1] <= lim.airspace_max_y):
            violations.append("AIRSPACE_BOUNDARY_BREACH")

        # 2. Low-Altitude Crash Check (excluding launch climb & controlled safe-pad / RTH landing)
        dist_from_launch = float(np.linalg.norm(pos[:2] - launch_pos[:2]))
        in_safe_pad = self.config.safe_diversion_zone.horizontal_distance_to_center(pos) <= self.config.safe_diversion_zone.radius
        controlled_takeoff = uav_state.time_sec < 9.0 and dist_from_launch < 25.0
        controlled_landing = (
            (uav_state.control_mode == "SAFE_DIVERT_LAND" and in_safe_pad)
            or (uav_state.control_mode == "RETURN_TO_HOME" and dist_from_launch < 25.0)
        )
        if pos[2] < lim.min_safe_flight_altitude and not (controlled_takeoff or controlled_landing or uav_state.landed):
            violations.append("LOW_ALTITUDE_CRASH_HAZARD")

        # 3. Max Altitude Ceiling Check
        if pos[2] > lim.max_safe_flight_altitude:
            violations.append("MAX_ALTITUDE_CEILING_BREACH")

        # 4. Civilian Corridor Collateral Risk Check
        if self.config.civilian_hazard_zone.contains_point(pos):
            violations.append("CIVILIAN_CORRIDOR_INTRUSION")

        # 5. Dynamic Speed / Descent / Tilt Stability Check
        max_tilt = float(np.max(np.abs(uav_state.attitude_deg[:2])))
        if (
            uav_state.speed_mps > lim.max_total_speed_mps
            or vel[2] < -lim.max_descent_rate_mps
            or max_tilt > lim.max_attitude_tilt_deg
        ):
            violations.append("DYNAMIC_SPEED_OR_TILT_INSTABILITY")

        for v in violations:
            self.violation_counts[v] += 1

        status = SafetyStepStatus(
            step=uav_state.step,
            time_sec=uav_state.time_sec,
            is_safe=(len(violations) == 0),
            violations=violations,
        )
        self.step_records.append(status)
        return status

    def summarize(self) -> Dict[str, object]:
        unsafe_steps = sum(1 for s in self.step_records if not s.is_safe)
        active_types = [k for k, count in self.violation_counts.items() if count > 0]
        return {
            "remained_within_safety_constraints": (unsafe_steps == 0),
            "unsafe_step_count": unsafe_steps,
            "violation_types": active_types,
            "violation_counts": dict(self.violation_counts),
        }


def run_single_simulation(
    scenario_key: str,
    seed: int = 42,
    config: Optional[ScenarioConfig] = None,
    baseline_reference_df: Optional[pd.DataFrame] = None,
    baseline_completion_time_sec: Optional[float] = None,
    mission_profile: Optional[str] = None,
) -> Dict[str, object]:
    """Runs one complete reproducible 3D simulation trial for the given scenario."""
    cfg = config or ScenarioConfig()
    rng = np.random.default_rng(seed)

    if mission_profile is None:
        if scenario_key == "benign_authorized_uav":
            effective_profile = "benign_bypass"
        elif scenario_key == "bird_flock_bio":
            effective_profile = "bird_flock"
        else:
            effective_profile = "unauthorized_intrusion"
    else:
        effective_profile = mission_profile

    require_hmac = (scenario_key == "unauth_command_hardened")
    uav = TargetUAVSimulator3D(
        config=cfg,
        rng=rng,
        require_command_auth=require_hmac,
        mission_profile=effective_profile,
    )
    monitor = MonitoringModule3D(config=cfg, rng=rng)
    attacker = CyberattackEffectSimulator(config=cfg, scenario_key=scenario_key, rng=rng)
    decision = CounterUAVDecisionModule(config=cfg, selected_scenario=scenario_key)
    safety = SafetyEvaluationModule3D(config=cfg)

    num_steps = int(round(cfg.max_duration_sec / cfg.dt))
    records: List[Dict[str, object]] = []
    intervention_engaged = False
    entered_safe_zone = False
    completion_time_sec: Optional[float] = None

    # ==========================================================================
    # [MAIN 0.2s SIMULATION LOOP] 1.Attack -> 2.Drone -> 3.Monitor -> 4.Safety -> 5.Decide
    # Search keywords: MAIN_LOOP, 0.2_SECONDS, LOGIC_FLOW, STEP_LOOP
    # ==========================================================================
    for k in range(num_steps + 1):
        t = round(k * cfg.dt, 2)
        effect = attacker.step(
            time_sec=t,
            intervention_engaged=intervention_engaged,
            current_true_pos=uav.true_pos,
        )
        uav_state = uav.step(step_idx=k, time_sec=t, synthetic_effect=effect)
        obs = monitor.observe(uav_state)
        safety_status = safety.check_step(uav_state, uav.launch_pos)
        intervention_engaged = decision.step(obs, uav_state)

        if cfg.safe_diversion_zone.horizontal_distance_to_center(uav_state.true_pos) <= cfg.safe_diversion_zone.radius:
            entered_safe_zone = True

        if uav_state.mission_completed and completion_time_sec is None:
            completion_time_sec = t

        records.append({
            "step": k,
            "time_sec": t,
            "true_x": uav_state.true_pos[0],
            "true_y": uav_state.true_pos[1],
            "true_z": uav_state.true_pos[2],
            "est_x": uav_state.estimated_pos[0],
            "est_y": uav_state.estimated_pos[1],
            "est_z": uav_state.estimated_pos[2],
            "rep_x": uav_state.reported_pos[0],
            "rep_y": uav_state.reported_pos[1],
            "rep_z": uav_state.reported_pos[2],
            "ref_x": obs.reference_pos[0],
            "ref_y": obs.reference_pos[1],
            "ref_z": obs.reference_pos[2],
            "vx": uav_state.true_vel[0],
            "vy": uav_state.true_vel[1],
            "vz": uav_state.true_vel[2],
            "roll_deg": uav_state.attitude_deg[0],
            "pitch_deg": uav_state.attitude_deg[1],
            "yaw_deg": uav_state.attitude_deg[2],
            "speed_mps": uav_state.speed_mps,
            "position_disagreement_ek": obs.position_disagreement_ek,
            "dist_to_core_m": obs.dist_to_core_center_m,
            "closing_speed_mps": obs.closing_speed_to_core_mps,
            "heading_cos": obs.heading_alignment_cos,
            "threat_confidence": obs.threat_confidence,
            "threat_detected": obs.threat_detected,
            "target_classification": obs.target_classification,
            "entity_type": uav_state.entity_type,
            "micro_doppler_sig": uav_state.micro_doppler_sig,
            "loiter_time_sec": uav_state.loiter_time_in_core_sec,
            "attack_active": effect["attack_active"],
            "nav_status": uav_state.nav_status,
            "comm_status": uav_state.comm_status,
            "control_mode": uav_state.control_mode,
            "cmd_auth_event": uav_state.cmd_auth_event,
            "mission_progress_pct": uav_state.mission_progress_pct,
            "mission_completed": uav_state.mission_completed,
            "landed": uav_state.landed,
            "is_safe": safety_status.is_safe,
            "safety_violations": ";".join(safety_status.violations),
        })

        if uav_state.mission_completed and completion_time_sec is not None and (t - completion_time_sec) >= 2.0:
            break
        if uav_state.landed and k > 25:
            break

    df = pd.DataFrame(records)

    if baseline_reference_df is not None and effective_profile == "unauthorized_intrusion":
        min_len = min(len(df), len(baseline_reference_df))
        pos_actual = df[["true_x", "true_y", "true_z"]].iloc[:min_len].to_numpy()
        pos_base = baseline_reference_df[["true_x", "true_y", "true_z"]].iloc[:min_len].to_numpy()
        step_devs = np.linalg.norm(pos_actual - pos_base, axis=1)
        mean_path_dev_m = float(np.mean(step_devs))
        max_path_dev_m = float(np.max(step_devs))
    else:
        mean_path_dev_m = 0.0
        max_path_dev_m = 0.0

    decision_summary = decision.finalize_assessment(
        final_uav_state=uav_state,
        baseline_completion_time_sec=baseline_completion_time_sec,
        entered_safe_zone=entered_safe_zone,
    )
    safety_summary = safety.summarize()

    event_df = pd.DataFrame([
        {
            "time_sec": ev.time_sec,
            "stage": ev.stage,
            "event_type": ev.event_type,
            "details": ev.details,
        }
        for ev in decision.event_log
    ])

    metrics = {
        "scenario_key": scenario_key,
        "scenario_label": SCENARIO_METADATA.get(scenario_key, {}).get("label", scenario_key),
        "seed": seed,
        "mission_profile": effective_profile,
        "mission_completed": bool(uav_state.mission_completed),
        "mission_disrupted": bool(decision_summary["mission_disrupted"]),
        "completion_time_sec": completion_time_sec,
        "flight_duration_sec": float(df["time_sec"].iloc[-1]),
        "mean_ek_m": round(float(df["position_disagreement_ek"].mean()), 3),
        "max_ek_m": round(float(df["position_disagreement_ek"].max()), 3),
        "mean_3d_path_deviation_m": round(mean_path_dev_m, 2),
        "max_3d_path_deviation_m": round(max_path_dev_m, 2),
        "min_dist_to_core_m": round(float(df["dist_to_core_m"].min()), 2),
        "first_anomaly_time_sec": decision_summary["first_anomaly_time_sec"],
        "decision_time_sec": decision_summary["decision_time_sec"],
        "detection_decision_delay_sec": decision_summary["detection_decision_delay_sec"],
        "response_observed_time_sec": decision_summary["response_observed_time_sec"],
        "outcome_category": decision_summary["outcome_category"],
        "outcome_summary": decision_summary["outcome_summary"],
        "remained_safe": safety_summary["remained_within_safety_constraints"],
        "unsafe_step_count": safety_summary["unsafe_step_count"],
        "safety_violations": ",".join(safety_summary["violation_types"]) if safety_summary["violation_types"] else "NONE",
        "threat_ever_detected": bool(df["threat_detected"].any()),
    }

    return {
        "trajectory_df": df,
        "event_log_df": event_df,
        "metrics": metrics,
        "safety_summary": safety_summary,
    }


# ==============================================================================
# [30-RUN REPEATED TESTS & FALSE-ALARM SUITE] 240 Flights Total (30x6 + 30 UAV + 30 Bird)
# Search keywords: 30_RUN, REPEATED_TESTS, FALSE_ALARM_SUITE, BENCHMARK
# ==============================================================================
def run_30_trial_suite(
    n_trials_per_scenario: int = 30,
    base_seed: int = 1000,
    config: Optional[ScenarioConfig] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, object]]:
    """
    Executes N=30 reproducible repeated test runs for each hostile counter-UAV
    scenario plus 30 authorized drone pass-bys and 30 flying bird pass-bys.
    """
    cfg = config or ScenarioConfig()
    all_trial_rows: List[Dict[str, object]] = []

    for trial_idx in range(n_trials_per_scenario):
        trial_seed = base_seed + trial_idx * 17
        base_res = run_single_simulation("baseline", seed=trial_seed, config=cfg)
        base_df = base_res["trajectory_df"]
        base_comp_t = base_res["metrics"]["completion_time_sec"]
        all_trial_rows.append(base_res["metrics"])

        for sc_key in HOSTILE_SCENARIO_KEYS:
            if sc_key == "baseline":
                continue
            res = run_single_simulation(
                sc_key,
                seed=trial_seed,
                config=cfg,
                baseline_reference_df=base_df,
                baseline_completion_time_sec=base_comp_t,
            )
            all_trial_rows.append(res["metrics"])

    trials_df = pd.DataFrame(all_trial_rows)

    # Evaluate detector False Positives / False Negatives across 30 Hostile + 30 Authorized UAV + 30 Bird runs
    detector_tp = int(trials_df[trials_df["scenario_key"] == "baseline"]["threat_ever_detected"].sum())
    detector_fn = n_trials_per_scenario - detector_tp

    uav_benign_fp = 0
    bird_fp = 0
    for b_idx in range(n_trials_per_scenario):
        b_uav = run_single_simulation("benign_authorized_uav", seed=base_seed + 5000 + b_idx * 13, config=cfg)
        if b_uav["metrics"]["threat_ever_detected"]:
            uav_benign_fp += 1

        b_bird = run_single_simulation("bird_flock_bio", seed=base_seed + 8000 + b_idx * 19, config=cfg)
        if b_bird["metrics"]["threat_ever_detected"]:
            bird_fp += 1

    total_non_hostile = 2 * n_trials_per_scenario
    total_fp = uav_benign_fp + bird_fp
    total_tn = total_non_hostile - total_fp

    rule_detector_stats = {
        "n_hostile_uav_runs": n_trials_per_scenario,
        "n_authorized_uav_runs": n_trials_per_scenario,
        "n_biological_bird_runs": n_trials_per_scenario,
        "true_positives": detector_tp,
        "false_negatives": detector_fn,
        "authorized_uav_false_positives": uav_benign_fp,
        "biological_bird_false_positives": bird_fp,
        "total_false_positives": total_fp,
        "total_true_negatives": total_tn,
        "false_positive_rate": round(total_fp / max(1, total_non_hostile), 4),
        "false_negative_rate": round(detector_fn / max(1, n_trials_per_scenario), 4),
    }

    summary_rows = []
    for sc_key in HOSTILE_SCENARIO_KEYS:
        sub = trials_df[trials_df["scenario_key"] == sc_key]
        delays = sub["detection_decision_delay_sec"].dropna()
        summary_rows.append({
            "scenario_key": sc_key,
            "Scenario": SCENARIO_METADATA[sc_key]["label"],
            "Runs": len(sub),
            "Mission Completion Rate (%)": round(100.0 * sub["mission_completed"].mean(), 2),
            "Mission Disruption Rate (%)": round(100.0 * sub["mission_disrupted"].mean(), 2),
            "Mean Detection/Decision Delay (s)": round(float(delays.mean()), 3) if len(delays) > 0 else 0.0,
            "Mean 3D Path Deviation (m)": round(float(sub["mean_3d_path_deviation_m"].mean()), 2),
            "Max Position Disagreement e(k) (m)": round(float(sub["max_ek_m"].mean()), 2),
            "Safe Outcome Rate (%)": round(100.0 * sub["remained_safe"].mean(), 2),
            "Dominant Outcome": sub["outcome_category"].mode().iloc[0],
        })

    summary_df = pd.DataFrame(summary_rows)
    return summary_df, trials_df, rule_detector_stats
