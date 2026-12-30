import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from bishop import detect
from bishop.config import e2e_for, load_config, split_context_file

ROOT = Path(__file__).resolve().parent.parent


class ConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = load_config(ROOT / "cloud" / "config.toml")
        cls.project = cls.cfg.projects[0]

    def gate(self, name):
        return [g for g in self.project.gates if g.name == name]

    def test_repositories(self):
        self.assertEqual(len(self.project.repos), 15)
        self.assertIs(self.cfg.project_for("lstbob", "tsqr-ui"), self.project)
        self.assertEqual(self.project.board.number, 4)

    def test_the_cloud_watcher_runs_the_issues(self):
        self.assertEqual((self.cfg.executor, self.project.owner), ("cloud", "lstbob"))

    def test_bishop_cannot_change_its_own_rules(self):
        self.assertNotIn("tsqr-bishop", self.project.repos)
        with self.assertRaises(KeyError):
            self.cfg.project_for("lstbob", "tsqr-bishop")

    def test_alerts_go_to_this_repository(self):
        self.assertEqual((self.cfg.notify.github_repo, self.cfg.notify.assignee), ("lstbob/tsqr-bishop", "lstbob"))
        self.assertTrue((ROOT / ".github" / "workflows" / self.cfg.notify.workflow).is_file())

    def test_rules_come_from_a_context_repository(self):
        for entry in self.project.context_files:
            self.assertIn(split_context_file(entry)[0], self.project.context_repos)

    def test_integration_gate_uses_the_init_scripts_of_the_run(self):
        gate = self.gate("integration")[0]
        self.assertEqual(gate.env["TSQR_DEPLOY_INFRA_DIR"], "{run_dir}/tsqr-deploy/infra")
        self.assertIn("tsqr-deploy", self.project.context_repos)

    def test_dotnet_audit_gate_matches_the_preset(self):
        gate = next(g for g in self.gate("deps") if g.env)
        self.assertEqual(gate.run[0], detect.SLN + detect.DOTNET_AUDIT)
        self.assertEqual(gate.env["BISHOP_AUDIT_PY"], detect.DOTNET_AUDIT_PY)

    def test_e2e_gates(self):
        def names(repo):
            return [g.name for g in self.cfg.gates_for(self.project, repo) if g.name.startswith("e2e")]
        self.assertEqual(names("tsqr-sdlc"), [])
        self.assertIn("e2e-api", names("tsqr-communities"))
        self.assertEqual(names("tsqr-ui"), ["e2e-ui"])

    def test_e2e_settings(self):
        support = e2e_for(self.project, "tsqr-support")
        self.assertEqual(len(support.up), 2)
        self.assertEqual(support.infra_patterns, ["^stack-up: ", "^ci-prepare: "])
        for repo in self.project.repos:
            with self.subTest(repo=repo):
                e2e = e2e_for(self.project, repo)
                self.assertEqual(e2e.env_prefixes, ["BISHOP_", "E2E_", "TSQR_"])
                self.assertNotIn("BISHOP_DEPLOY_ENV", e2e.env)

    def test_env_file_goes_to_the_runner_temp_folder(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "rt").mkdir()
            script = root / "tsqr-deploy" / "e2e" / "ci-prepare.sh"
            script.parent.mkdir(parents=True)
            script.write_text('#!/bin/sh\necho "X=1" > "$2"\n')
            script.chmod(0o755)
            done = subprocess.run(
                ["bash", "-c", e2e_for(self.project, "tsqr-support").up[0]], capture_output=True, text=True,
                env={**os.environ, "BISHOP_RUN_DIR": d, "BISHOP_RUN_ID": "t1", "RUNNER_TEMP": str(root / "rt"),
                     "BISHOP_DEPLOY_ENV": str(root / "missing.env")},
            )
            out = root / "rt" / "bishop-e2e-t1.env"
            self.assertEqual((done.returncode, done.stdout), (0, f"BISHOP_ENV BISHOP_DEPLOY_ENV={out}\n"))
            self.assertTrue(out.is_file())


class WorkflowTests(unittest.TestCase):
    def test_workflow_and_code_use_the_same_release(self):
        text = (ROOT / ".github" / "workflows" / "bishop-cloud.yml").read_text()
        used = re.findall(r"uses: lstbob/bishop/\.github/workflows/watch\.yml@(v\d+\.\d+\.\d+)\n", text)
        ref = re.findall(r"bishop-ref: (v\d+\.\d+\.\d+)\n", text)
        self.assertEqual(len(used), 1)
        self.assertEqual(used, ref)


if __name__ == "__main__":
    unittest.main()
