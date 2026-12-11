"""
Module 3: Cyberattack-Effect Simulator.

Models abstract, offline synthetic cyber effects on UAV data availability,
integrity, freshness, and command authentication:
1. GNSS/GPS Spoofing (Integrity)
2. Communication DoS / Jamming Effect (Availability)
3. Telemetry / Navigation Replay Attack (Freshness)
4. Unauthorized-Command Scenario (Command Authentication Acceptance/Rejection)

No real RF signal, GNSS spoofing hardware, or live network exploitation is used.
"""

from collections import deque
from typing import Deque, Dict, Optional
import numpy as np

from src.config import ScenarioConfig
from src.uav_simulator import CommandFrame


class CyberattackEffectSimulator:
    """Generates synthetic cyber perturbations when triggered by the Counter-UAV Decision Module."""

    def __init__(self, config: ScenarioConfig, scenario_key: str, rng: np.random.Generator):
        self.config = config
        self.scenario_key = scenario_key
        self.rng = rng

        self.active_since_sec: Optional[float] = None
        self.telemetry_history: Deque[np.ndarray] = deque(maxlen=150)
        self.replay_snapshot_buffer: list[np.ndarray] = []
        self.replay_cursor: int = 0
        self.cmd_seq_counter: int = 100
        self.last_cmd_sent_sec: float = -999.0

        # Calibrated safe spoofing bias: shifts perceived position toward (420, 420)
        # so the UAV's closed-loop guidance steers physically toward Safe Containment Zone (155, 445)
        target_core = np.array([
            config.core_restricted_zone.center_x,
            config.core_restricted_zone.center_y,
            48.0,
        ])
        safe_pad = np.array([
            config.safe_diversion_zone.center_x,
            config.safe_diversion_zone.center_y,
            48.0,
        ])
        self.calibrated_spoof_vector = target_core - safe_pad  # [+265.0, -25.0, 0.0]

    def record_clean_telemetry(self, true_pos: np.ndarray) -> None:
        """Stores recent trajectory samples so Replay Attack can replay historical data."""
        if self.active_since_sec is None:
            self.telemetry_history.append(true_pos.copy())

    def step(
        self,
        time_sec: float,
        intervention_engaged: bool,
        current_true_pos: np.ndarray,
    ) -> Dict:
        """
        Produces synthetic cyberattack effect dictionary for the current simulation step.
        """
        self.record_clean_telemetry(current_true_pos)

        effect = {
            "attack_active": False,
            "scenario_key": self.scenario_key,
            "gps_offset": np.zeros(3, dtype=float),
            "comm_available": True,
            "comm_delay_sec": 0.02,
            "replay_pos_override": None,
            "injected_command": None,
        }

        if not intervention_engaged or self.scenario_key == "baseline":
            return effect

        if self.active_since_sec is None:
            self.active_since_sec = time_sec
            if len(self.telemetry_history) > 10:
                # Freeze the last 25 historical frames for cyclical replay
                hist_list = list(self.telemetry_history)
                self.replay_snapshot_buffer = hist_list[-min(25, len(hist_list)):]

        elapsed = max(0.0, time_sec - self.active_since_sec)
        effect["attack_active"] = True

        # ======================================================================
        # [ATTACK 1: GPS SPOOFING] Deception / Integrity — 14s smooth ramp [+265, -25, 0]m
        # Search keywords: ATTACK_1, SPOOFING, GPS_OFFSET, RAMP
        # ======================================================================
        if self.scenario_key == "gps_spoofing":
            ramp = min(1.0, elapsed / 14.0)
            jitter = self.rng.normal(0.0, 0.35, size=3)
            effect["gps_offset"] = ramp * self.calibrated_spoof_vector + jitter

        # ======================================================================
        # [ATTACK 2: COMMUNICATION DoS] Disruption / Availability — 94% packet drop
        # Search keywords: ATTACK_2, DOS, JAMMING, PACKET_LOSS
        # ======================================================================
        elif self.scenario_key == "comm_dos":
            packet_survives = bool(self.rng.random() > 0.94)
            effect["comm_available"] = packet_survives
            effect["comm_delay_sec"] = 1.85 + float(self.rng.uniform(0.0, 0.6))

        # ======================================================================
        # [ATTACK 3: REPLAY ATTACK] Disclosure + Deception / Freshness — 25-frame loop
        # Search keywords: ATTACK_3, REPLAY, STALE_DATA, BUFFER
        # ======================================================================
        elif self.scenario_key == "replay_attack":
            if self.replay_snapshot_buffer:
                idx = self.replay_cursor % len(self.replay_snapshot_buffer)
                effect["replay_pos_override"] = self.replay_snapshot_buffer[idx].copy()
                self.replay_cursor += 1

        # ======================================================================
        # [ATTACK 4: UNAUTHORIZED COMMAND] Authenticity — Unsigned DIVERT every 2.0s
        # Search keywords: ATTACK_4, FAKE_COMMAND, UNAUTH_COMMAND, DIVERT_SAFE_ZONE
        # ======================================================================
        elif self.scenario_key in ("unauth_command_unprotected", "unauth_command_hardened"):
            # Transmit synthetic unauthenticated command every 2.0 seconds
            if (time_sec - self.last_cmd_sent_sec) >= 2.0:
                self.cmd_seq_counter += 1
                self.last_cmd_sent_sec = time_sec
                effect["injected_command"] = CommandFrame(
                    timestamp=time_sec,
                    seq_id=self.cmd_seq_counter,
                    command_name="DIVERT_SAFE_ZONE",
                    target_xyz=(
                        self.config.safe_diversion_zone.center_x,
                        self.config.safe_diversion_zone.center_y,
                        0.0,
                    ),
                    auth_token=None,  # Unauthenticated counter-command (no operator HMAC key)
                    source_tag="ANTI_DRONE_CMD_INJECTOR_SIM",
                )

        return effect
