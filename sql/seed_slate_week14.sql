-- Week 14 TEST slate for pickem_dev: 8 spread games plus one DIII tiebreaker. Idempotent.
-- Load schedule and results for week 14 first.
-- Spreads are BetMGM lines pulled Dec 5, 2026 00:41 UTC, before all 8 kickoffs.
-- Liberty and Georgia Southern are left out: they had kicked off, so their lines were live odds.

-- Each spread belongs to the named team; the CASE flips it if ESPN lists that team as away.
INSERT INTO weekly_games (week_id, schedule_id, slot_number, selection_reason, score_type, home_spread)
SELECT s.week_id
  , s.schedule_id
  , l.slot_number
  , 'test_seed'
  , 'standings'
  , CASE WHEN t.team_id = s.home_team_id THEN l.team_spread ELSE -l.team_spread END
FROM (
    VALUES
        (1, 'Georgia', -8.0)
      , (2, 'Indiana', -14.0)
      , (3, 'Utah', -1.0)
      , (4, 'Wake Forest', 3.0)
      , (5, 'Boise State', -17.0)
      , (6, 'New Mexico', -9.5)
      , (7, 'Buffalo', 7.5)
      , (8, 'UTSA', -4.5)
) AS l (slot_number, team_name, team_spread)
JOIN teams AS t
  ON t.team_name = l.team_name
JOIN schedule AS s
  ON t.team_id IN (s.home_team_id, s.away_team_id)
 AND s.week_id = 14
ON CONFLICT DO NOTHING;

-- Slot 12: first finished DIII game of the week, straight up. Adds nothing if there are none.
INSERT INTO weekly_games (week_id, schedule_id, slot_number, selection_reason, score_type, home_spread)
SELECT s.week_id
  , s.schedule_id
  , 12
  , 'test_seed'
  , 'tiebreaker'
  , NULL
FROM schedule AS s
JOIN teams AS h
  ON h.team_id = s.home_team_id
 AND h.division = 'DIII'
JOIN teams AS a
  ON a.team_id = s.away_team_id
 AND a.division = 'DIII'
JOIN results AS r
  ON r.schedule_id = s.schedule_id
 AND r.game_status = 'final'
WHERE s.week_id = 14
ORDER BY s.schedule_id
LIMIT 1
ON CONFLICT DO NOTHING;
