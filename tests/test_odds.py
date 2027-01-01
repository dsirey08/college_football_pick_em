"""Offline tests for odds parsing and matching odds to the schedule."""
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from pipeline import ingest_odds, odds_api

FIXTURE = Path(__file__).parent / "fixtures" / "odds_ncaaf_spreads.json"
KICKOFF = "2027-01-01T21:00:00Z"
FETCHED = datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc)


class ParseSpreads(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(FIXTURE.read_text())
        self.rows = {r["home_team"]: r for r in odds_api.parse_spreads(self.payload)}

    def test_spread_is_from_home_teams_perspective(self):
        self.assertEqual(self.rows["Georgia Bulldogs"]["home_spread"], -8.0)
        self.assertEqual(self.rows["Buffalo Bulls"]["home_spread"], 7.5)

    def test_no_line_is_none(self):
        self.assertIsNone(self.rows["Miami (OH) RedHawks"]["home_spread"])

    def test_error_payload_fails_loudly(self):
        with self.assertRaises(ValueError):
            odds_api.parse_spreads({"message": "quota reached"})


class MatchToSchedule(unittest.TestCase):
    """Runs the real MATCH_SQL in an in-memory DuckDB. ESPN's home team is Georgia."""

    def match(self, home, away, spread, byu_listed=False):
        con = duckdb.connect()
        self.addCleanup(con.close)
        con.execute("CREATE TABLE teams (team_id INT, odds_api_name VARCHAR)")
        con.execute("INSERT INTO teams VALUES (1, 'Georgia Bulldogs'), (2, ?)", ["BYU Cougars" if byu_listed else None])
        con.execute("CREATE TABLE schedule (schedule_id INT, home_team_id INT, away_team_id INT, kickoff_at TIMESTAMPTZ)")
        con.execute("INSERT INTO schedule VALUES (246, 1, 2, ?::TIMESTAMPTZ)", [KICKOFF])
        con.execute("CREATE TABLE stage_odds (commence_time TIMESTAMPTZ, home_team VARCHAR, away_team VARCHAR, home_spread DECIMAL(4,1))")
        con.execute("INSERT INTO stage_odds VALUES (?::TIMESTAMPTZ, ?, ?, ?)", [KICKOFF, home, away, spread])
        con.execute(f"CREATE TABLE matched AS {ingest_odds.MATCH_SQL}", [FETCHED.isoformat()])
        return [None if s is None else float(s) for (s,) in con.execute("SELECT home_spread FROM matched").fetchall()]

    def test_same_home_team_keeps_sign(self):
        self.assertEqual(self.match("Georgia Bulldogs", "BYU Cougars", -18.0), [-18.0])

    def test_neutral_site_swap_flips_sign(self):
        self.assertEqual(self.match("BYU Cougars", "Georgia Bulldogs", 18.0), [-18.0])

    def test_two_watchlist_teams_give_one_row(self):
        self.assertEqual(self.match("Georgia Bulldogs", "BYU Cougars", -18.0, byu_listed=True), [-18.0])
        self.assertEqual(self.match("BYU Cougars", "Georgia Bulldogs", 18.0, byu_listed=True), [-18.0])

    def test_no_line_stays_null(self):
        self.assertEqual(self.match("BYU Cougars", "Georgia Bulldogs", None), [None])


if __name__ == "__main__":
    unittest.main()
