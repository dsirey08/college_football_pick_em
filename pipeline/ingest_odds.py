"""Fetch BetMGM spreads from The Odds API and append them to the odds table.

Run only after the previous league week's last game has ended: the API returns every game
in one response, including lines for games in progress. Planned pulls: Sunday and Monday at
noon PT (Monday's is the frozen line); after Labor Day, Tuesday morning and Tuesday noon PT.
"""
import argparse
import os
from datetime import datetime, timezone

from dotenv import load_dotenv

from pipeline import db, odds_api

MATCH_SQL = """
SELECT DISTINCT s.schedule_id
  , 'betmgm' AS bookmaker
  , CASE WHEN (t.odds_api_name = o.home_team) = (t.team_id = s.home_team_id)
         THEN o.home_spread
         ELSE -o.home_spread
    END AS home_spread
  , ?::TIMESTAMPTZ AS fetched_at
FROM stage_odds AS o
JOIN teams AS t
  ON t.odds_api_name IN (o.home_team, o.away_team)
JOIN schedule AS s
  ON t.team_id IN (s.home_team_id, s.away_team_id)
 AND ABS(EPOCH(s.kickoff_at) - EPOCH(o.commence_time)) < 6 * 3600
"""

PREVIEW_SQL = """
SELECT m.schedule_id
  , th.team_name AS espn_home
  , ta.team_name AS espn_away
  , m.home_spread
  , m.fetched_at
FROM matched AS m
JOIN schedule AS s ON s.schedule_id = m.schedule_id
JOIN teams AS th ON th.team_id = s.home_team_id
JOIN teams AS ta ON ta.team_id = s.away_team_id
ORDER BY m.schedule_id
"""


def main():
    parser = argparse.ArgumentParser(description="Append BetMGM spreads to odds.")
    parser.add_argument("--target", choices=["dev", "prod"], default="dev")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    load_dotenv()
    payload = odds_api.fetch_spreads(os.environ["ODDS_API_KEY"])
    rows = odds_api.parse_spreads(payload)
    fetched_at = datetime.now(timezone.utc)
    print(f"Parsed {len(rows)} games")

    con = db.connect(args.target)
    con.execute("""
        CREATE TEMP TABLE stage_odds (
            odds_event_id VARCHAR
          , commence_time TIMESTAMPTZ
          , home_team     VARCHAR
          , away_team     VARCHAR
          , home_spread   DECIMAL(4,1)
        )
    """)
    con.executemany(
        "INSERT INTO stage_odds VALUES (?, ?, ?, ?, ?)",
        [(r["odds_event_id"], r["commence_time"], r["home_team"], r["away_team"], r["home_spread"]) for r in rows],
    )
    con.execute(f"CREATE TEMP TABLE matched AS {MATCH_SQL}", [fetched_at])
    print(con.sql(PREVIEW_SQL))

    if args.dry_run:
        print("Dry run: nothing written.")
        return
    con.execute("INSERT INTO odds SELECT * FROM matched ON CONFLICT DO NOTHING")
    print(f"Inserted {con.sql('SELECT COUNT(*) FROM matched').fetchone()[0]} odds rows")


if __name__ == "__main__":
    main()
