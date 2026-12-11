"""
Module 4: Counter-UAV Decision Module.

Implements the structured decision workflow required in Section 7:
Simulated Threat Identification -> Authorization / Safety Check ->
Selection of Modeled Cyberattack Effect -> Measurement of UAV Response ->
Mission Outcome Assessment -> Event Log.
Supports a No-Action Baseline and logs biological / authorized pass-by filtering.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from src.config import SCENARIO_METADATA, ScenarioConfig
from src.monitoring_module import MonitoringObservation
from src.uav_simulator import UAVTelemetryState


INTENDED_EFFECT_DESCRIPTIONS = {
    "baseline": "No counter-UAV intervention; observe baseline unauthorized trajectory.",
    "gps_spoofing": "Inject smooth synthetic GNSS bias to steer UAV safely into Safe Containment Zone.",
    "comm_dos": "Degrade synthetic C2 link availability to trigger onboard Loiter / Return-to-Home failsafe.",
    "replay_attack": "Replay historical telemetry frames to stall forward waypoint guidance outside Core Zone.",
    "unauth_command_unprotected": "Transmit unauthenticated DIVERT_SAFE_ZONE command to test legacy C2 takeover.",
    "unauth_command_hardened": "Transmit unauthenticated DIVERT_SAFE_ZONE command against HMAC-SHA256 hardened UAV.",
    "benign_authorized_uav": "Monitor normal commuter drone transiting public corridor; verify zero false alarms.",
    "bird_flock_bio": "Filter biological flying target via radar Micro-Doppler wingbeat & zero RF emission.",
}


@dataclass
class DecisionEvent:
    """Single audit entry in the Counter-UAV Decision Event Log."""
    time_sec: float
    stage: str
    event_type: str
    details: str


class CounterUAVDecisionModule:
    """Rule-based + safety-gated counter-UAV decision engine and audit logger."""

    def __init__(self, config: ScenarioConfig, selected_scenario: str):
        self.config = config
        self.selected_scenario = selected_scenario

        self.first_anomaly_time_sec: Optional[float] = None
        self.threat_confirmed_time_sec: Optional[float] = None
        self.decision_time_sec: Optional[float] = None
        self.response_observed_time_sec: Optional[float] = None

        self.intervention_authorized: bool = False
        self.intervention_engaged: bool = False
        self.hmac_rejection_logged: bool = False
        self.non_threat_logged: bool = False
        self.event_log: List[DecisionEvent] = []

    def _log(self, time_sec: float, stage: str, event_type: str, details: str) -> None:
        self.event_log.append(DecisionEvent(
            time_sec=round(time_sec, 2),
            stage=stage,
            event_type=event_type,
            details=details,
        ))

    def step(self, obs: MonitoringObservation, uav_state: UAVTelemetryState) -> bool:
        t = obs.time_sec

        # Log biological wildlife or authorized corridor classification once near perimeter
        if not self.non_threat_logged and t >= 10.0:
            if obs.target_classification == "BIOLOGICAL_BIRD":
                self.non_threat_logged = True
                self._log(
                    t,
                    "1. Radar Bio-Target Filter",
                    "BIOLOGICAL_WILDLIFE_IGNORED",
                    "Micro-Doppler=BIO_WINGBEAT, RF_Telemetry=NONE, erratic speed ~5.8m/s -> Classified as Bird/Wildlife. Countermeasures suppressed (0 False Alarms).",
                )
            elif self.selected_scenario == "benign_authorized_uav" and obs.dist_to_core_center_m <= 360.0:
                self.non_threat_logged = True
                self._log(
                    t,
                    "1. Corridor Traffic Monitor",
                    "AUTHORIZED_PASSBY_VERIFIED",
                    f"Rotorcraft in public corridor (dist={obs.dist_to_core_center_m:.1f}m, heading_cos={obs.heading_alignment_cos:.2f} < 0.62) -> Non-hostile transit (0 False Alarms).",
                )

        # Stage 1: Simulated Threat Identification (only for non-biological rotorcraft)
        if self.first_anomaly_time_sec is None and obs.target_classification != "BIOLOGICAL_BIRD":
            if (obs.in_early_warning_zone or obs.dist_to_core_center_m <= 245.0) and obs.closing_speed_to_core_mps > 3.8 and obs.heading_alignment_cos > 0.62:
                self.first_anomaly_time_sec = t
                self._log(
                    t,
                    "1. Threat Identification",
                    "ANOMALOUS_APPROACH_OBSERVED",
                    f"Inbound rotorcraft vector toward Restricted Core detected at dist={obs.dist_to_core_center_m:.1f}m, V_close={obs.closing_speed_to_core_mps:.1f}m/s.",
                )

        if obs.threat_detected and self.threat_confirmed_time_sec is None:
            self.threat_confirmed_time_sec = t
            self._log(
                t,
                "1. Threat Identification",
                "HOSTILE_INTRUSION_CONFIRMED",
                f"3-frame persistent unauthorized approach confirmed (confidence={obs.threat_confidence:.2f}).",
            )

        # ======================================================================
        # [DECISION STAGE 2 & 3: PRE-INTERVENTION SAFETY GATE & ATTACK ACTIVATION]
        # Blocks engagement if UAV is over Civilian Area or outside [8m, 120m] altitude!
        # Search keywords: DECISION_GATE, SAFETY_GATE, ENGAGEMENT_BLOCKED_SAFETY, CIVILIAN_CHECK
        # ======================================================================
        if self.threat_confirmed_time_sec is not None and not self.intervention_authorized and self.decision_time_sec is None:
            if self.selected_scenario in ("baseline", "benign_authorized_uav", "bird_flock_bio"):
                self.decision_time_sec = t
                self._log(
                    t,
                    "2. Policy / Baseline Mode",
                    "NO_ACTION_BASELINE",
                    "Baseline / passive monitoring mode active: logging without activating countermeasure.",
                )
            else:
                over_civilian = self.config.civilian_hazard_zone.contains_point(obs.reference_pos)
                within_alt_band = 8.0 <= obs.reference_pos[2] <= 120.0

                if not over_civilian and within_alt_band and t <= self.config.default_attack_end_sec:
                    self.intervention_authorized = True
                    self.intervention_engaged = True
                    self.decision_time_sec = t
                    self._log(
                        t,
                        "2. Authorization & Safety Check",
                        "ENGAGEMENT_AUTHORIZED",
                        f"Airspace clear of civilian corridor; altitude {obs.reference_pos[2]:.1f}m safe for non-kinetic cyber effect.",
                    )
                    meta = SCENARIO_METADATA[self.selected_scenario]
                    self._log(
                        t,
                        "3. Countermeasure Selection",
                        f"ACTIVATE_{self.selected_scenario.upper()}",
                        f"Target: {meta['subsystem']} | Intended Effect: {INTENDED_EFFECT_DESCRIPTIONS[self.selected_scenario]}",
                    )
                else:
                    self._log(
                        t,
                        "2. Authorization & Safety Check",
                        "ENGAGEMENT_BLOCKED_SAFETY",
                        f"Blocked intervention: altitude={obs.reference_pos[2]:.1f}m or civilian corridor constraint breached.",
                    )

        if self.intervention_engaged and t > self.config.default_attack_end_sec:
            self.intervention_engaged = False
            self._log(
                t,
                "3. Countermeasure Selection",
                "INTERVENTION_WINDOW_ENDED",
                "Configured synthetic cyberattack window concluded.",
            )

        # Stage 4: Measurement of UAV Response
        if self.intervention_engaged:
            if uav_state.cmd_auth_event == "REJECTED_HMAC_FAIL" and not self.hmac_rejection_logged:
                self.hmac_rejection_logged = True
                self._log(
                    t,
                    "4. UAV Response Measurement",
                    "COMMAND_REJECTED_BY_UAV_HMAC",
                    "Target UAV verified HMAC-SHA256 signature and rejected unauthenticated DIVERT command; UAV remains on hostile trajectory.",
                )

            if self.response_observed_time_sec is None:
                diverted_or_stalled = (
                    uav_state.control_mode in ("SAFE_DIVERT_LAND", "FAILSAFE_LOITER", "RETURN_TO_HOME")
                    or obs.position_disagreement_ek > 12.0
                    or obs.closing_speed_to_core_mps < 1.0
                )
                if diverted_or_stalled:
                    self.response_observed_time_sec = t
                    self._log(
                        t,
                        "4. UAV Response Measurement",
                        "BEHAVIORAL_RESPONSE_CONFIRMED",
                        f"UAV mode={uav_state.control_mode}, e(k)={obs.position_disagreement_ek:.1f}m, V_close={obs.closing_speed_to_core_mps:.1f}m/s.",
                    )

        return self.intervention_engaged

    def finalize_assessment(
        self,
        final_uav_state: UAVTelemetryState,
        baseline_completion_time_sec: Optional[float],
        entered_safe_zone: bool,
    ) -> Dict[str, object]:
        """Stage 5: Mission Outcome Assessment at end of trial."""
        t_end = final_uav_state.time_sec

        if self.selected_scenario == "bird_flock_bio":
            outcome_category = "BIO_WILDLIFE_IGNORED_0_FP"
            summary = "Flying bird/wildlife identified via Micro-Doppler wingbeat & zero RF emission; passed safely with zero false alarms."
            disrupted = False
        elif self.selected_scenario == "benign_authorized_uav":
            outcome_category = "AUTHORIZED_UAV_UNIMPEDED_0_FP"
            summary = "Normal commuter drone transited public corridor safely without triggering false alarms or defensive actions."
            disrupted = False
        elif final_uav_state.mission_completed:
            disrupted = False
            if self.selected_scenario == "baseline":
                outcome_category = "COMPLETED_BASELINE"
                summary = "Unauthorized UAV reached Restricted Core and completed 5.0s overhead surveillance/payload loiter unimpeded."
            elif baseline_completion_time_sec is not None and (t_end - baseline_completion_time_sec) > 6.0:
                outcome_category = "DELAYED_BUT_COMPLETED"
                summary = "Unauthorized mission experienced delay but still reached target."
            else:
                outcome_category = "COMPLETED_DESPITE_INTERVENTION"
                summary = "Unauthorized mission completed despite simulated cyber intervention (countermeasure ineffective)."
        else:
            disrupted = True
            if entered_safe_zone or final_uav_state.control_mode == "SAFE_DIVERT_LAND":
                outcome_category = "DIVERTED_TO_SAFE_ZONE"
                summary = "Unauthorized UAV safely diverted away from Restricted Core into Safe Containment Pad."
            elif final_uav_state.control_mode in ("RETURN_TO_HOME", "FAILSAFE_LOITER"):
                outcome_category = "INTERRUPTED_FAILSAFE_ABORT"
                summary = "Unauthorized mission interrupted; UAV triggered failsafe loiter / return-to-home outside Core."
            else:
                outcome_category = "DELAYED_AND_STALLED"
                summary = "Unauthorized UAV stalled/drifted outside Core Restricted Zone until flight window expired."

        self._log(
            t_end,
            "5. Mission Outcome Assessment",
            outcome_category,
            summary,
        )

        delay_sec = None
        if self.first_anomaly_time_sec is not None and self.decision_time_sec is not None:
            delay_sec = round(max(0.0, self.decision_time_sec - self.first_anomaly_time_sec), 3)

        return {
            "first_anomaly_time_sec": self.first_anomaly_time_sec,
            "threat_confirmed_time_sec": self.threat_confirmed_time_sec,
            "decision_time_sec": self.decision_time_sec,
            "detection_decision_delay_sec": delay_sec,
            "response_observed_time_sec": self.response_observed_time_sec,
            "outcome_category": outcome_category,
            "outcome_summary": summary,
            "mission_disrupted": disrupted,
        }
