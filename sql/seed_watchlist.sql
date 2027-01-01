-- Test watchlist (Division I). Idempotent: safe to re-run.
-- Teams must already exist: run ingest_schedule first, which inserts them.
-- team_name = ESPN's name; odds_api_name = The Odds API's name for the same team.
UPDATE teams
SET is_listed = TRUE
  , list_type = 'DI'
  , odds_api_name = w.odds_api_name
FROM (
    VALUES
        ('Ohio State', 'Ohio State Buckeyes')
      , ('Indiana', 'Indiana Hoosiers')
      , ('Kent State', 'Kent State Golden Flashes')
      , ('Georgia', 'Georgia Bulldogs')
      , ('BYU', 'BYU Cougars')
      , ('Notre Dame', 'Notre Dame Fighting Irish')
      , ('Iowa', 'Iowa Hawkeyes')
      , ('Wake Forest', 'Wake Forest Demon Deacons')
      , ('Texas', 'Texas Longhorns')
      , ('Utah', 'Utah Utes')
) AS w (team_name, odds_api_name)
WHERE teams.team_name = w.team_name;
