-- Grain: one row per slate game that is final or canceled.
-- Canceled games have no score, so every outcome column is NULL and nobody earns a point.
-- Winning and covering are separate facts; points follow the cover.

WITH final_games AS (
    SELECT wg.game_id
      , wg.week_id
      , wg.score_type
      , s.home_team_id
      , s.away_team_id
      , r.home_score
      , r.away_score
      , r.game_status
      , wg.home_spread
      -- No line at the freeze means straight up, which is the same as a spread of 0.
      , r.home_score + COALESCE(wg.home_spread, 0) - r.away_score AS home_cover_margin
    FROM {{ source('raw', 'weekly_games') }} AS wg
    JOIN {{ source('raw', 'schedule') }} AS s
      ON s.schedule_id = wg.schedule_id
    JOIN {{ source('raw', 'results') }} AS r
      ON r.schedule_id = wg.schedule_id
    WHERE r.game_status IN ('final', 'canceled')
)

SELECT game_id
  , week_id
  , score_type
  , home_team_id
  , away_team_id
  , home_score
  , away_score
  , game_status
  , home_spread
  , home_cover_margin
  , CASE WHEN home_score > away_score THEN home_team_id
         WHEN home_score < away_score THEN away_team_id
    END AS winning_team_id
  -- Exactly 0 is a push: no covering team, so nobody can match it and score.
  , CASE WHEN home_cover_margin > 0 THEN home_team_id
         WHEN home_cover_margin < 0 THEN away_team_id
    END AS covering_team_id
  , home_cover_margin = 0 AS is_push
FROM final_games
