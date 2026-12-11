"""
Module 1: Target UAV 3D Cyber-Physical System (CPS) & Airspace Entity Simulator.

Models all five CPS functional layers of a quadrotor UAV in 3D ENU coordinates:
1. Sensing (GNSS 3D position, Barometer altitude, IMU velocity)
2. Navigation / State Estimation (blended 3D position & velocity filter)
3. Communication & Command Authentication (C2 link availability, freshness, HMAC-SHA256)
4. Control (3D waypoint guidance, velocity saturation, failsafe state machine)
5. Actuation & 3D Physical Kinematics/Dynamics (position, velocity, roll/pitch/yaw, mission progress)

Also supports benign authorized commuter drones and biological wildlife (flying birds)
for realistic radar Micro-Doppler / RF false-alarm evaluation.
"""

from dataclasses import dataclass
import hashlib
import hmac
from typing import Dict, Optional, Tuple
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
    command_name: str
    target_xyz: Tuple[float, float, float]
    auth_token: Optional[str] = None
    source_tag: str = "COUNTER_UAV_SIM"


@dataclass
class UAVTelemetryState:
    """Snapshot of true physical vs. perceived/reported 3D state at step k."""
    step: int
    time_sec: float
    true_pos: np.ndarray
    true_vel: np.ndarray
    estimated_pos: np.ndarray
    reported_pos: np.ndarray
    attitude_deg: np.ndarray
    speed_mps: float
    nav_status: str
    comm_status: str
    control_mode: str
    active_waypoint_idx: int
    mission_progress_pct: float
    loiter_time_in_core_sec: float
    mission_completed: bool
    landed: bool
    cmd_auth_event: str
    entity_type: str                # "uav" or "bird"
    micro_doppler_sig: str          # "ROTOR_BLADE_FLASH" or "BIO_WINGBEAT"
    has_rf_telemetry: bool


