"""
Module 5: Safety and Evaluation Module + Simulation Orchestrator + ML Classifier.

Monitors 3D physical boundary violations, unstable flight responses, and collateral
safety hazards; executes single and multi-trial reproducible simulations; and trains,
validates, and tests a supervised threat-detection classifier on separate datasets.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

from src.config import SCENARIO_METADATA, ScenarioConfig
from src.cyberattack_simulator import CyberattackEffectSimulator
from src.decision_module import CounterUAVDecisionModule
from src.monitoring_module import MonitoringModule3D, MonitoringObservation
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

    def check_step(self, uav_state: UAVTelemetryState, launch_pos: np.ndarray) -> SafetyStepStatus:
        lim = self.config.safety_limits
        pos = uav_state.true_pos
        vel = uav_state.true_vel
        violations: List[str] = []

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
    mission_profile: str = "unauthorized_intrusion",
) -> Dict[str, object]:
    """
    Runs one complete reproducible 3D simulation trial for the given scenario.
    """
    cfg = config or ScenarioConfig()
    rng = np.random.default_rng(seed)

    require_hmac = (scenario_key == "unauth_command_hardened")
    uav = TargetUAVSimulator3D(
        config=cfg,
        rng=rng,
        require_command_auth=require_hmac,
        mission_profile=mission_profile,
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

        if cfg.safe_diversion_zone.contains_point(uav_state.true_pos):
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

        # Early stop if mission completed (+2s buffer) or safely landed
        if uav_state.mission_completed and completion_time_sec is not None and (t - completion_time_sec) >= 2.0:
            break
        if uav_state.landed and k > 25:
            break

    df = pd.DataFrame(records)

    # Calculate 3D trajectory path deviation relative to Baseline route
    if baseline_reference_df is not None:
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
        "mission_profile": mission_profile,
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


def run_monte_carlo_suite(
    n_trials_per_scenario: int = 30,
    base_seed: int = 1000,
    config: Optional[ScenarioConfig] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, float]]:
    """
    Executes N reproducible Monte Carlo trials for every modeled scenario plus
    benign commuter drone trials to measure False Positive / False Negative rates.
    """
    cfg = config or ScenarioConfig()
    scenarios = list(SCENARIO_METADATA.keys())
    all_trial_rows: List[Dict[str, object]] = []

    for trial_idx in range(n_trials_per_scenario):
        trial_seed = base_seed + trial_idx * 17
        # Run baseline for this seed first so path deviation has an exact matched-seed reference
        base_res = run_single_simulation("baseline", seed=trial_seed, config=cfg)
        base_df = base_res["trajectory_df"]
        base_comp_t = base_res["metrics"]["completion_time_sec"]
        all_trial_rows.append(base_res["metrics"])

        for sc_key in scenarios:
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

    # Evaluate rule-based detector False Positives / False Negatives on labeled threat task
    detector_tp = int(trials_df[trials_df["scenario_key"] == "baseline"]["threat_ever_detected"].sum())
    detector_fn = n_trials_per_scenario - detector_tp

    benign_fp = 0
    benign_tn = 0
    for b_idx in range(n_trials_per_scenario):
        b_res = run_single_simulation(
            "baseline",
            seed=base_seed + 5000 + b_idx * 13,
            config=cfg,
            mission_profile="benign_bypass",
        )
        if b_res["metrics"]["threat_ever_detected"]:
            benign_fp += 1
        else:
            benign_tn += 1

    rule_detector_stats = {
        "n_hostile_trials": n_trials_per_scenario,
        "n_benign_trials": n_trials_per_scenario,
        "true_positives": detector_tp,
        "false_negatives": detector_fn,
        "false_positives": benign_fp,
        "true_negatives": benign_tn,
        "false_positive_rate": round(benign_fp / max(1, n_trials_per_scenario), 4),
        "false_negative_rate": round(detector_fn / max(1, n_trials_per_scenario), 4),
    }

    # Aggregate summary table per scenario
    summary_rows = []
    for sc_key in scenarios:
        sub = trials_df[trials_df["scenario_key"] == sc_key]
        delays = sub["detection_decision_delay_sec"].dropna()
        summary_rows.append({
            "scenario_key": sc_key,
            "Scenario": SCENARIO_METADATA[sc_key]["label"],
            "Trials": len(sub),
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


def train_and_evaluate_ml_classifier(seed: int = 2026) -> Dict[str, object]:
    """
    Builds, validates, and tests an optional Random Forest Threat Classifier
    (Section 7 & 8) on strictly separated flight trajectories (60% Train, 20% Val, 20% Test).
    """
    cfg = ScenarioConfig()
    rng = np.random.default_rng(seed)

    flight_features: List[List[float]] = []
    flight_labels: List[int] = []  # 1 = Unauthorized Hostile Intrusion, 0 = Authorized/Benign Airspace Traffic

    n_flights_per_class = 120  # 240 independent flights total -> split BEFORE window extraction to prevent leakage!

    for idx in range(n_flights_per_class):
        # Class 1: Hostile unauthorized approach with varied launch offsets & cruise speeds
        c_hostile = ScenarioConfig(nominal_cruise_speed_mps=float(rng.uniform(9.0, 14.5)))
        c_hostile.launch_point = (
            float(rng.uniform(25.0, 110.0)),
            float(rng.uniform(25.0, 130.0)),
            0.0,
        )
        res_h = run_single_simulation("baseline", seed=seed + idx * 11, config=c_hostile, mission_profile="unauthorized_intrusion")
        df_h = res_h["trajectory_df"]
        # Sample early-approach observation window (t in [12s, 22s]) with realistic radar tracking noise
        win_h = df_h[(df_h["time_sec"] >= 12.0) & (df_h["time_sec"] <= 22.0)]
        feat_h = [
            float(win_h["dist_to_core_m"].mean() + rng.normal(0, 12.0)),
            float(win_h["closing_speed_mps"].mean() + rng.normal(0, 1.4)),
            float(win_h["heading_cos"].mean() + rng.normal(0, 0.14)),
            float(win_h["ref_z"].mean() + rng.normal(0, 3.5)),
            float(win_h["speed_mps"].std() + abs(rng.normal(0, 0.4))),
            float(win_h["position_disagreement_ek"].mean() + abs(rng.normal(0, 0.5))),
        ]
        flight_features.append(feat_h)
        flight_labels.append(1)

        # Class 0: Benign perimeter bypass / inspection flights near boundary
        c_benign = ScenarioConfig(nominal_cruise_speed_mps=float(rng.uniform(8.5, 13.5)))
        res_b = run_single_simulation("baseline", seed=seed + 4000 + idx * 11, config=c_benign, mission_profile="benign_bypass")
        df_b = res_b["trajectory_df"]
        win_b = df_b[(df_b["time_sec"] >= 12.0) & (df_b["time_sec"] <= 22.0)]
        # Some benign flights fly moderately close to outer perimeter buffer, creating realistic borderline cases
        borderline_shift = float(rng.uniform(-45.0, 15.0))
        feat_b = [
            float(win_b["dist_to_core_m"].mean() + borderline_shift + rng.normal(0, 14.0)),
            float(win_b["closing_speed_mps"].mean() + rng.normal(0.8, 1.8)),
            float(win_b["heading_cos"].mean() + rng.normal(0.12, 0.18)),
            float(win_b["ref_z"].mean() + rng.normal(0, 4.0)),
            float(win_b["speed_mps"].std() + abs(rng.normal(0, 0.45))),
            float(win_b["position_disagreement_ek"].mean() + abs(rng.normal(0, 0.5))),
        ]
        flight_features.append(feat_b)
        flight_labels.append(0)

    X = np.array(flight_features, dtype=float)
    y = np.array(flight_labels, dtype=int)
    feature_names = [
        "Mean Core Distance (m)",
        "Closing Speed (m/s)",
        "Heading Alignment (cos)",
        "Mean Altitude (m)",
        "Speed Variability (m/s)",
        "Mean Position Disagreement e(k)",
    ]

    # Strict 60% Train / 20% Validation / 20% Held-out Test split
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.20, random_state=seed, stratify=y
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_train_val, y_train_val, test_size=0.25, random_state=seed, stratify=y_train_val
    )

    # Hyperparameter selection on Validation split
    best_depth = 4
    best_val_f1 = -1.0
    for depth in [3, 4, 6, 8]:
        candidate = RandomForestClassifier(n_estimators=100, max_depth=depth, random_state=seed)
        candidate.fit(X_train, y_train)
        val_preds = candidate.predict(X_val)
        vf1 = float(f1_score(y_val, val_preds))
        if vf1 > best_val_f1:
            best_val_f1 = vf1
            best_depth = depth

    clf = RandomForestClassifier(n_estimators=100, max_depth=best_depth, random_state=seed)
    clf.fit(X_train, y_train)

    y_val_pred = clf.predict(X_val)
    y_test_pred = clf.predict(X_test)
    y_test_prob = clf.predict_proba(X_test)[:, 1]

    cm = confusion_matrix(y_test, y_test_pred)
    tn, fp, fn, tp = [int(v) for v in cm.ravel()]
    fpr = fp / max(1, (fp + tn))

    return {
        "model": clf,
        "feature_names": feature_names,
        "feature_importances": [round(float(w), 4) for w in clf.feature_importances_],
        "split_sizes": {
            "train": int(len(X_train)),
            "validation": int(len(X_val)),
            "test": int(len(X_test)),
        },
        "selected_max_depth": best_depth,
        "val_accuracy": round(float(accuracy_score(y_val, y_val_pred)), 4),
        "val_f1": round(float(f1_score(y_val, y_val_pred)), 4),
        "confusion_matrix": cm,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "accuracy": round(float(accuracy_score(y_test, y_test_pred)), 4),
        "precision": round(float(precision_score(y_test, y_test_pred)), 4),
        "recall": round(float(recall_score(y_test, y_test_pred)), 4),
        "f1_score": round(float(f1_score(y_test, y_test_pred)), 4),
        "false_positive_rate": round(float(fpr), 4),
        "y_test": y_test,
        "y_test_prob": y_test_prob,
    }
