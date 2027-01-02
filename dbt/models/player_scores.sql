-- Grain: one row per player per graded game. pick_history decides which pick counts.

SELECT ph.player_id
  , ph.game_id
  , g.week_id
  , g.score_type
  , ph.picked_team_id
  , g.covering_team_id
  , ph.submitted_at
  -- A push or canceled game has no covering team, so it falls through to 0.
  , CASE WHEN ph.picked_team_id = g.covering_team_id THEN 1 ELSE 0 END AS points_earned
FROM {{ ref('pick_history') }} AS ph
JOIN {{ ref('grading') }} AS g
  ON g.game_id = ph.game_id
WHERE ph.pick_status = 'counted'