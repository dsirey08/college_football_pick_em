"""Offline tests for score parsing and the results upsert."""
import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from pipeline import espn, ingest_results

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / name).read_text())


def one_game(status, state, completed, home="21", away="17"):
    """A minimal scoreboard response holding one game."""
    return {"events": [{"id": "9", "competitions": [{
        "status": {"type": {"name": status, "state": state, "completed": completed}},
        "competitors": [{"homeAway": "home", "team": {"id": "1"}, "score": home},
                        {"homeAway": "away", "team": {"id": "2"}, "score": away}]}]}]}


class TestParseResults(unittest.TestCase):
    def test_final_scores(self):
        data = load("bowls_2025.json")
        rows = {r["espn_event_id"]: r for r in espn.parse_results(data)}
        self.assertEqual(len(rows), 46)
        self.assertEqual({r["game_status"] for r in rows.values()}, {"final"})
        la_bowl = next(e["id"] for e in data["events"] if e["shortName"] == "BOIS VS WASH")
        self.assertEqual(rows[la_bowl], {"espn_event_id": la_bowl, "home_espn_id": "264",
                                         "home_score": 38, "away_score": 10, "game_status": "final"})

    def test_scheduled_games_have_no_score(self):
        rows = espn.parse_results(load("w14_fbs.json"))
        self.assertEqual(len(rows), 3)  # the 7 TBD games are skipped
        self.assertEqual({(r["game_status"], r["home_score"], r["away_score"]) for r in rows},
                         {("scheduled", None, None)})

    def test_in_progress_is_not_final(self):
        row = espn.parse_results(one_game("STATUS_IN_PROGRESS", "in", False))[0]
        self.assertEqual((row["game_status"], row["home_score"], row["away_score"]), ("in_progress", 21, 17))

    def test_canceled_and_postponed_are_never_final(self):
        for name, expected in (("STATUS_CANCELED", "canceled"), ("STATUS_POSTPONED", "postponed")):
            with self.subTest(name=name):
                row = espn.parse_results(one_game(name, "post", True, "0", "0"))[0]
                self.assertEqual((row["game_status"], row["home_score"]), (expected, None))

    def test_final_without_score_fails_loudly(self):
        with self.assertRaises(ValueError):
            espn.parse_results(one_game("STATUS_FINAL", "post", True, home=None))


class TestWeeksToScore(unittest.TestCase):
    def test_current_and_previous_week(self):
        weeks = espn.league_weeks(load("scoreboard_current.json"))
        # Monday Nov 30, 12:30 am Pacific: week 14 has just begun, week 13 may still be finishing
        pulled = espn.weeks_to_score(datetime(2026, 11, 30, 8, 30, tzinfo=timezone.utc), weeks)
        self.assertEqual([w["week"] for w in pulled], [13, 14])


class TestUpsert(unittest.TestCase):
    """Runs the real matching and upsert SQL in an in-memory DuckDB."""

    def setUp(self):
        self.con = duckdb.connect()
        self.addCleanup(self.con.close)
        self.con.execute("CREATE TABLE teams (team_id INT, espn_team_id VARCHAR)")
        self.con.execute("INSERT INTO teams VALUES (10, '1'), (20, '2')")
        self.con.execute("CREATE TABLE schedule (schedule_id INT, espn_event_id VARCHAR, home_team_id INT)")
        self.con.execute("INSERT INTO schedule VALUES (100, '9', 10)")
        self.con.execute("CREATE TABLE results (schedule_id INT PRIMARY KEY, home_score INT, away_score INT, game_status VARCHAR)")

    def save(self, rows):
        matched = ingest_results.match(self.con, rows)
        self.con.execute(ingest_results.UPSERT_SQL)
        return matched

    def saved(self):
        return self.con.execute("SELECT * FROM results").fetchall()

    def test_rerun_updates_the_same_row(self):
        self.save(espn.parse_results(one_game("STATUS_IN_PROGRESS", "in", False, "7", "0")))
        self.assertEqual(self.saved(), [(100, 7, 0, "in_progress")])
        final = espn.parse_results(one_game("STATUS_FINAL", "post", True))
        self.save(final)
        self.save(final)
        self.assertEqual(self.saved(), [(100, 21, 17, "final")])

    def test_unknown_game_or_swapped_home_team_is_ignored(self):
        row = espn.parse_results(one_game("STATUS_FINAL", "post", True))[0]
        self.assertEqual(self.save([{**row, "espn_event_id": "404"}, {**row, "home_espn_id": "2"}]), 0)
        self.assertEqual(self.saved(), [])


if __name__ == "__main__":
    unittest.main()
