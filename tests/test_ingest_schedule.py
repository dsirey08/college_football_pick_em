"""Offline tests for ingest_schedule's safety check and database writes."""
import contextlib
import io
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import duckdb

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


class TestWrite(unittest.TestCase):
    """Runs the real write() against the real table definitions in an in-memory DuckDB."""

    OLD = datetime(2027, 1, 1, 21, 0, tzinfo=timezone.utc)
    NEW = datetime(2027, 1, 1, 22, 30, tzinfo=timezone.utc)

    def setUp(self):
        self.con = duckdb.connect()
        self.addCleanup(self.con.close)
        ddl = Path(__file__).parent.parent / "sql" / "create_tables.sql"
        self.con.execute(ddl.read_text())
        self.con.execute("INSERT INTO weeks VALUES (16, 16)")
        self.save([self.game("9", self.OLD)])
        # Every table that points at a game. A foreign key from any of them would block the update.
        self.con.execute("INSERT INTO odds SELECT schedule_id, 'betmgm', -7.0, now() FROM schedule")
        self.con.execute("INSERT INTO results (schedule_id) SELECT schedule_id FROM schedule")
        self.con.execute("""
            INSERT INTO weekly_games (week_id, schedule_id, slot_number, score_type)
            SELECT 16, schedule_id, 1, 'standings' FROM schedule
        """)

    def game(self, event_id, kickoff):
        return {"espn_event_id": event_id, "week_id": 16, "home_espn_id": "1",
                "away_espn_id": "2", "kickoff_at": kickoff}

    def save(self, games):
        teams = {i: {"team_name": f"Team {i}", "division": "FBS"} for i in ("1", "2")}
        return ingest_schedule.write(self.con, games, teams)

    def kickoffs(self):
        # epoch seconds, so the test doesn't depend on the machine's time zone
        return self.con.execute(
            "SELECT espn_event_id, epoch(kickoff_at) FROM schedule ORDER BY espn_event_id").fetchall()

    def test_rerun_adds_new_game_when_old_one_is_referenced(self):
        self.assertEqual(self.save([self.game("9", self.OLD), self.game("10", self.NEW)]), (0, 1, 2))
        self.assertEqual(self.kickoffs(), [("10", self.NEW.timestamp()), ("9", self.OLD.timestamp())])

    def test_kickoff_change_on_referenced_game(self):
        self.save([self.game("9", self.NEW)])
        self.assertEqual(self.kickoffs(), [("9", self.NEW.timestamp())])


class TestDropScheduleKeysMigration(unittest.TestCase):
    def test_rows_survive_and_kickoff_becomes_editable(self):
        sql = Path(__file__).parent.parent / "sql"
        old_ddl = (sql / "create_tables.sql").read_text()
        key = " REFERENCES schedule (schedule_id),"
        for line in ("schedule_id INTEGER NOT NULL,\n    bookmaker",
                     "schedule_id      INTEGER NOT NULL UNIQUE,",
                     "schedule_id INTEGER PRIMARY KEY,\n    home_score"):
            self.assertEqual(old_ddl.count(line), 1)
            old_ddl = old_ddl.replace(line, line.replace(",", key, 1))

        con = duckdb.connect()
        self.addCleanup(con.close)
        con.execute(old_ddl)
        con.execute("""
            INSERT INTO players (player_name) VALUES ('Dave');
            INSERT INTO weeks VALUES (16, 16);
            INSERT INTO teams (team_name, division) VALUES ('A', 'FBS'), ('B', 'FBS');
            INSERT INTO schedule (espn_event_id, week_id, home_team_id, away_team_id) VALUES ('9', 16, 1, 2);
            INSERT INTO odds VALUES (1, 'betmgm', -7.0, now());
            INSERT INTO results VALUES (1, 21, 17, 'final');
            INSERT INTO weekly_games (week_id, schedule_id, slot_number, score_type) VALUES (16, 1, 1, 'standings');
            INSERT INTO picks (player_id, game_id, picked_team_id) VALUES (1, 1, 1);
        """)
        update = "UPDATE schedule SET kickoff_at = now()"
        with self.assertRaises(duckdb.ConstraintException):
            con.execute(update)

        tables = ("odds", "results", "weekly_games", "picks")
        # Cast to text so the test doesn't need a time zone library.
        rows = lambda: [con.execute(f"SELECT {t}::VARCHAR FROM {t}").fetchall() for t in tables]
        before = rows()
        con.execute((sql / "migrate_drop_schedule_fks.sql").read_text())
        self.assertEqual(rows(), before)
        con.execute(update)
        # New ids continue after the old ones instead of restarting at 1.
        con.execute("INSERT INTO picks (player_id, game_id, picked_team_id) VALUES (1, 1, 2)")
        self.assertEqual(con.execute("SELECT max(pick_id) FROM picks").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
