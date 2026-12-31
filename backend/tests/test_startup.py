"""Start-up settings. Run from backend/: python -m unittest discover tests"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
GOOD = {"MONGO_URI": "mongodb://user:hidden-value@127.0.0.1:1/", "SECRET_KEY": "x" * 40}


def load(**settings):
    """Import the app in a clean process that sees only these settings."""
    env = {"PATH": os.environ["PATH"], **settings}
    return subprocess.run(
        [sys.executable, "-c", "import app.main"], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=60
    )


class StartupTests(unittest.TestCase):
    def test_starts_with_the_required_settings(self):
        self.assertEqual(load(**GOOD).returncode, 0)

    def test_missing_settings_are_all_named_without_a_traceback(self):
        result = load()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("MONGO_URI is missing", result.stderr)
        self.assertIn("SECRET_KEY is missing", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_wrong_values_are_refused_and_never_printed(self):
        for bad in ({"MONGO_URI": "hidden-value"}, {"SECRET_KEY": "hidden-value"}, {"MONGO_DB_NAME": "enejistats"}):
            result = load(**{**GOOD, **bad})
            self.assertNotEqual(result.returncode, 0, bad)
            self.assertIn(next(iter(bad)), result.stderr)
            self.assertNotIn("hidden-value", result.stderr)


if __name__ == "__main__":
    unittest.main()
