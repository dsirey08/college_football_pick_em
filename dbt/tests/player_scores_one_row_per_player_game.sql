SELECT player_id
  , game_id
  , count(*) AS row_count
FROM {{ ref('player_scores') }}
GROUP BY player_id
  , game_id
HAVING count(*) > 1