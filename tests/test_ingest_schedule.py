"""Offline test for ingest_schedule's command-line safety check."""
import contextlib
import io
import unittest
from unittest import mock

from pipeline import ingest_schedule


class TestIncludePlayoffGuard(unittest.TestCase):
    def test_include_playoff_refuses_prod_and_other_weeks(self):
        for extra in (["--week", "16", "--target", "prod"], ["--week", "14"], []):
            argv = ["ingest_schedule", "--include-playoff", *extra]
            with self.subTest(extra=extra), mock.patch("sys.argv", argv), \
                    mock.patch("pipeline.espn.get_json") as get_json, \
                    mock.patch("pipeline.db.connect") as connect, \
                    contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    ingest_schedule.main()
                self.assertEqual(caught.exception.code, 2)
                get_json.assert_not_called()
                connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
