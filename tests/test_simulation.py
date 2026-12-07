"""Automated verification suite for the 3D Cyberattack-Based Anti-Drone System."""

from pathlib import Path
import unittest

from src.config import ScenarioConfig
from src.safety_evaluation import run_single_simulation, train_and_evaluate_ml_classifier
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

        # Hardened HMAC UAV should reject unauthenticated command and complete mission
        res_hmac = run_single_simulation("unauth_command_hardened", seed=42, config=self.cfg, baseline_reference_df=base_df, baseline_completion_time_sec=base_t)
        self.assertTrue(res_hmac["metrics"]["mission_completed"])
        self.assertFalse(res_hmac["metrics"]["mission_disrupted"])
        self.assertIn("REJECTED_HMAC_FAIL", set(res_hmac["trajectory_df"]["cmd_auth_event"]))

    def test_3d_viewer_and_ml_classifier(self) -> None:
        html = build_interactive_3d_html(self.base_res["trajectory_df"], "baseline", self.cfg)
        self.assertIn("<canvas id=\"scene\">", html)
        ml = train_and_evaluate_ml_classifier(seed=2026)
        self.assertGreaterEqual(ml["accuracy"], 0.85)
        self.assertEqual(ml["split_sizes"]["test"], 48)

    def test_all_deliverable_files_exist(self) -> None:
        expected = [
            "app.py",
            "README.md",
            "requirements.txt",
            "docs/Technical_Report.md",
            "docs/Technical_Report_PrintReady.html",
            "docs/Presentation_Guide_and_Slides.md",
            "docs/Presentation_Deck.html",
            "docs/Individual_Contribution_Statement.md",
            "docs/diagrams/architecture_block_diagram.png",
            "docs/diagrams/flowchart_1_gps_spoofing.png",
            "docs/diagrams/flowchart_2_comm_dos.png",
            "docs/diagrams/flowchart_3_replay_attack.png",
            "docs/diagrams/flowchart_4_unauthorized_command.png",
            "results/interactive_3d_airspace.html",
            "results/figures/fig1_3d_trajectories_comparison.png",
            "results/figures/fig2_altitude_ek_and_progress.png",
            "results/figures/fig3_event_timelines.png",
            "results/figures/fig4_monte_carlo_comparison.png",
            "results/figures/fig5_ml_classifier_evaluation.png",
            "results/tables/monte_carlo_summary.csv",
            "results/tables/single_case_study_seed42.csv",
        ]
        for rel in expected:
            self.assertTrue((ROOT / rel).exists(), f"Missing deliverable: {rel}")


if __name__ == "__main__":
    unittest.main()
