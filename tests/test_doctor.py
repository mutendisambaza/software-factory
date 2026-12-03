"""Tests for the `factory doctor` repos check."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from factory.doctor import run_doctor  # noqa: E402


class TestDoctorRepoOrigin(unittest.TestCase):
    def repos_check(self, repo: str, origin_url: str):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            clone = Path(tmp) / "clone"
            (home / "repos").mkdir(parents=True)
            clone.mkdir()
            subprocess.run(["git", "init", "-q", str(clone)], check=True)
            subprocess.run(
                ["git", "-C", str(clone), "remote", "add", "origin", origin_url], check=True
            )
            (home / "repos" / "repo.md").write_text(
                f"---\nrepo: {repo}\nlocal_clone: {clone}\n---\n", encoding="utf-8"
            )
            with mock.patch("factory.doctor.GitHubClient"), mock.patch.dict(
                os.environ, {"SOFTWARE_FACTORY_STATE": str(Path(tmp) / "state")}
            ):
                checks = run_doctor(home)
        return next(c for c in checks if c.name == "repos")

    def test_matching_https_origin_passes(self) -> None:
        check = self.repos_check("Owner/Name", "https://github.com/owner/name.git")
        self.assertTrue(check.ok, check.detail)

    def test_mismatched_origin_fails(self) -> None:
        check = self.repos_check("fork/software-factory", "https://github.com/upstream/software-factory")
        self.assertFalse(check.ok)
        self.assertEqual(
            check.detail,
            "fork/software-factory: origin is upstream/software-factory, "
            "config says fork/software-factory",
        )

    def test_ssh_host_alias_origin_passes(self) -> None:
        check = self.repos_check("owner/name", "git@github-personal:owner/name.git")
        self.assertTrue(check.ok, check.detail)


if __name__ == "__main__":
    unittest.main()