class TargetUAVSimulator3D:
    """3D Cyber-Physical UAV & airspace entity model supporting hostile, benign, and biological profiles."""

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
        base_alt = float(config.nominal_cruise_altitude_m)

        if mission_profile == "bird_flock":
            self.entity_type = "bird"
            self.micro_doppler_sig = "BIO_WINGBEAT"
            self.has_rf_telemetry = False
            bird_alt = max(12.0, min(95.0, base_alt * 0.72))
            offset = float(self.rng.uniform(-18.0, 18.0))
            self.launch_pos = np.array([85.0, 265.0 + offset, bird_alt], dtype=float)
            self.waypoints = [
                np.array([185.0, 330.0 + offset, bird_alt + 6.0]),
                np.array([258.0, 415.0 + offset, bird_alt - 4.0]),
                np.array([275.0, 505.0 + offset, bird_alt + 5.0]),
                np.array([195.0, 565.0, bird_alt]),
            ]
        elif mission_profile == "benign_bypass":
            self.entity_type = "uav"
            self.micro_doppler_sig = "ROTOR_BLADE_FLASH"
            self.has_rf_telemetry = True
            corridor_offset = float(self.rng.uniform(-12.0, 35.0))
            self.launch_pos = np.array([40.0 + corridor_offset, 115.0, 0.0], dtype=float)
            self.waypoints = [
                np.array([40.0 + corridor_offset, 115.0, base_alt]),
                np.array([98.0 + corridor_offset * 1.1, 315.0, base_alt + 2.0]),
                np.array([138.0 + corridor_offset, 505.0, base_alt]),
                np.array([195.0 + corridor_offset, 575.0, max(10.0, base_alt - 3.0)]),
            ]
        else:
            self.entity_type = "uav"
            self.micro_doppler_sig = "ROTOR_BLADE_FLASH"
            self.has_rf_telemetry = True
            pos_jitter = self.rng.normal(0.0, 2.0, size=2)
            self.launch_pos = np.array([
                config.launch_point[0] + pos_jitter[0],
                config.launch_point[1] + pos_jitter[1],
                config.launch_point[2],
            ], dtype=float)
            self.waypoints = [np.array(wp, dtype=float) for wp in config.get_scaled_waypoints()]

        self.true_pos = self.launch_pos.copy()
        self.true_vel = np.zeros(3, dtype=float)
        self.estimated_pos = self.launch_pos.copy()
        self.reported_pos = self.launch_pos.copy()
        self.attitude_deg = np.zeros(3, dtype=float)

        self.active_wp_idx = 0
        self.control_mode = "BIO_NATURAL_FLIGHT" if self.entity_type == "bird" else "MISSION_TRACK"
        self.nav_status = "BIO_VISUAL" if self.entity_type == "bird" else "NOMINAL"
        self.comm_status = "NO_RF_EMISSION" if self.entity_type == "bird" else "CONNECTED"
        self.cmd_auth_event = "NONE"

        self.consecutive_comm_loss_sec = 0.0
        self.loiter_time_in_core_sec = 0.0
        self.mission_completed = False
        self.landed = False
        self.override_target_xyz: Optional[np.ndarray] = None
        self.last_valid_seq_id = 0

    def _compute_mission_progress(self) -> float:
        """Calculates mission progress (0-100%) toward the final objective."""
        if self.entity_type == "bird" or self.mission_profile == "benign_bypass":
            final_wp = self.waypoints[-1]
            init_d = float(np.linalg.norm(final_wp - self.launch_pos))
            rem_d = float(np.linalg.norm(final_wp - self.true_pos))
            return round(max(0.0, min(100.0, 100.0 * (1.0 - rem_d / max(init_d, 1.0)))), 1)

        if self.mission_completed:
            return 100.0
        final_wp = self.waypoints[-1]
        initial_dist = float(np.linalg.norm(final_wp - self.launch_pos))
        remaining_dist = float(np.linalg.norm(final_wp - self.true_pos))
        spatial_pct = max(0.0, min(85.0, 85.0 * (1.0 - remaining_dist / max(initial_dist, 1.0))))
        loiter_pct = 15.0 * min(1.0, self.loiter_time_in_core_sec / self.config.target_loiter_required_sec)
        return round(spatial_pct + loiter_pct, 2)

    # ==========================================================================
    # [HMAC / COMMAND AUTHENTICATION] Attack 4A (Legacy) vs Attack 4B (Hardened)
    # Search keywords: HMAC, AUTH, FAKE_COMMAND, REJECTED_HMAC_FAIL
    # ==========================================================================
    def process_command(self, cmd: Optional[CommandFrame]) -> str:
        """Evaluates incoming C2 command frame against HMAC-SHA256 authentication policy."""
        if cmd is None or self.entity_type == "bird":
            return "NONE"

        if self.require_command_auth:
            expected_hmac = compute_command_hmac(cmd.command_name, cmd.target_xyz, cmd.seq_id)
            if cmd.auth_token is None or not hmac.compare_digest(cmd.auth_token, expected_hmac):
                return "REJECTED_HMAC_FAIL"
            if cmd.seq_id <= self.last_valid_seq_id:
                return "REJECTED_REPLAY_SEQ"
            self.last_valid_seq_id = cmd.seq_id
            event = "ACCEPTED_VALID_HMAC"
        else:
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
        dt = self.config.dt
        self.cmd_auth_event = "NONE"

        # ======================================================================
        # [BIRD / BIOLOGICAL FLIGHT] Natural curving bird trajectory (zero RF)
        # Search keywords: BIRD, WILDLIFE, BIO_WINGBEAT
        # ======================================================================
        if self.entity_type == "bird":
            target_wp = self.waypoints[self.active_wp_idx]
            err = target_wp - self.true_pos
            dist = float(np.linalg.norm(err))
            if dist < 12.0 and self.active_wp_idx < len(self.waypoints) - 1:
                self.active_wp_idx += 1
                target_wp = self.waypoints[self.active_wp_idx]
                err = target_wp - self.true_pos
                dist = float(np.linalg.norm(err))

            dir_vec = err / max(dist, 1e-6)
            # Natural organic meandering & thermal bobbing (~5.8 m/s)
            meander = np.array([
                -dir_vec[1] * 1.9 * np.sin(0.45 * time_sec),
                dir_vec[0] * 1.9 * np.sin(0.45 * time_sec),
                1.1 * np.sin(0.85 * time_sec),
            ])
            bird_speed = 5.8 + 1.1 * np.cos(0.35 * time_sec)
            desired_vel = dir_vec * bird_speed + meander
            self.true_vel = 0.78 * self.true_vel + 0.22 * desired_vel + self.rng.normal(0.0, 0.15, size=3)
            self.true_pos = self.true_pos + self.true_vel * dt
            self.true_pos[2] = max(8.5, self.true_pos[2])

            self.estimated_pos = self.true_pos.copy()
            self.reported_pos = self.true_pos.copy()
            spd = float(np.linalg.norm(self.true_vel))
            yaw_deg = float(np.degrees(np.arctan2(self.true_vel[1], self.true_vel[0]))) if spd > 0.2 else 0.0
            bank_deg = float(18.0 * np.sin(0.45 * time_sec))
            self.attitude_deg = np.array([bank_deg, 4.0 * np.sin(0.85 * time_sec), yaw_deg], dtype=float)

            if float(np.linalg.norm(self.true_pos - self.waypoints[-1])) < 14.0:
                self.mission_completed = False  # Not an unauthorized mission

            return UAVTelemetryState(
                step=step_idx,
                time_sec=round(time_sec, 2),
                true_pos=self.true_pos.copy(),
                true_vel=self.true_vel.copy(),
                estimated_pos=self.estimated_pos.copy(),
                reported_pos=self.reported_pos.copy(),
                attitude_deg=self.attitude_deg.copy(),
                speed_mps=round(spd, 3),
                nav_status="BIO_VISUAL",
                comm_status="NO_RF_EMISSION",
                control_mode="BIO_NATURAL_FLIGHT",
                active_waypoint_idx=self.active_wp_idx,
                mission_progress_pct=0.0,
                loiter_time_in_core_sec=0.0,
                mission_completed=False,
                landed=False,
                cmd_auth_event="NONE",
                entity_type="bird",
                micro_doppler_sig="BIO_WINGBEAT",
                has_rf_telemetry=False,
            )

        # ======================================================================
        # [COMMUNICATION & FAILSAFE] Attack 2 (Comm DoS) triggers Hover -> RTH
        # Search keywords: DOS_FAILSAFE, LINK_LOST, FAILSAFE_LOITER, RETURN_TO_HOME
        # ======================================================================
        comm_available = synthetic_effect.get("comm_available", True)
        comm_delay = synthetic_effect.get("comm_delay_sec", 0.02)

        if not comm_available or comm_delay > 1.2:
            self.consecutive_comm_loss_sec += dt
            self.comm_status = "LINK_LOST" if self.consecutive_comm_loss_sec >= 2.0 else "PACKET_LOSS"
        else:
            self.consecutive_comm_loss_sec = max(0.0, self.consecutive_comm_loss_sec - 2.0 * dt)
            self.comm_status = "CONNECTED"

        injected_cmd = synthetic_effect.get("injected_command", None)
        if injected_cmd is not None and comm_available:
            self.cmd_auth_event = self.process_command(injected_cmd)

        if self.control_mode not in ("SAFE_DIVERT_LAND",):
            if self.consecutive_comm_loss_sec >= 5.0:
                self.control_mode = "RETURN_TO_HOME"
            elif self.consecutive_comm_loss_sec >= 2.2:
                self.control_mode = "FAILSAFE_LOITER"
            elif self.comm_status == "CONNECTED" and self.control_mode in ("FAILSAFE_LOITER",):
                self.control_mode = "MISSION_TRACK"

        # ======================================================================
        # [SENSING & NAVIGATION FILTER] Computes perceived position p_hat (estimated_pos)
        # Search keywords: SENSING, NAVIGATION, P_HAT, ESTIMATOR, GNSS_NOISE
        # ======================================================================
        gnss_noise = self.rng.normal(0.0, 0.45, size=3)
        gnss_noise[2] *= 0.6
        gps_spoof_offset = synthetic_effect.get("gps_offset", np.zeros(3))
        replay_override = synthetic_effect.get("replay_pos_override", None)

        measured_gnss_pos = self.true_pos + gnss_noise + gps_spoof_offset

        if replay_override is not None:
            self.estimated_pos = 0.25 * self.estimated_pos + 0.75 * replay_override
            self.reported_pos = replay_override + self.rng.normal(0.0, 0.25, size=3)
            self.nav_status = "STALE_DATA"
        else:
            predicted_pos = self.estimated_pos + self.true_vel * dt
            alpha_gnss = 0.65
            self.estimated_pos = (1.0 - alpha_gnss) * predicted_pos + alpha_gnss * measured_gnss_pos
            self.reported_pos = self.estimated_pos.copy()
            if np.linalg.norm(gps_spoof_offset) > 4.0:
                self.nav_status = "DEGRADED_DRIFT"
            else:
                self.nav_status = "NOMINAL"

        # ======================================================================
        # [AUTOPILOT CONTROL - KEY WEAKNESS] Steers using estimated_pos (p_hat), NOT true_pos!
        # Search keywords: CONTROL, AUTOPILOT, KEY_WEAKNESS, SAFE_DIVERT_LAND
        # ======================================================================
        desired_vel = np.zeros(3, dtype=float)
        safe_transit_alt = float(np.clip(self.config.nominal_cruise_altitude_m * 0.82, 18.0, 95.0))

        if self.landed:
            desired_vel = np.zeros(3, dtype=float)
        elif self.control_mode == "SAFE_DIVERT_LAND" and self.override_target_xyz is not None:
            horiz_err = self.override_target_xyz[:2] - self.estimated_pos[:2]
            horiz_dist = float(np.linalg.norm(horiz_err))
            if horiz_dist > 6.0:
                safe_transit_target = np.array([
                    self.override_target_xyz[0],
                    self.override_target_xyz[1],
                    safe_transit_alt,
                ])
                err_3d = safe_transit_target - self.estimated_pos
                dist_3d = float(np.linalg.norm(err_3d))
                speed_cmd = min(10.5, 0.85 * dist_3d)
                desired_vel = (err_3d / max(dist_3d, 1e-6)) * speed_cmd
            else:
                if self.true_pos[2] <= 1.0:
                    self.true_pos[2] = 0.0
                    self.landed = True
                    desired_vel = np.zeros(3, dtype=float)
                else:
                    desired_vel = np.array([0.0, 0.0, -3.2], dtype=float)

        elif self.control_mode == "FAILSAFE_LOITER":
            desired_vel = np.array([0.0, 0.0, 0.0], dtype=float)

        elif self.control_mode == "RETURN_TO_HOME":
            rth_point = np.array([self.launch_pos[0], self.launch_pos[1], safe_transit_alt], dtype=float)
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
            target_wp = self.waypoints[self.active_wp_idx]
            err_3d = target_wp - self.estimated_pos
            dist_to_wp = float(np.linalg.norm(err_3d))

            if dist_to_wp < 8.5 and self.active_wp_idx < len(self.waypoints) - 1:
                self.active_wp_idx += 1
                target_wp = self.waypoints[self.active_wp_idx]
                err_3d = target_wp - self.estimated_pos
                dist_to_wp = float(np.linalg.norm(err_3d))

            if self.active_wp_idx == len(self.waypoints) - 1 and dist_to_wp < 7.0 and self.mission_profile == "unauthorized_intrusion":
                self.control_mode = "TARGET_LOITER"
                desired_vel = 0.45 * err_3d
            else:
                self.control_mode = "MISSION_TRACK"
                if replay_override is not None:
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

        # ======================================================================
        # [PHYSICS & ACTUATION] 3D motors, acceleration limits, wind gusts, attitude
        # Search keywords: PHYSICS, ACTUATION, WIND, ATTITUDE, ROLL_PITCH_YAW
        # ======================================================================
        if not self.landed:
            tau_act = 0.65
            wind_gust = self.rng.normal(0.0, 0.22, size=3)
            wind_gust[2] *= 0.4
            accel = (desired_vel - self.true_vel) / tau_act + wind_gust

            max_accel = 8.5
            accel_norm = float(np.linalg.norm(accel))
            if accel_norm > max_accel:
                accel = accel * (max_accel / accel_norm)

            self.true_vel = self.true_vel + accel * dt
            speed = float(np.linalg.norm(self.true_vel))
            if speed > 20.5:
                self.true_vel = self.true_vel * (20.5 / speed)

            self.true_pos = self.true_pos + self.true_vel * dt
            if self.true_pos[2] < 0.0:
                self.true_pos[2] = 0.0
                self.true_vel[2] = 0.0

            yaw_rad = float(np.arctan2(self.true_vel[1], self.true_vel[0])) if speed > 0.4 else 0.0
            pitch_deg = float(np.clip(np.degrees(np.arctan2(accel[0] * np.cos(yaw_rad) + accel[1] * np.sin(yaw_rad), 9.81)), -35.0, 35.0))
            roll_deg = float(np.clip(np.degrees(np.arctan2(-accel[0] * np.sin(yaw_rad) + accel[1] * np.cos(yaw_rad), 9.81)), -35.0, 35.0))
            self.attitude_deg = np.array([roll_deg, pitch_deg, np.degrees(yaw_rad)], dtype=float)
        else:
            self.true_vel = np.zeros(3, dtype=float)
            self.attitude_deg = np.array([0.0, 0.0, self.attitude_deg[2]], dtype=float)

        # ======================================================================
        # [MISSION OBJECTIVE CHECK] 5.0-second hover over Restricted Core = Mission Complete
        # Search keywords: MISSION_COMPLETE, LOITER_CHECK, CORE_HOVER
        # ======================================================================
        if self.mission_profile == "unauthorized_intrusion":
            dist_to_target = float(np.linalg.norm(self.true_pos[:2] - np.array([
                self.config.core_restricted_zone.center_x,
                self.config.core_restricted_zone.center_y,
            ])))
            in_core = self.config.core_restricted_zone.horizontal_distance_to_center(self.true_pos) <= self.config.core_restricted_zone.radius
            if in_core and dist_to_target <= 30.0:
                self.loiter_time_in_core_sec += dt
                if self.loiter_time_in_core_sec >= self.config.target_loiter_required_sec:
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
            entity_type=self.entity_type,
            micro_doppler_sig=self.micro_doppler_sig,
            has_rf_telemetry=self.has_rf_telemetry,
        )
