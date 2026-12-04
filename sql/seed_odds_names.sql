UPDATE pickem_dev.main.teams
SET odds_api_name = CASE team_name
      WHEN 'Ohio State' THEN 'Ohio State Buckeyes'
      WHEN 'Indiana'    THEN 'Indiana Hoosiers'
      WHEN 'Georgia'    THEN 'Georgia Bulldogs'
      WHEN 'Kent State' THEN 'Kent State Golden Flashes'
    END
WHERE team_name IN ('Ohio State', 'Indiana', 'Georgia', 'Kent State');