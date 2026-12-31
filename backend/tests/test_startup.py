"""Start-up settings. Run from backend/: python -m unittest discover tests"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

from pymongo.errors import OperationFailure, ServerSelectionTimeoutError

BACKEND = Path(__file__).resolve().parents[1]
GOOD = {"MONGO_URI": "mongodb://user:hidden-value@127.0.0.1:1/", "SECRET_KEY": "x" * 40}
CHECK = """
import asyncio
import app.main
from app.core import cache
from app.core.config import get_settings
from app.services import storage
s = get_settings()
print("uploads", storage.configure(), "port", s.smtp_port, "db", s.mongo_db_name, "url", s.base_url)
asyncio.run(cache.connect())
"""


def load(**settings):
    """Load the app in a clean process that sees only these settings."""
    env = {"PATH": os.environ["PATH"], **settings}
    return subprocess.run([sys.executable, "-c", CHECK], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=60)


class RequiredSettings(unittest.TestCase):
    def test_missing_or_blank_settings_are_all_named_without_a_traceback(self):
        for settings in ({}, {"MONGO_URI": "", "SECRET_KEY": ""}):
            result = load(**settings)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("MONGO_URI is missing", result.stderr)
            self.assertIn("SECRET_KEY is missing", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_wrong_values_are_refused_and_never_printed(self):
        for bad in ({"MONGO_URI": "hidden-value"}, {"SECRET_KEY": "hidden-value"}, {"MONGO_DB_NAME": "enejistats"},
                    {"MONGO_DB_NAME": "hidden-value here"}):
            result = load(**{**GOOD, **bad})
            self.assertNotEqual(result.returncode, 0, bad)
            self.assertIn(next(iter(bad)), result.stderr)
            self.assertNotIn("hidden-value", result.stderr)
            self.assertNotIn("Traceback", result.stderr)


class OptionalSettings(unittest.TestCase):
    def test_a_mistyped_optional_setting_never_stops_the_website(self):
        for bad in ({"CLOUDINARY_URL": "hidden-value"}, {"CLOUDINARY_URL": "cloudinary://hidden-value"},
                    {"UPSTASH_REDIS_URL": "hidden-value:6379"}, {"UPSTASH_REDIS_URL": "redis://a:hidden-value@h:abc"},
                    {"SMTP_PORT": "hidden-value"}):
            result = load(**{**GOOD, **bad})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(next(iter(bad)), result.stderr)
            self.assertNotIn("hidden-value", result.stderr)

    def test_blank_values_use_the_defaults(self):
        result = load(**GOOD, SMTP_PORT="", MONGO_DB_NAME="", CLOUDINARY_URL="", UPSTASH_REDIS_URL="")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("uploads False port 587 db meksmediatech", result.stdout)

    def test_values_pasted_with_their_name_quotes_or_no_https_still_work(self):
        result = load(**GOOD, CLOUDINARY_URL='CLOUDINARY_URL="cloudinary://1:a@cloud"', SITE_URL="www.meksmediatech.com.ng/")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("uploads True", result.stdout)
        self.assertIn("url https://www.meksmediatech.com.ng\n", result.stdout)


class DatabaseReasons(unittest.TestCase):
    def test_each_failure_says_what_to_correct(self):
        os.environ.setdefault("MONGO_URI", GOOD["MONGO_URI"])
        os.environ.setdefault("SECRET_KEY", GOOD["SECRET_KEY"])
        from app.core.config import ConfigurationError
        from app.core.database import readable_errors

        for error, words in (
            (OperationFailure("bad auth : authentication failed", 8000), "username or password"),
            (OperationFailure("user is not allowed to do action [createIndex]", 8000), "may not write"),
            (ServerSelectionTimeoutError("timed out"), "Network Access"),
        ):
            with self.assertRaisesRegex(ConfigurationError, words), readable_errors():
                raise error


if __name__ == "__main__":
    unittest.main()
