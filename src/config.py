"""
Configuration and 3D Airspace Scenario Definitions for the
Cyberattack-Based Anti-Drone System (Course: CCY4301).

All models, signals, coordinates, and attack effects defined here are strictly
synthetic, offline software abstractions for academic simulation only.
"""

from dataclasses import dataclass, field
from typing import List, Tuple
import numpy as np


@dataclass(frozen=True)
class CylinderZone3D:
    """Represents a 3D cylindrical airspace volume in ENU coordinates (meters)."""
    name: str
    center_x: float
    center_y: float
    radius: float
    min_alt: float
    max_alt: float
    color_hex: str

    def contains_point(self, pos: np.ndarray) -> bool:
        dx = pos[0] - self.center_x
        dy = pos[1] - self.center_y
        horiz_dist = float(np.hypot(dx, dy))
        return horiz_dist <= self.radius and (self.min_alt <= pos[2] <= self.max_alt)

    def horizontal_distance_to_center(self, pos: np.ndarray) -> float:
        return float(np.hypot(pos[0] - self.center_x, pos[1] - self.center_y))


@dataclass(frozen=True)
class Building3D:
    """3D industrial structure inside the protected facility for visual and collision context."""
    name: str
    center_x: float
    center_y: float
    width_x: float
    depth_y: float
    height_z: float
    color_hex: str
    shape_type: str = "box"  # "box", "tower", "silo", "cooling_tower", "substation"


# ==============================================================================
# [SAFETY LIMITS] Physical 3D boundaries & flight envelope constraints
# Search keywords: SAFETY, ALTITUDE_LIMIT, CEILING, SPEED_LIMIT, TILT_LIMIT
# ==============================================================================
@dataclass(frozen=True)
class SafetyLimits3D:
    """Physical and operational safety constraints in 3D space."""
    airspace_min_x: float = 0.0
    airspace_max_x: float = 600.0
    airspace_min_y: float = 0.0
    airspace_max_y: float = 600.0
    min_safe_flight_altitude: float = 8.0      # [ALTITUDE_LIMIT] Below 8m outside landing pads = crash hazard
    max_safe_flight_altitude: float = 120.0    # [ALTITUDE_LIMIT / CEILING] Above 120m = civil airspace breach
    max_total_speed_mps: float = 22.0          # [SPEED_LIMIT] Max safe airspeed (m/s)
    max_descent_rate_mps: float = 7.5          # [DESCENT_LIMIT] Max controlled vertical drop rate (m/s)
    max_attitude_tilt_deg: float = 42.0        # [TILT_LIMIT] Max safe roll/pitch angle (degrees)


# ==============================================================================
# [SCENARIO CONFIG] Change drone ALTITUDE, SPEED, DURATION, WAYPOINTS & ZONES here
# Search keywords: ALTITUDE, SPEED, LOITER, WAYPOINTS, ZONES, CORE, SAFE_PAD, CIVILIAN
# ==============================================================================
@dataclass
class ScenarioConfig:
    """Complete 3D restricted-facility anti-drone scenario specification."""
    dt: float = 0.2                            # [TIMESTEP] 0.2s = 5 Hz simulation loop (5 steps/second)
    max_duration_sec: float = 85.0             # [DURATION] Maximum simulated flight window (seconds)
    nominal_cruise_speed_mps: float = 11.5     # [SPEED] Default target UAV cruise speed (m/s) - edit here
    nominal_cruise_altitude_m: float = 55.0    # [ALTITUDE] Default target UAV cruise altitude (m) - edit here
    target_loiter_required_sec: float = 5.0    # [LOITER / MISSION_GOAL] Seconds over Core to complete mission

    # [LAUNCH & WAYPOINTS] 3D Launch point and unauthorized route (X, Y, Z in meters)
    launch_point: Tuple[float, float, float] = (55.0, 60.0, 0.0)
    mission_waypoints: List[Tuple[float, float, float]] = field(default_factory=lambda: [
        (55.0, 60.0, 50.0),     # WP0: Initial vertical climb to 50m
        (175.0, 170.0, 58.0),   # WP1: Outer approach corridor
        (295.0, 290.0, 56.0),   # WP2: Perimeter breach entry point
        (420.0, 420.0, 48.0),   # WP3: Restricted Industrial Core Target (5s hover point)
    ])

    def get_scaled_waypoints(self) -> List[Tuple[float, float, float]]:
        """[ALTITUDE_SCALING] Dynamically adjusts all 3D waypoint altitudes to `nominal_cruise_altitude_m`."""
        alt = float(self.nominal_cruise_altitude_m)
        if abs(alt - 55.0) < 0.05:
            return list(self.mission_waypoints)
        target_alt = max(4.0, alt - 4.0) if alt >= 12.0 else alt
        return [
            (55.0, 60.0, max(4.0, alt - 3.0)),
            (175.0, 170.0, alt + 2.0),
            (295.0, 290.0, alt),
            (420.0, 420.0, target_alt),
        ]

    # Core Restricted Industrial Zone (Red No-Fly Zone)
    core_restricted_zone: CylinderZone3D = field(default_factory=lambda: CylinderZone3D(
        name="Restricted Industrial Core",
        center_x=420.0,
        center_y=420.0,
        radius=80.0,
        min_alt=0.0,
        max_alt=120.0,
        color_hex="#dc2626",
    ))

    # Outer Surveillance & Early-Warning Buffer (Amber Zone)
    early_warning_zone: CylinderZone3D = field(default_factory=lambda: CylinderZone3D(
        name="Outer Surveillance Buffer",
        center_x=420.0,
        center_y=420.0,
        radius=215.0,
        min_alt=0.0,
        max_alt=130.0,
        color_hex="#f59e0b",
    ))

    # Designated Safe Containment / Diversion Landing Zone (Green Zone)
    safe_diversion_zone: CylinderZone3D = field(default_factory=lambda: CylinderZone3D(
        name="Safe Containment & Landing Pad",
        center_x=155.0,
        center_y=445.0,
        radius=50.0,
        min_alt=0.0,
        max_alt=120.0,
        color_hex="#16a34a",
    ))

    # Civilian / Populated Staff Quarters Exclusion Zone (Collateral Risk Zone)
    civilian_hazard_zone: CylinderZone3D = field(default_factory=lambda: CylinderZone3D(
        name="Civilian Staff & Highway Corridor",
        center_x=465.0,
        center_y=175.0,
        radius=65.0,
        min_alt=0.0,
        max_alt=120.0,
        color_hex="#7c3aed",
    ))

    # Rich 3D Industrial Facility & Civilian Structures
    facility_buildings: List[Building3D] = field(default_factory=lambda: [
        Building3D("Main Turbine Hall", 420.0, 420.0, 44.0, 32.0, 26.0, "#475569", "box"),
        Building3D("Control & SCADA Tower", 386.0, 446.0, 16.0, 16.0, 42.0, "#334155", "tower"),
        Building3D("High-Voltage Substation", 452.0, 392.0, 26.0, 22.0, 15.0, "#64748b", "substation"),
        Building3D("Cooling Tower A", 448.0, 446.0, 18.0, 18.0, 32.0, "#94a3b8", "silo"),
        Building3D("Cooling Tower B", 426.0, 456.0, 16.0, 16.0, 30.0, "#94a3b8", "silo"),
        Building3D("Civilian Staff Housing", 458.0, 172.0, 34.0, 22.0, 22.0, "#7c3aed", "box"),
        Building3D("Civilian Clinic & Offices", 482.0, 195.0, 22.0, 18.0, 17.0, "#8b5cf6", "box"),
    ])

    safety_limits: SafetyLimits3D = field(default_factory=SafetyLimits3D)

    # Intervention timing window defaults
    default_attack_start_sec: float = 18.0
    default_attack_end_sec: float = 85.0


