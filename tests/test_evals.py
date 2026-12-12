"""Self-tests for the eval decision rule (evals/run-evals.py). No model session is started."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RUN = REPO / "evals" / "run-evals.py"
METRICS = REPO / "tests" / "fixtures" / "evals" / "metrics.csv"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(RUN), *args], capture_output=True, text=True, timeout=60)


class ConvertTests(unittest.TestCase):
    def test_eval_results_become_decidable_rows(self) -> None:
        import json
        import tempfile
        run_ = lambda s, c=0.2: {"score": s, "costUsd": c, "turns": 5, "durationSeconds": 60, "error": None}
        abl = {"cases": [{"name": "evX", "arms": {"with": [run_(1), run_(1), run_(1)],
                                                  "without": [run_(0, 0.1), run_(0, 0.1), run_(1, 0.1)]}}]}
        null = {"cases": [{"name": "evX", "arms": {"with": [run_(1), run_(1), run_(1), dict(run_(0), error="cap")]}}]}
        with tempfile.TemporaryDirectory() as d:
            a, n, m = Path(d, "a.json"), Path(d, "n.json"), Path(d, "m.csv")
            a.write_text(json.dumps(abl)); n.write_text(json.dumps(null))
            conv = run("convert", "--model", "m1", str(a), str(n))
            self.assertEqual(conv.returncode, 0, conv.stderr)
            self.assertEqual(len(conv.stdout.strip().splitlines()), 1 + 3 + 3 + 3)  # errored run left out
            m.write_text(conv.stdout)
            res = run("decide", str(m))
        self.assertIn("KEEP (IMPROVES: wins 2, losses 0", res.stdout)
        self.assertIn("tokens +100%", res.stdout)


class DecideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        res = run("decide", str(METRICS))
        assert res.returncode == 0, res.stderr
        cls.rows = {line.split()[2]: line for line in res.stdout.splitlines()}

    def test_replicated_improvement_is_kept(self) -> None:
        self.assertIn("KEEP (IMPROVES", self.rows["improves"])

    def test_one_shot_win_does_not_count_and_costly_rule_is_trimmed(self) -> None:
        self.assertIn("TRIM (NO-EFFECT: wins 1", self.rows["oneshot"])

    def test_cheap_no_effect_is_watched_not_kept(self) -> None:
        self.assertIn("KEEP-WATCH", self.rows["noeffect-cheap"])

    def test_rule_that_hurts_a_newer_model_is_retired(self) -> None:
        self.assertIn("RETIRE (WORSENS", self.rows["worse-new-model"])

    def test_owner_visible_defect_retires_even_when_scores_improve(self) -> None:
        self.assertIn("RETIRE (IMPROVES", self.rows["defects"])

    def test_fewer_than_three_reps_decides_nothing(self) -> None:
        self.assertIn("INSUFFICIENT", self.rows["short"])

    def test_improvement_inside_the_with_vs_with_spread_is_no_effect(self) -> None:
        self.assertIn("KEEP-WATCH (NO-EFFECT (within null): wins 2, losses 0", self.rows["noisy"])
        self.assertIn("effect +0.67 vs null 0.67", self.rows["noisy"])

    def test_improvement_beyond_the_null_is_kept(self) -> None:
        self.assertIn("effect +0.67 vs null 0.00", self.rows["improves"])

    def test_missing_null_arm_decides_nothing(self) -> None:
        self.assertIn("INSUFFICIENT", self.rows["no-null"])
        self.assertIn("with2=0", self.rows["no-null"])


class PlanTests(unittest.TestCase):
    def test_plan_prints_both_models_and_never_runs(self) -> None:
        res = run("plan", "--current", "model-a", "--candidate", "model-b")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.count("claude plugin eval ."), 4)
        self.assertEqual(res.stdout.count("--ablation none"), 2)
        self.assertIn("--ablation with-without", res.stdout)
        self.assertIn("worktree add", res.stdout)

    def test_single_run_is_refused(self) -> None:
        self.assertEqual(run("plan", "--current", "m", "--runs", "1").returncode, 2)

    def test_every_case_is_tagged_with_a_skill_and_a_live_rule(self) -> None:
        res = run("cases")
        lines = res.stdout.strip().splitlines()
        self.assertGreaterEqual(len(lines), 6)
        rule_ids = set()
        for skill in (REPO / "skills").iterdir():
            text = (skill / "SKILL.md").read_text() if (skill / "SKILL.md").exists() else ""
            rule_ids |= {line.split()[1] for line in text.splitlines() if line.startswith("### ")}
        for line in lines:
            self.assertIn("skill:", line)
            for tag in line.split():
                if tag.startswith("rule:"):
                    self.assertIn(tag[5:], rule_ids, f"{line.split()[0]} tags a missing rule {tag}")


class GraderLintTests(unittest.TestCase):
    def test_no_trace_grader_matches_skill_text(self) -> None:
        res = run("lint-graders")
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_a_pattern_quoted_by_a_skill_is_flagged(self) -> None:
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("run_evals", REPO / "evals" / "run-evals.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            case = Path(d) / "cases" / "evX"
            case.mkdir(parents=True)
            (case / "case.yaml").write_text("graders:\n  - name: no-pgrep\n    type: regex\n    pattern: 'pgrep -f'\n"
                                            "    match: not_contains\n    target: trace\n")
            self.assertEqual(mod.lint_graders(Path(d) / "cases", REPO / "skills"), [("evX", "no-pgrep", "pgrep -f")])


if __name__ == "__main__":
    unittest.main()
