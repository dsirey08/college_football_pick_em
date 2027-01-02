-- Grain: one row per player, season to date. Players with no scored picks show 0.

WITH totals AS (
    SELECT p.player_id
      , p.player_name
      , COALESCE(SUM(CASE WHEN ps.score_type = 'standings' THEN ps.points_earned END), 0)::INTEGER AS standings_points
      , COALESCE(SUM(CASE WHEN ps.score_type = 'tiebreaker' THEN ps.points_earned END), 0)::INTEGER AS tiebreaker_points
    FROM {{ source('raw', 'players') }} AS p
    LEFT JOIN {{ ref('player_scores') }} AS ps
      ON ps.player_id = p.player_id
    GROUP BY p.player_id
      , p.player_name
)

SELECT player_id
  , player_name
  , standings_points
  , tiebreaker_points
  -- Tiebreaker points only order players who are level on standings points.
  , RANK() OVER (
      ORDER BY standings_points DESC, tiebreaker_points DESC
    ) AS standings_rank
FROM totals