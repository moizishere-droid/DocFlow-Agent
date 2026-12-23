"""Verify the Phase 01 packaging and local configuration contract."""

import importlib
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class FoundationTests(unittest.TestCase):
    def test_package_is_importable(self) -> None:
        self.assertIsNotNone(importlib.import_module("app").__file__)

    def test_direct_dev_dependencies_are_pinned(self) -> None:
        with (ROOT / "pyproject.toml").open("rb") as file:
            project = tomllib.load(file)["project"]
        self.assertEqual(project["name"], "docflow-agent")
        dev = project["optional-dependencies"]["dev"]
        for name in ("pytest", "ruff", "ipykernel"):
            self.assertTrue(any(pin.startswith(f"{name}==") for pin in dev), name)

    def test_environment_example_contains_no_database_password(self) -> None:
        variables = dict(
            line.split("=", 1)
            for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")
        )
        self.assertEqual(variables["POSTGRES_PASSWORD"], "")
        self.assertEqual(variables["POSTGRES_DB"], "docflow")
        self.assertEqual(variables["POSTGRES_PORT"], "5432")
