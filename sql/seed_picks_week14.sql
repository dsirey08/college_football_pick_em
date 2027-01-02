-- Week 14 TEST picks for the 4 test players in pickem_dev. Idempotent.
-- Run seed_slate_week14.sql first.
-- Worked out by hand from the league rules (standings points, tiebreaker points):
--   Dave 5, 1 | Karen 4, 0 | Mark 3, 1 | Lauren 3, 0
-- Mark and Lauren tie on purpose, so the tiebreaker has something to do.

INSERT INTO players (player_name)
VALUES ('Dave'), ('Lauren'), ('Mark'), ('Karen')
ON CONFLICT DO NOTHING;

-- minutes_from_kickoff: NULL = an ordinary early pick (Thursday noon PT); negative = before kickoff.
-- picks is append-only with no natural unique key, so NOT EXISTS keeps re-runs from duplicating rows.
INSERT INTO picks (player_id, game_id, picked_team_id, submitted_at)
SELECT n.player_id
  , n.game_id
  , n.picked_team_id
  , n.submitted_at
FROM (
    SELECT p.player_id
      , wg.game_id
      , CASE v.side WHEN 'home' THEN s.home_team_id WHEN 'away' THEN s.away_team_id END AS picked_team_id
      , CASE WHEN v.minutes_from_kickoff IS NULL THEN TIMESTAMPTZ '2026-12-03 12:00:00-08'
             ELSE s.kickoff_at + to_minutes(v.minutes_from_kickoff)
        END AS submitted_at
    FROM (
        VALUES
            ('Dave', 1, 'home', NULL)
          , ('Dave', 2, 'away', NULL)
          , ('Dave', 3, 'home', NULL)
          , ('Dave', 4, 'away', NULL)
          , ('Dave', 5, 'home', NULL)
          , ('Dave', 6, 'home', NULL)
          , ('Dave', 7, 'home', NULL)
          , ('Dave', 8, 'away', NULL)
          , ('Dave', 12, 'home', NULL)
          , ('Lauren', 1, 'away', NULL)
          -- Changed after kickoff: the change is ignored and the first pick stands.
          , ('Lauren', 1, 'home', 5)
          , ('Lauren', 2, 'home', NULL)
          , ('Lauren', 3, 'away', NULL)
          , ('Lauren', 4, 'away', NULL)
          , ('Lauren', 5, 'away', NULL)
          , ('Lauren', 6, 'away', NULL)
          , ('Lauren', 7, 'away', NULL)
          , ('Lauren', 8, 'home', NULL)
          , ('Lauren', 12, 'away', NULL)
          , ('Mark', 1, 'home', NULL)
          , ('Mark', 2, 'home', NULL)
          , ('Mark', 3, 'home', NULL)
          , ('Mark', 4, 'home', NULL)
          , ('Mark', 5, 'away', NULL)
          , ('Mark', 6, 'home', NULL)
          -- Only pick for this game, and it is late: right team, no point.
          , ('Mark', 7, 'home', 10)
          , ('Mark', 8, 'away', NULL)
          , ('Mark', 12, 'home', NULL)
          , ('Karen', 1, 'home', NULL)
          , ('Karen', 2, 'home', NULL)
          -- Changed an hour before kickoff: the change counts.
          , ('Karen', 2, 'away', -60)
          , ('Karen', 3, 'away', NULL)
          , ('Karen', 4, 'away', NULL)
          -- Karen never picks slot 5.
          , ('Karen', 6, 'away', NULL)
          , ('Karen', 7, 'away', NULL)
          , ('Karen', 8, 'home', NULL)
          , ('Karen', 12, 'away', NULL)
    ) AS v (player_name, slot_number, side, minutes_from_kickoff)
    JOIN players AS p
      ON p.player_name = v.player_name
    JOIN weekly_games AS wg
      ON wg.week_id = 14
     AND wg.slot_number = v.slot_number
    JOIN schedule AS s
      ON s.schedule_id = wg.schedule_id
) AS n
WHERE NOT EXISTS (
    SELECT 1
    FROM picks AS x
    WHERE x.player_id = n.player_id
      AND x.game_id = n.game_id
      AND x.submitted_at = n.submitted_at
);
