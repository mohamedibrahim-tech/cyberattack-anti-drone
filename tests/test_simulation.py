"""Automated verification suite for the 3D Cyberattack-Based Anti-Drone System."""

from pathlib import Path
import unittest

from src.config import ScenarioConfig
from src.safety_evaluation import run_single_simulation
from src.viewer_3d import build_interactive_3d_html

ROOT = Path(__file__).resolve().parent.parent


class TestAntiDroneSystem3D(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = ScenarioConfig()
        self.base_res = run_single_simulation("baseline", seed=42, config=self.cfg)

    def test_baseline_completes_unauthorized_mission(self) -> None:
        self.assertTrue(self.base_res["metrics"]["mission_completed"])
        self.assertFalse(self.base_res["metrics"]["mission_disrupted"])
        self.assertTrue(self.base_res["metrics"]["remained_safe"])

    def test_four_cyberattack_scenarios_and_hmac_contrast(self) -> None:
        base_df = self.base_res["trajectory_df"]
        base_t = self.base_res["metrics"]["completion_time_sec"]

        for sc in ("gps_spoofing", "comm_dos", "replay_attack", "unauth_command_unprotected"):
            res = run_single_simulation(sc, seed=42, config=self.cfg, baseline_reference_df=base_df, baseline_completion_time_sec=base_t)
            self.assertTrue(res["metrics"]["mission_disrupted"], f"{sc} should disrupt unauthorized mission")
            self.assertTrue(res["metrics"]["remained_safe"], f"{sc} should remain within 3D safety bounds")

        res_hmac = run_single_simulation("unauth_command_hardened", seed=42, config=self.cfg, baseline_reference_df=base_df, baseline_completion_time_sec=base_t)
        self.assertTrue(res_hmac["metrics"]["mission_completed"])
        self.assertFalse(res_hmac["metrics"]["mission_disrupted"])
        self.assertIn("REJECTED_HMAC_FAIL", set(res_hmac["trajectory_df"]["cmd_auth_event"]))

    def test_altitude_slider_and_benign_bird_filtering(self) -> None:
        high_cfg = ScenarioConfig(nominal_cruise_altitude_m=88.0)
        res_high = run_single_simulation("baseline", seed=42, config=high_cfg)
        self.assertGreater(float(res_high["trajectory_df"]["true_z"].max()), 84.0)

        res_uav_pass = run_single_simulation("benign_authorized_uav", seed=42, config=self.cfg)
        self.assertFalse(res_uav_pass["metrics"]["threat_ever_detected"])

        res_bird = run_single_simulation("bird_flock_bio", seed=42, config=self.cfg)
        self.assertFalse(res_bird["metrics"]["threat_ever_detected"])
        self.assertEqual(res_bird["metrics"]["outcome_category"], "BIO_WILDLIFE_IGNORED_0_FP")

    def test_3d_viewer_and_deliverable_files(self) -> None:
        html = build_interactive_3d_html(self.base_res["trajectory_df"], "baseline", self.cfg)
        self.assertIn("<canvas id=\"scene\">", html)

        expected = [
            "app.py",
            "README.md",
            "requirements.txt",
            "docs/Anti_Drone_CPS_Technical_Report.docx",
            "docs/diagrams/architecture_block_diagram.png",
            "docs/diagrams/flowchart_1_gps_spoofing.png",
            "docs/diagrams/flowchart_2_comm_dos.png",
            "docs/diagrams/flowchart_3_replay_attack.png",
            "docs/diagrams/flowchart_4_unauthorized_command.png",
            "results/interactive_3d_airspace.html",
            "results/figures/fig1_3d_trajectories_comparison.png",
            "results/figures/fig2_altitude_ek_and_progress.png",
            "results/figures/fig3_event_timelines.png",
            "results/figures/fig4_thirty_run_comparison.png",
            "results/tables/thirty_run_summary.csv",
            "results/tables/single_case_study_seed42.csv",
        ]
        for rel in expected:
            self.assertTrue((ROOT / rel).exists(), f"Missing deliverable: {rel}")


if __name__ == "__main__":
    unittest.main()
