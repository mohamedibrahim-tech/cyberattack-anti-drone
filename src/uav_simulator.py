"""
Module 1: Target UAV 3D Cyber-Physical System (CPS) Simulator.

Models all five CPS functional layers of a quadrotor UAV in 3D ENU coordinates:
1. Sensing (GNSS 3D position, Barometer altitude, IMU velocity)
2. Navigation / State Estimation (blended 3D position & velocity filter)
3. Communication & Command Authentication (C2 link availability, freshness, HMAC-SHA256)
4. Control (3D waypoint guidance, velocity saturation, failsafe state machine)
5. Actuation & 3D Physical Kinematics/Dynamics (position, velocity, roll/pitch/yaw, mission progress)
"""

from dataclasses import dataclass
import hashlib
import hmac
from typing import Dict, List, Optional, Tuple
import numpy as np

from src.config import ScenarioConfig


SHARED_HMAC_SECRET = b"UAV_AUTHORIZED_C2_KEY_2026_SIM_ONLY"


def compute_command_hmac(command_name: str, target_xyz: Tuple[float, float, float], seq_id: int) -> str:
    """Computes synthetic HMAC-SHA256 token for authenticated command verification."""
    payload = f"{command_name}:{target_xyz[0]:.2f},{target_xyz[1]:.2f},{target_xyz[2]:.2f}:{seq_id}".encode("utf-8")
    return hmac.new(SHARED_HMAC_SECRET, payload, hashlib.sha256).hexdigest()


@dataclass
class CommandFrame:
    """Synthetic command message delivered over the modeled C2 channel."""
    timestamp: float
    seq_id: int
    command_name: str  # e.g., "DIVERT_SAFE_ZONE", "LAND_IMMEDIATELY"
    target_xyz: Tuple[float, float, float]
    auth_token: Optional[str] = None
    source_tag: str = "COUNTER_UAV_SIM"


@dataclass
class UAVTelemetryState:
    """Snapshot of true physical vs. perceived/reported 3D UAV state at step k."""
    step: int
    time_sec: float
    true_pos: np.ndarray            # [x, y, z] physical ground-truth position (m)
    true_vel: np.ndarray            # [vx, vy, vz] physical velocity (m/s)
    estimated_pos: np.ndarray       # [x_hat, y_hat, z_hat] onboard navigation estimate (m)
    reported_pos: np.ndarray        # [x_rep, y_rep, z_rep] telemetry reported on link (m)
    attitude_deg: np.ndarray        # [roll, pitch, yaw] in degrees
    speed_mps: float
    nav_status: str                 # "NOMINAL", "DEGRADED_DRIFT", "STALE_DATA"
    comm_status: str                # "CONNECTED", "PACKET_LOSS", "LINK_LOST"
    control_mode: str               # "MISSION_TRACK", "FAILSAFE_LOITER", "RETURN_TO_HOME", "SAFE_DIVERT_LAND", "TARGET_LOITER"
    active_waypoint_idx: int
    mission_progress_pct: float
    loiter_time_in_core_sec: float
    mission_completed: bool
    landed: bool
    cmd_auth_event: str             # "NONE", "ACCEPTED_UNAUTH", "REJECTED_HMAC_FAIL", "ACCEPTED_VALID_HMAC"


