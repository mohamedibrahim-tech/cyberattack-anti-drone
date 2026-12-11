"""
Module 2: Anti-Drone 3D Monitoring & Bio/RF Discrimination Module.

Observes simulated 3D radar tracks alongside RF/C2 telemetry presence and
Micro-Doppler rotor signatures to:
1. Distinguish rotorcraft UAVs (ROTOR_BLADE_FLASH + RF emission) from biological
   flying wildlife such as birds (BIO_WINGBEAT + zero RF telemetry).
2. Distinguish authorized corridor drones from inbound hostile intruders.
3. Evaluate navigation consistency via e(k) = || p_reported(k) - p_reference(k) ||.
"""

from dataclasses import dataclass
from typing import List
import numpy as np

from src.config import ScenarioConfig
from src.uav_simulator import UAVTelemetryState


@dataclass
class MonitoringObservation:
    """Step-level monitoring telemetry, radar classification, and anomaly indicators."""
    step: int
    time_sec: float
    reference_pos: np.ndarray
    reported_pos: np.ndarray
    position_disagreement_ek: float
    dist_to_core_center_m: float
    closing_speed_to_core_mps: float
    heading_alignment_cos: float
    in_early_warning_zone: bool
    in_core_restricted_zone: bool
    in_safe_diversion_zone: bool
    nav_inconsistency_flag: bool
    comm_degraded_flag: bool
    threat_detected: bool
    threat_confidence: float
    target_classification: str  # "HOSTILE_UAV", "AUTHORIZED_CORRIDOR_UAV", "BIOLOGICAL_BIRD"


class MonitoringModule3D:
    """Observes 3D trajectory, filters biological targets, computes e(k), and detects intruders."""

    def __init__(self, config: ScenarioConfig, rng: np.random.Generator):
        self.config = config
        self.rng = rng
        self.consecutive_threat_frames = 0
        self.history: List[MonitoringObservation] = []

    def observe(self, uav_state: UAVTelemetryState) -> MonitoringObservation:
        """Processes current 3D radar track, Micro-Doppler signature, and RF telemetry."""
        radar_noise = self.rng.normal(0.0, 0.55, size=3)
        radar_noise[2] *= 0.7
        p_ref = uav_state.true_pos + radar_noise
        p_rep = uav_state.reported_pos

        core_xy = np.array([
            self.config.core_restricted_zone.center_x,
            self.config.core_restricted_zone.center_y,
        ])
        vec_to_core_xy = core_xy - p_ref[:2]
        dist_to_core = float(np.linalg.norm(vec_to_core_xy))
        unit_to_core = vec_to_core_xy / max(dist_to_core, 1e-6)

        horiz_vel = uav_state.true_vel[:2] + self.rng.normal(0.0, 0.25, size=2)
        horiz_speed = float(np.linalg.norm(horiz_vel))
        closing_speed = float(np.dot(horiz_vel, unit_to_core))
        heading_cos = float(closing_speed / max(horiz_speed, 0.5))

        in_warn = self.config.early_warning_zone.horizontal_distance_to_center(p_ref) <= self.config.early_warning_zone.radius
        in_core = self.config.core_restricted_zone.horizontal_distance_to_center(p_ref) <= self.config.core_restricted_zone.radius
        in_safe = self.config.safe_diversion_zone.horizontal_distance_to_center(p_ref) <= self.config.safe_diversion_zone.radius

        # ======================================================================
        # [BIO-RADAR FILTER] Distinguishes Flying Birds from Rotorcraft UAVs
        # Search keywords: BIRD_FILTER, MICRO_DOPPLER, BIO_WINGBEAT, FALSE_ALARM
        # ======================================================================
        is_biological = (uav_state.micro_doppler_sig == "BIO_WINGBEAT" and not uav_state.has_rf_telemetry)

        if is_biological:
            ek = 0.0  # Biological targets emit no RF telemetry position report
            nav_inconsistent = False
            comm_degraded = False
            self.consecutive_threat_frames = 0
            threat_detected = False
            threat_conf = 0.05
            target_class = "BIOLOGICAL_BIRD"
        else:
            # ==================================================================
            # [E(K) POSITION DISAGREEMENT FORMULA] e(k) = || p_reported - p_reference ||
            # Search keywords: E(K), DISAGREEMENT, RADAR_TRACK, INCONSISTENCY
            # ==================================================================
            ek = float(np.linalg.norm(p_rep - p_ref))
            nav_inconsistent = ek > 8.0   # Alarm threshold: 8.0 meters
            comm_degraded = uav_state.comm_status != "CONNECTED"

            # ==================================================================
            # [INTRUDER DETECTION RULE] 4 kinematic conditions x 3 consecutive frames (0.40s delay)
            # Search keywords: INTRUDER_RULE, DETECTION, THREE_FRAMES, CLOSING_SPEED
            # ==================================================================
            approaching_restricted = (
                (in_warn or dist_to_core <= 245.0)
                and closing_speed > 3.8
                and heading_cos > 0.62
                and p_ref[2] > 4.0
            )

            if approaching_restricted or in_core:
                self.consecutive_threat_frames += 1
            else:
                self.consecutive_threat_frames = max(0, self.consecutive_threat_frames - 1)

            threat_detected = self.consecutive_threat_frames >= 3
            prox_score = np.clip((320.0 - dist_to_core) / 240.0, 0.0, 1.0)
            align_score = np.clip(heading_cos, 0.0, 1.0)
            speed_score = np.clip(closing_speed / 12.0, 0.0, 1.0)
            threat_conf = float(np.clip(0.45 * prox_score + 0.35 * align_score + 0.20 * speed_score, 0.0, 1.0))
            target_class = "HOSTILE_UAV" if threat_detected else "AUTHORIZED_CORRIDOR_UAV"

        obs = MonitoringObservation(
            step=uav_state.step,
            time_sec=uav_state.time_sec,
            reference_pos=p_ref,
            reported_pos=p_rep,
            position_disagreement_ek=round(ek, 3),
            dist_to_core_center_m=round(dist_to_core, 2),
            closing_speed_to_core_mps=round(closing_speed, 3),
            heading_alignment_cos=round(heading_cos, 3),
            in_early_warning_zone=in_warn,
            in_core_restricted_zone=in_core,
            in_safe_diversion_zone=in_safe,
            nav_inconsistency_flag=nav_inconsistent,
            comm_degraded_flag=comm_degraded,
            threat_detected=threat_detected,
            threat_confidence=round(threat_conf, 3),
            target_classification=target_class,
        )
        self.history.append(obs)
        return obs