SCENARIO_METADATA = {
    "baseline": {
        "label": "Baseline (No Counter-Action)",
        "short_label": "Baseline",
        "subsystem": "None (Nominal Navigation & Communication)",
        "cia_property": "None",
        "color": "#3b82f6",
        "entity_type": "uav",
    },
    "gps_spoofing": {
        "label": "1. GNSS/GPS Spoofing (Safe Diversion)",
        "short_label": "GPS Spoofing",
        "subsystem": "GNSS Receiver & Navigation State Estimator",
        "cia_property": "Integrity",
        "color": "#f97316",
        "entity_type": "uav",
    },
    "comm_dos": {
        "label": "2. Communication DoS / Jamming Effect",
        "short_label": "Comm DoS",
        "subsystem": "C2 Wireless Telemetry & Command Link",
        "cia_property": "Availability",
        "color": "#ef4444",
        "entity_type": "uav",
    },
    "replay_attack": {
        "label": "3. Telemetry / Navigation Replay Attack",
        "short_label": "Replay Attack",
        "subsystem": "Telemetry Stream & State Feedback Loop",
        "cia_property": "Freshness",
        "color": "#a855f7",
        "entity_type": "uav",
    },
    "unauth_command_unprotected": {
        "label": "4A. Unauthorized Command (Legacy UAV)",
        "short_label": "Unauth Cmd (Legacy)",
        "subsystem": "Command Receiver & Flight Mode Dispatcher",
        "cia_property": "Authenticity",
        "color": "#06b6d4",
        "entity_type": "uav",
    },
    "unauth_command_hardened": {
        "label": "4B. Unauthorized Command (HMAC-Hardened UAV)",
        "short_label": "Unauth Cmd (HMAC)",
        "subsystem": "Cryptographic Command Verifier (HMAC-SHA256)",
        "cia_property": "Authenticity (Protected)",
        "color": "#84cc16",
        "entity_type": "uav",
    },
    "benign_authorized_uav": {
        "label": "5. Normal Authorized Drone Pass-By (False-Alarm Test)",
        "short_label": "Authorized Drone",
        "subsystem": "Monitoring Filter (Tangential Public Corridor)",
        "cia_property": "False-Alarm Check",
        "color": "#14b8a6",
        "entity_type": "uav",
    },
    "bird_flock_bio": {
        "label": "6. Flying Bird / Wildlife Pass-By (Bio-Radar Filter Test)",
        "short_label": "Flying Bird (Bio)",
        "subsystem": "3D Radar Micro-Doppler & RF Presence Filter",
        "cia_property": "Bio-Target Discrimination",
        "color": "#eab308",
        "entity_type": "bird",
    },
}

# Primary hostile scenarios evaluated in the 30-run counter-UAV benchmark table
HOSTILE_SCENARIO_KEYS = [
    "baseline",
    "gps_spoofing",
    "comm_dos",
    "replay_attack",
    "unauth_command_unprotected",
    "unauth_command_hardened",
]
