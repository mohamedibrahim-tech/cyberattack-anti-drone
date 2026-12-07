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


@dataclass(frozen=True)
class SafetyLimits3D:
    """Physical and operational safety constraints in 3D space."""
    airspace_min_x: float = 0.0
    airspace_max_x: float = 600.0
    airspace_min_y: float = 0.0
    airspace_max_y: float = 600.0
    min_safe_flight_altitude: float = 8.0      # Below 8m outside landing zones = low-altitude crash hazard
    max_safe_flight_altitude: float = 120.0    # Above 120m = regulated civil airspace breach
    max_total_speed_mps: float = 22.0          # Structural / dynamic instability threshold
    max_descent_rate_mps: float = 7.5          # Uncontrolled descent threshold
    max_attitude_tilt_deg: float = 42.0        # Excessive roll/pitch tilt angle


@dataclass
class ScenarioConfig:
    """Complete 3D restricted-facility anti-drone scenario specification."""
    dt: float = 0.2                            # Simulation timestep (5 Hz control/telemetry loop)
    max_duration_sec: float = 85.0             # Maximum simulated flight window (seconds)
    nominal_cruise_speed_mps: float = 11.5     # Target unauthorized UAV cruise speed (m/s)
    target_loiter_required_sec: float = 5.0    # Time inside Core Zone needed to complete unauthorized mission

    # 3D Launch point and unauthorized mission waypoints (x, y, z in meters)
    launch_point: Tuple[float, float, float] = (55.0, 60.0, 0.0)
    mission_waypoints: List[Tuple[float, float, float]] = field(default_factory=lambda: [
        (55.0, 60.0, 50.0),     # WP0: Initial vertical climb to ingress altitude
        (175.0, 170.0, 58.0),   # WP1: Outer approach corridor
        (295.0, 290.0, 56.0),   # WP2: Perimeter breach entry point
        (420.0, 420.0, 48.0),   # WP3: Restricted Industrial Core Target (overhead surveillance/payload point)
    ])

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

    # 3D Industrial Facility Buildings inside Core Restricted Zone
    facility_buildings: List[Building3D] = field(default_factory=lambda: [
        Building3D("Main Turbine Hall", 420.0, 420.0, 42.0, 32.0, 28.0, "#475569"),
        Building3D("Control & SCADA Tower", 390.0, 445.0, 18.0, 18.0, 40.0, "#334155"),
        Building3D("High-Voltage Substation", 448.0, 395.0, 26.0, 24.0, 16.0, "#64748b"),
        Building3D("Storage Silo A", 445.0, 445.0, 16.0, 16.0, 32.0, "#94a3b8"),
        Building3D("Civilian Admin Block", 465.0, 175.0, 36.0, 24.0, 22.0, "#6d28d9"),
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
        "color": "#2563eb",
    },
    "gps_spoofing": {
        "label": "GNSS/GPS Spoofing (Safe Diversion)",
        "short_label": "GPS Spoofing",
        "subsystem": "GNSS Receiver & Navigation State Estimator",
        "cia_property": "Integrity",
        "color": "#ea580c",
    },
    "comm_dos": {
        "label": "Communication DoS / Jamming Effect",
        "short_label": "Comm DoS",
        "subsystem": "C2 Wireless Telemetry & Command Link",
        "cia_property": "Availability",
        "color": "#dc2626",
    },
    "replay_attack": {
        "label": "Telemetry / Navigation Replay Attack",
        "short_label": "Replay Attack",
        "subsystem": "Telemetry Stream & State Feedback Loop",
        "cia_property": "Freshness",
        "color": "#9333ea",
    },
    "unauth_command_unprotected": {
        "label": "Unauthorized Command (Unauthenticated UAV)",
        "short_label": "Unauth Cmd (Legacy)",
        "subsystem": "Command Receiver & Flight Mode Dispatcher",
        "cia_property": "Authentication",
        "color": "#0891b2",
    },
    "unauth_command_hardened": {
        "label": "Unauthorized Command (HMAC-Hardened UAV)",
        "short_label": "Unauth Cmd (HMAC)",
        "subsystem": "Cryptographic Command Verifier (HMAC-SHA256)",
        "cia_property": "Authentication (Protected)",
        "color": "#65a30d",
    },
}
