-- Grain: one row per player per graded game, using their latest pick before kickoff.

WITH latest_picks AS (
    SELECT p.player_id
      , p.game_id
      , p.picked_team_id
      , p.submitted_at
    FROM {{ source('raw', 'picks') }} AS p
    JOIN {{ source('raw', 'weekly_games') }} AS wg
      ON wg.game_id = p.game_id
    JOIN {{ source('raw', 'schedule') }} AS s
      ON s.schedule_id = wg.schedule_id
    WHERE p.submitted_at < s.kickoff_at
    -- Newest on-time pick wins; pick_id breaks an exact timestamp tie.
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY p.player_id, p.game_id
        ORDER BY p.submitted_at DESC, p.pick_id DESC
    ) = 1
)

SELECT lp.player_id
  , lp.game_id
  , g.week_id
  , g.score_type
  , lp.picked_team_id
  , g.covering_team_id
  , lp.submitted_at
  -- A push or canceled game has no covering team, so it falls through to 0.
  , CASE WHEN lp.picked_team_id = g.covering_team_id THEN 1 ELSE 0 END AS points_earned
FROM latest_picks AS lp
JOIN {{ ref('grading') }} AS g
  ON g.game_id = lp.game_id