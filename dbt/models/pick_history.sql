-- Grain: one row per pick submission. This is the paper trail; nothing is filtered out.

WITH timed_picks AS (
    SELECT p.pick_id
      , p.player_id
      , p.game_id
      , p.picked_team_id
      , p.submitted_at
      , s.kickoff_at
      -- A kickoff time that is still TBD counts as not on time; the form hides those games.
      , COALESCE(p.submitted_at < s.kickoff_at, FALSE) AS is_on_time
    FROM {{ source('raw', 'picks') }} AS p
    JOIN {{ source('raw', 'weekly_games') }} AS wg
      ON wg.game_id = p.game_id
    JOIN {{ source('raw', 'schedule') }} AS s
      ON s.schedule_id = wg.schedule_id
)

SELECT tp.pick_id
  , tp.player_id
  , tp.game_id
  , tp.picked_team_id
  , tp.submitted_at
  , tp.kickoff_at
  , CASE WHEN NOT tp.is_on_time THEN 'late'
         WHEN ROW_NUMBER() OVER (
             PARTITION BY tp.player_id, tp.game_id, tp.is_on_time
             ORDER BY tp.submitted_at DESC, tp.pick_id DESC
         ) = 1 THEN 'counted'
         ELSE 'replaced'
    END AS pick_status
  -- NULL until the game is graded, and for pushes and canceled games.
  , tp.picked_team_id = g.covering_team_id AS picked_covering_team
FROM timed_picks AS tp
LEFT JOIN {{ ref('grading') }} AS g
  ON g.game_id = tp.game_id