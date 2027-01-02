-- One-time migration (Jan 1, 2027): rebuild the tables that had a foreign key to schedule, without it.
-- DuckDB can't drop a constraint in place, so each table is copied, dropped, recreated, and refilled.
-- picks is rebuilt too, because it references weekly_games.
-- If this stops partway, don't re-run it: the rows are safe in the backup_* tables. A re-run fails
-- at the first CREATE TABLE on purpose, so it can't overwrite them.

-- 1. Copy
CREATE TABLE backup_odds AS SELECT * FROM odds;
CREATE TABLE backup_results AS SELECT * FROM results;
CREATE TABLE backup_weekly_games AS SELECT * FROM weekly_games;
CREATE TABLE backup_picks AS SELECT * FROM picks;

-- 2. Drop, children before parents
DROP TABLE picks;
DROP TABLE weekly_games;
DROP TABLE results;
DROP TABLE odds;

-- 3. Recreate without the key to schedule
CREATE TABLE odds (
    schedule_id INTEGER NOT NULL,
    bookmaker   VARCHAR NOT NULL,
    home_spread DECIMAL(4,1),
    fetched_at  TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (schedule_id, bookmaker, fetched_at)
);

CREATE TABLE results (
    schedule_id INTEGER PRIMARY KEY,
    home_score  INTEGER,
    away_score  INTEGER,
    game_status VARCHAR NOT NULL DEFAULT 'scheduled'
);

CREATE TABLE weekly_games (
    game_id          INTEGER PRIMARY KEY DEFAULT nextval('seq_weekly_games'),
    week_id          INTEGER NOT NULL REFERENCES weeks (week_id),
    schedule_id      INTEGER NOT NULL UNIQUE,
    slot_number      INTEGER NOT NULL CHECK (slot_number BETWEEN 1 AND 12),
    selection_reason VARCHAR,
    score_type       VARCHAR NOT NULL CHECK (score_type IN ('standings', 'tiebreaker')),
    home_spread      DECIMAL(4,1),
    status           VARCHAR NOT NULL DEFAULT 'pending',
    UNIQUE (week_id, slot_number)
);

CREATE TABLE picks (
    pick_id        INTEGER PRIMARY KEY DEFAULT nextval('seq_picks'),
    player_id      INTEGER NOT NULL REFERENCES players (player_id),
    game_id        INTEGER NOT NULL REFERENCES weekly_games (game_id),
    picked_team_id INTEGER NOT NULL REFERENCES teams (team_id),
    submitted_at   TIMESTAMPTZ NOT NULL DEFAULT current_timestamp
);

-- 4. Refill, parents before children. Ids are kept as they were.
INSERT INTO odds SELECT * FROM backup_odds;
INSERT INTO results SELECT * FROM backup_results;
INSERT INTO weekly_games SELECT * FROM backup_weekly_games;
INSERT INTO picks SELECT * FROM backup_picks;
