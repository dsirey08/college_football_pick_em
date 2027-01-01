"""Ingest ESPN scores and game status into the results table.

Usage (run from the project root):
  python -m pipeline.ingest_results                 # the latest two league weeks, pickem_dev
  python -m pipeline.ingest_results --week 14       # one specific league week (backfill)
  python -m pipeline.ingest_results --dry-run       # show what would change, no writes
  python -m pipeline.ingest_results --target prod   # write to pickem_prod

Idempotent: one row per game, updated in place as its status and score change.
Games must already be in the schedule table, so run ingest_schedule first.
"""
import argparse
from datetime import datetime, timezone

from pipeline import db, espn

# Matching the home team too means a home/away mix-up is left out instead of scored backwards.
MATCH_SQL = """
SELECT s.schedule_id
  , r.home_score
  , r.away_score
  , r.game_status
FROM stg_results AS r
JOIN schedule AS s
  ON s.espn_event_id = r.espn_event_id
JOIN teams AS h
  ON h.team_id = s.home_team_id
 AND h.espn_team_id = r.home_espn_id
"""

UPSERT_SQL = """
INSERT INTO results (schedule_id, home_score, away_score, game_status)
SELECT * FROM matched
ON CONFLICT (schedule_id) DO UPDATE
SET home_score = excluded.home_score
  , away_score = excluded.away_score
  , game_status = excluded.game_status
"""

PREVIEW_SQL = """
SELECT s.week_id
  , ta.team_name AS away
  , m.away_score
  , th.team_name AS home
  , m.home_score
  , m.game_status
FROM matched AS m
JOIN schedule AS s ON s.schedule_id = m.schedule_id
JOIN teams AS th ON th.team_id = s.home_team_id
JOIN teams AS ta ON ta.team_id = s.away_team_id
WHERE th.is_listed OR ta.is_listed
ORDER BY s.kickoff_at
"""


def fetch_results(week):
    """Fetch and parse one league week across all three ESPN groups. Dedupes by event id."""
    rows = {}
    for group_id in espn.GROUP_DIVISIONS:
        params = {**week["espn_params"], "groups": group_id, "limit": 500}
        for row in espn.parse_results(espn.get_json(f"{espn.SITE_BASE}/scoreboard", params)):
            rows[row["espn_event_id"]] = row
    return rows


def match(con, rows):
    """Stage parsed rows and match them to our schedule in a TEMP table. Returns the match count."""
    con.execute("""
        CREATE OR REPLACE TEMP TABLE stg_results (
            espn_event_id VARCHAR
          , home_espn_id  VARCHAR
          , home_score    INTEGER
          , away_score    INTEGER
          , game_status   VARCHAR
        )
    """)
    con.executemany(
        "INSERT INTO stg_results VALUES (?, ?, ?, ?, ?)",
        [(r["espn_event_id"], r["home_espn_id"], r["home_score"], r["away_score"], r["game_status"]) for r in rows],
    )
    con.execute(f"CREATE OR REPLACE TEMP TABLE matched AS {MATCH_SQL}")
    return con.execute("SELECT count(*) FROM matched").fetchone()[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--week", type=int, help="league week 1-16 (default: latest two started weeks)")
    parser.add_argument("--target", default="dev", choices=["dev", "prod"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    weeks = espn.league_weeks(espn.get_json(f"{espn.SITE_BASE}/scoreboard"))
    if args.week is not None:
        selected = [w for w in weeks if w["week"] == args.week]
        if not selected:
            raise SystemExit(f"No league week {args.week}")
    else:
        selected = espn.weeks_to_score(datetime.now(timezone.utc), weeks)

    rows = {}
    for week in selected:
        rows.update(fetch_results(week))
    print(f"League weeks {[w['week'] for w in selected]}: parsed {len(rows)} games from ESPN")
    if not rows:
        print("Nothing to write.")
        return

    con = db.connect(args.target)
    matched = match(con, list(rows.values()))
    print(f"Matched {matched} to our schedule; ignored {len(rows) - matched} we don't track")
    for status, games in con.execute(
            "SELECT game_status, count(*) FROM matched GROUP BY game_status ORDER BY game_status").fetchall():
        print(f"  {status}: {games}")
    print("Watchlist games:")
    print(con.sql(PREVIEW_SQL))

    if args.dry_run:
        print("Dry run: nothing written.")
    else:
        con.execute(UPSERT_SQL)
        print(f"Saved {matched} results to {db.DATABASES[args.target]}")
    con.close()


if __name__ == "__main__":
    main()