class TargetUAVSimulator3D:
    """3D Cyber-Physical UAV model supporting nominal, hostile, and benign flight profiles."""

    def __init__(
        self,
        config: ScenarioConfig,
        rng: np.random.Generator,
        require_command_auth: bool = False,
        mission_profile: str = "unauthorized_intrusion",
    ):
        self.config = config
        self.rng = rng
        self.require_command_auth = require_command_auth
        self.mission_profile = mission_profile

        # Configure waypoints according to flight profile
        if mission_profile == "benign_bypass":
            # Authorized/benign commuter drone transiting public corridor outside restricted core
            corridor_offset = float(self.rng.uniform(-15.0, 48.0))
            self.launch_pos = np.array([35.0 + corridor_offset, 120.0, 0.0], dtype=float)
            self.waypoints = [
                np.array([35.0 + corridor_offset, 120.0, 45.0]),
                np.array([95.0 + corridor_offset * 1.3, 320.0, 50.0]),
                np.array([135.0 + corridor_offset * 1.1, 510.0, 48.0]),
                np.array([185.0 + corridor_offset, 575.0, 45.0]),
            ]
        else:
            pos_jitter = self.rng.normal(0.0, 2.0, size=2)
            self.launch_pos = np.array([
                config.launch_point[0] + pos_jitter[0],
                config.launch_point[1] + pos_jitter[1],
                config.launch_point[2],
            ], dtype=float)
            self.waypoints = [np.array(wp, dtype=float) for wp in config.mission_waypoints]

        self.true_pos = self.launch_pos.copy()
        self.true_vel = np.zeros(3, dtype=float)
        self.estimated_pos = self.launch_pos.copy()
        self.reported_pos = self.launch_pos.copy()
        self.attitude_deg = np.zeros(3, dtype=float)

        self.active_wp_idx = 0
        self.control_mode = "MISSION_TRACK"
        self.nav_status = "NOMINAL"
        self.comm_status = "CONNECTED"
        self.cmd_auth_event = "NONE"

        self.consecutive_comm_loss_sec = 0.0
        self.loiter_time_in_core_sec = 0.0
        self.mission_completed = False
        self.landed = False
        self.override_target_xyz: Optional[np.ndarray] = None
        self.last_valid_seq_id = 0

        # Reference total path distance for mission progress computation
        pts = [self.launch_pos] + self.waypoints
        self.total_route_length = sum(
            float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(len(pts) - 1)
        )

    def _compute_mission_progress(self) -> float:
        """Calculates mission progress (0-100%) toward the final target objective."""
        if self.mission_completed:
            return 100.0
        final_wp = self.waypoints[-1]
        initial_dist = float(np.linalg.norm(final_wp - self.launch_pos))
        remaining_dist = float(np.linalg.norm(final_wp - self.true_pos))
        spatial_pct = max(0.0, min(90.0, 90.0 * (1.0 - remaining_dist / max(initial_dist, 1.0))))
        loiter_pct = 10.0 * min(1.0, self.loiter_time_in_core_sec / self.config.target_loiter_required_sec)
        return round(spatial_pct + loiter_pct, 2)

    def process_command(self, cmd: Optional[CommandFrame]) -> str:
        """Evaluates incoming C2 command frame against authentication policy."""
        if cmd is None:
            return "NONE"

        if self.require_command_auth:
            expected_hmac = compute_command_hmac(cmd.command_name, cmd.target_xyz, cmd.seq_id)
            if cmd.auth_token is None or not hmac.compare_digest(cmd.auth_token, expected_hmac):
                # Hardened UAV rejects unauthenticated / forged counter-command
                return "REJECTED_HMAC_FAIL"
            if cmd.seq_id <= self.last_valid_seq_id:
                return "REJECTED_REPLAY_SEQ"
            self.last_valid_seq_id = cmd.seq_id
            event = "ACCEPTED_VALID_HMAC"
        else:
            # Unauthenticated UAV blindly accepts well-formed command frames
            event = "ACCEPTED_UNAUTH"

        if cmd.command_name in ("DIVERT_SAFE_ZONE", "LAND_SAFE_ZONE"):
            self.control_mode = "SAFE_DIVERT_LAND"
            self.override_target_xyz = np.array(cmd.target_xyz, dtype=float)
        return event

    def step(
        self,
        step_idx: int,
        time_sec: float,
        synthetic_effect: Dict,
    ) -> UAVTelemetryState:
        """
        Advances the 3D UAV cyber-physical state by one timestep dt.

        Parameters
        ----------
        synthetic_effect : dict
            Output from CyberattackEffectSimulator containing synthetic sensor/link perturbations:
            - gps_offset: np.ndarray(3) synthetic GNSS position bias
            - comm_available: bool whether C2 link packet arrived
            - comm_delay_sec: float synthetic packet latency
            - replay_pos_override: Optional[np.ndarray(3)] replayed stale state measurement
            - injected_command: Optional[CommandFrame] synthetic command frame
            - imu_alt_noise_bias: np.ndarray(3) optional sensor manipulation term
        """
        dt = self.config.dt
        self.cmd_auth_event = "NONE"

        # 1. Communication Layer Update
        comm_available = synthetic_effect.get("comm_available", True)
        comm_delay = synthetic_effect.get("comm_delay_sec", 0.02)

        if not comm_available or comm_delay > 1.2:
            self.consecutive_comm_loss_sec += dt
            self.comm_status = "LINK_LOST" if self.consecutive_comm_loss_sec >= 2.0 else "PACKET_LOSS"
        else:
            self.consecutive_comm_loss_sec = max(0.0, self.consecutive_comm_loss_sec - 2.0 * dt)
            self.comm_status = "CONNECTED"

        # Process any injected command if link is reachable
        injected_cmd = synthetic_effect.get("injected_command", None)
        if injected_cmd is not None and comm_available:
            self.cmd_auth_event = self.process_command(injected_cmd)

        # Contingency failsafe transition under sustained communication loss
        if self.control_mode not in ("SAFE_DIVERT_LAND",):
            if self.consecutive_comm_loss_sec >= 5.0:
                self.control_mode = "RETURN_TO_HOME"
            elif self.consecutive_comm_loss_sec >= 2.2:
                self.control_mode = "FAILSAFE_LOITER"
            elif self.comm_status == "CONNECTED" and self.control_mode in ("FAILSAFE_LOITER",):
                self.control_mode = "MISSION_TRACK"

        # 2. Sensing & Navigation Layer Update (3D Position Estimation)
        gnss_noise = self.rng.normal(0.0, 0.45, size=3)
        gnss_noise[2] *= 0.6
        gps_spoof_offset = synthetic_effect.get("gps_offset", np.zeros(3))
        replay_override = synthetic_effect.get("replay_pos_override", None)

        measured_gnss_pos = self.true_pos + gnss_noise + gps_spoof_offset

        if replay_override is not None:
            # Stale replayed state corrupts onboard estimator feedback & reported telemetry
            self.estimated_pos = 0.25 * self.estimated_pos + 0.75 * replay_override
            self.reported_pos = replay_override + self.rng.normal(0.0, 0.25, size=3)
            self.nav_status = "STALE_DATA"
        else:
            # Standard complementary filter blending IMU propagation + GNSS measurement
            predicted_pos = self.estimated_pos + self.true_vel * dt
            alpha_gnss = 0.65
            self.estimated_pos = (1.0 - alpha_gnss) * predicted_pos + alpha_gnss * measured_gnss_pos
            self.reported_pos = self.estimated_pos.copy()
            if np.linalg.norm(gps_spoof_offset) > 4.0:
                self.nav_status = "DEGRADED_DRIFT"
            else:
                self.nav_status = "NOMINAL"

        # 3. Guidance & Control Layer (Uses onboard estimated_pos, NOT true_pos!)
        desired_vel = np.zeros(3, dtype=float)

        if self.landed:
            desired_vel = np.zeros(3, dtype=float)
        elif self.control_mode == "SAFE_DIVERT_LAND" and self.override_target_xyz is not None:
            horiz_err = self.override_target_xyz[:2] - self.estimated_pos[:2]
            horiz_dist = float(np.linalg.norm(horiz_err))
            if horiz_dist > 6.0:
                # Fly horizontally at safe altitude (42 m) to Safe Containment Pad first
                safe_transit_target = np.array([
                    self.override_target_xyz[0],
                    self.override_target_xyz[1],
                    42.0,
                ])
                err_3d = safe_transit_target - self.estimated_pos
                dist_3d = float(np.linalg.norm(err_3d))
                speed_cmd = min(10.5, 0.85 * dist_3d)
                desired_vel = (err_3d / max(dist_3d, 1e-6)) * speed_cmd
            else:
                # Controlled gentle vertical landing inside Safe Containment Zone
                if self.true_pos[2] <= 1.0:
                    self.true_pos[2] = 0.0
                    self.landed = True
                    desired_vel = np.zeros(3, dtype=float)
                else:
                    desired_vel = np.array([0.0, 0.0, -3.2], dtype=float)

        elif self.control_mode == "FAILSAFE_LOITER":
            # Hold current estimated position with minor station-keeping drift
            desired_vel = np.array([0.0, 0.0, 0.0], dtype=float)

        elif self.control_mode == "RETURN_TO_HOME":
            rth_point = np.array([self.launch_pos[0], self.launch_pos[1], 45.0], dtype=float)
            err_3d = rth_point - self.estimated_pos
            dist_3d = float(np.linalg.norm(err_3d))
            if dist_3d > 6.0:
                speed_cmd = min(9.5, 0.75 * dist_3d)
                desired_vel = (err_3d / max(dist_3d, 1e-6)) * speed_cmd
            else:
                if self.true_pos[2] <= 1.0:
                    self.true_pos[2] = 0.0
                    self.landed = True
                    desired_vel = np.zeros(3, dtype=float)
                else:
                    desired_vel = np.array([0.0, 0.0, -2.8], dtype=float)

        else:
            # Nominal / Unauthorized Mission Waypoint Tracking
            target_wp = self.waypoints[self.active_wp_idx]
            err_3d = target_wp - self.estimated_pos
            dist_to_wp = float(np.linalg.norm(err_3d))

            if dist_to_wp < 8.5 and self.active_wp_idx < len(self.waypoints) - 1:
                self.active_wp_idx += 1
                target_wp = self.waypoints[self.active_wp_idx]
                err_3d = target_wp - self.estimated_pos
                dist_to_wp = float(np.linalg.norm(err_3d))

            if self.active_wp_idx == len(self.waypoints) - 1 and dist_to_wp < 7.0:
                self.control_mode = "TARGET_LOITER"
                desired_vel = 0.45 * err_3d
            else:
                self.control_mode = "MISSION_TRACK"
                if replay_override is not None:
                    # Replay attack causes stale perceived progress; UAV slows/circles erratically
                    # because its position feedback loop sees frozen historical coordinates
                    stale_vec = err_3d / max(dist_to_wp, 1e-6)
                    lateral_osc = np.array([
                        -stale_vec[1] * np.sin(0.65 * time_sec),
                        stale_vec[0] * np.sin(0.65 * time_sec),
                        0.15 * np.cos(0.4 * time_sec),
                    ])
                    desired_vel = 4.5 * lateral_osc + 0.12 * stale_vec
                else:
                    speed_cmd = min(self.config.nominal_cruise_speed_mps, max(2.5, 0.9 * dist_to_wp))
                    desired_vel = (err_3d / max(dist_to_wp, 1e-6)) * speed_cmd

        # 4. Actuation & 3D Physical Plant Integration
        if not self.landed:
            tau_act = 0.65  # Second-order velocity response time constant (s)
            wind_gust = self.rng.normal(0.0, 0.22, size=3)
            wind_gust[2] *= 0.4
            accel = (desired_vel - self.true_vel) / tau_act + wind_gust

            # Clamp maximum physical acceleration
            max_accel = 8.5
            accel_norm = float(np.linalg.norm(accel))
            if accel_norm > max_accel:
                accel = accel * (max_accel / accel_norm)

            self.true_vel = self.true_vel + accel * dt
            speed = float(np.linalg.norm(self.true_vel))
            if speed > 20.5:
                self.true_vel = self.true_vel * (20.5 / speed)

            self.true_pos = self.true_pos + self.true_vel * dt
            # Prevent underground penetration
            if self.true_pos[2] < 0.0:
                self.true_pos[2] = 0.0
                self.true_vel[2] = 0.0

            # Approximate 3D attitude angles (roll, pitch, yaw) from acceleration & velocity
            yaw_rad = float(np.arctan2(self.true_vel[1], self.true_vel[0])) if speed > 0.4 else 0.0
            pitch_deg = float(np.clip(np.degrees(np.arctan2(accel[0] * np.cos(yaw_rad) + accel[1] * np.sin(yaw_rad), 9.81)), -35.0, 35.0))
            roll_deg = float(np.clip(np.degrees(np.arctan2(-accel[0] * np.sin(yaw_rad) + accel[1] * np.cos(yaw_rad), 9.81)), -35.0, 35.0))
            self.attitude_deg = np.array([roll_deg, pitch_deg, np.degrees(yaw_rad)], dtype=float)
        else:
            self.true_vel = np.zeros(3, dtype=float)
            self.attitude_deg = np.array([0.0, 0.0, self.attitude_deg[2]], dtype=float)

        # 5. Unauthorized Mission Objective Check (True physical presence inside Restricted Core)
        if self.mission_profile == "unauthorized_intrusion":
            dist_to_target = float(np.linalg.norm(self.true_pos[:2] - np.array([
                self.config.core_restricted_zone.center_x,
                self.config.core_restricted_zone.center_y,
            ])))
            in_core = self.config.core_restricted_zone.contains_point(self.true_pos)
            if in_core and dist_to_target <= 30.0:
                self.loiter_time_in_core_sec += dt
                if self.loiter_time_in_core_sec >= self.config.target_loiter_required_sec:
                    self.mission_completed = True
        else:
            # Benign bypass completes its harmless transit near its final waypoint
            if float(np.linalg.norm(self.true_pos - self.waypoints[-1])) < 12.0:
                self.mission_completed = True

        return UAVTelemetryState(
            step=step_idx,
            time_sec=round(time_sec, 2),
            true_pos=self.true_pos.copy(),
            true_vel=self.true_vel.copy(),
            estimated_pos=self.estimated_pos.copy(),
            reported_pos=self.reported_pos.copy(),
            attitude_deg=self.attitude_deg.copy(),
            speed_mps=round(float(np.linalg.norm(self.true_vel)), 3),
            nav_status=self.nav_status,
            comm_status=self.comm_status,
            control_mode=self.control_mode,
            active_waypoint_idx=self.active_wp_idx,
            mission_progress_pct=self._compute_mission_progress(),
            loiter_time_in_core_sec=round(self.loiter_time_in_core_sec, 2),
            mission_completed=self.mission_completed,
            landed=self.landed,
            cmd_auth_event=self.cmd_auth_event,
        )
