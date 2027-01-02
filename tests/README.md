# Test guide

Every test appears twice: **Engineer** is the precise version, **Like I'm five** is the plain one.

Run the 41 Python tests (sections 1-10) from the project root, with `venv` active:

```bash
python -m unittest discover tests
```

The dbt tests (sections 11-15) live in `dbt/models/*.yml` and `dbt/tests/*.sql`, and run separately. From the project root:

```bash
set -a; source .env; set +a
cd dbt
dbt build
```

## Terms

- **Unit test:** calls one piece of code with known input and checks the output.
- **Fixture:** saved input. Most of ours are real API responses in `tests/fixtures/`, so tests need no network, API key, or MotherDuck.
- **Assertion:** the check itself. If it is false, the test fails.
- **Regression:** something that used to work and now doesn't. Catching these is the main reason tests exist.
- **Data test (dbt):** checks the real rows in a table or view, where a unit test checks the logic using made-up rows.
- **Generic test (dbt):** a reusable data test you attach in YAML, such as `unique`, `not_null`, or `relationships`.
- **Singular test (dbt):** a data test written as its own SQL file in `dbt/tests/`. Any row it returns is a failure.
- **Grain:** what one row in a table represents.
- **Pure function:** output depends only on input, with no network or database. Easy to test.

## 1. League weeks (`test_espn.py`, `TestLeagueWeeks`, 7 tests)

### `test_sixteen_weeks`
**Engineer:** `league_weeks()` turns ESPN's calendar into exactly weeks 1-16, with no gaps or duplicates.

**Like I'm five:** Count the weeks. There should be 16, and none should be missing.

### `test_thanksgiving_is_week_13`
**Engineer:** `league_week_for()` maps a known timestamp (Nov 26, 2026, 17:00 UTC) to week 13.

**Like I'm five:** Point to Thanksgiving on the calendar. The code should say "week 13."

### `test_monday_rollover_pacific`
**Engineer:** Boundary test. Sunday 11:59 pm Pacific is still week 13; one minute later is week 14. Week ends are exclusive.

**Like I'm five:** The new week starts exactly at midnight when Sunday becomes Monday. Not a minute early, not a minute late.

### `test_bowl_gap_is_not_a_league_week`
**Engineer:** A date between week 15 and Dec 31 returns `None` rather than the nearest week.

**Like I'm five:** Our league takes a nap in the middle of December. Ask what week it is and the code says "none."

### `test_week_16_window_is_pacific`
**Engineer:** Week 16 covers Dec 31 and Jan 1 in Pacific time. Jan 1 at 11:30 pm PT is already Jan 2 in UTC but must still count; Jan 2 at 12:30 am PT must not.

**Like I'm five:** Clocks differ around the world. We always use the California clock to decide if a game counts.

### `test_weeks_to_pull`
**Engineer:** `weeks_to_pull()` returns the current and next week (13 and 14), only week 16 during the bowl gap, and an empty list after the season.

**Like I'm five:** Get this week's games and next week's too. When the season is over, get nothing.

### `test_week_16_fetches_espn_bowls`
**Engineer:** Week 16's request parameters use `seasontype=3`, ESPN's code for the postseason.

**Like I'm five:** Bowl games are kept in a different drawer. Make sure we open that one.

## 2. Reading ESPN games (`test_espn.py`, `TestParseEvents`, 8 tests)

### `test_placeholder_tbd_teams_are_skipped`
**Engineer:** ESPN gives undecided teams negative ids. Those 7 games are skipped, 3 real games are kept, and no fake team reaches `teams`.

**Like I'm five:** Some games say "we don't know who's playing yet." Skip those until we do.

### `test_game_fields`
**Engineer:** One known game gets the right home id, away id, UTC kickoff, week, and team details. Catches swapped home and away teams.

**Like I'm five:** Pick one game we know well and check that every detail was copied down right.

### `test_unknown_conference_is_other`
**Engineer:** With no conference mapping and no feed division, `division` becomes `'Other'` instead of raising an error.

**Like I'm five:** If we don't know which group a team belongs to, put it in the "other" bin.

### `test_unknown_conference_falls_back_to_feed_division`
**Engineer:** If the conference is unknown but the feed is known, use the feed's division.

**Like I'm five:** No name tag? If you came in on the Division III bus, we guess Division III.

### `test_known_conference_beats_feed_division`
**Engineer:** Precedence test: a mapped conference wins over the feed's division.

**Like I'm five:** If you do have a name tag, we believe it over the bus.

### `test_bowl_week_keeps_only_dec31_jan1_pacific`
**Engineer:** Using real 2025 bowls, keeps exactly 8 games that kicked off Dec 31 or Jan 1 Pacific. A Dec 30, 6 pm PT game is excluded even though its UTC date is Dec 31.

**Like I'm five:** Only New Year's Eve and New Year's Day games get in, by the California clock.

### `test_include_playoff_adds_only_semis_and_final`
**Engineer:** With `include_playoff=True`, the real 2025 bowls gain exactly three games: two semifinals and the title game. Other January bowls stay out.

**Like I'm five:** A special key opens one extra box. Only three games are inside.

### `test_tbd_kickoff_time_stored_as_none`
**Engineer:** When ESPN sets `timeValid` to false, `kickoff_at` is stored as `None`, not ESPN's placeholder time.

**Like I'm five:** If nobody knows the start time, leave it blank. Don't make one up.

## 3. Reading ESPN conferences (`test_espn.py`, `TestConferenceRefs`, 1 test)

### `test_parse_child_group_ids`
**Engineer:** Extracts conference ids (`1`, `151`) from ESPN's reference URLs with a regular expression.

**Like I'm five:** The number we want is hidden inside a long web address. Find it and pull it out.

## 4. Reading rankings (`test_rankings.py`, `TestParseRankings`, 6 tests)

### `test_four_polls_week_13`
**Engineer:** The saved response yields all four polls (`cfp`, `ap`, `usa`, `fcs`), all assigned to week 13.

**Like I'm five:** Four groups of people rank the teams. Make sure we heard from all four.

### `test_cfp_top_25_only`
**Engineer:** The CFP poll has exactly ranks 1-25, each once, with Georgia (id 61) at number 1.

**Like I'm five:** There are 25 spots in line, one team each, and we know who is first.

### `test_ap_others_get_rank_26_plus`
**Engineer:** The AP poll's 12 "others receiving votes" are kept and ranked from 26 up.

**Like I'm five:** Teams that just missed the list still get a place behind it.

### `test_tied_points_share_rank`
**Engineer:** Points of 10, 10, 4 become ranks 26, 26, 28. Same behavior as SQL `RANK()`, not `DENSE_RANK()`.

**Like I'm five:** Two kids tie for first, so both are first. The next kid is third.

### `test_team_division_from_parent_group`
**Engineer:** Division comes from the team's parent group: Georgia is FBS, Dayton is FCS.

**Like I'm five:** Check the family name to learn whether a team is in the big league or the smaller one.

### `test_postseason_poll_skipped`
**Engineer:** A postseason poll produces no rows and one skip reason, so it can't overwrite week 1.

**Like I'm five:** The final list comes after our season. Don't mix it up with the first list.

## 5. Reading the odds feed (`test_odds.py`, `ParseSpreads`, 3 tests)

### `test_spread_is_from_home_teams_perspective`
**Engineer:** `home_spread` carries the home team's sign: Georgia -8.0 (favored), Buffalo +7.5 (underdog).

**Like I'm five:** The number always talks about the home team. Minus means they should win.

### `test_no_line_is_none`
**Engineer:** A game with no bookmaker data gets `None`, which the database stores as `NULL`. It must not become 0, which would mean "evenly matched."

**Like I'm five:** "Nobody guessed" is different from "they guessed zero."

### `test_error_payload_fails_loudly`
**Engineer:** An API error arrives as a dict instead of a list. The parser raises `ValueError` rather than reporting zero games.

**Like I'm five:** If the mail carrier brings a brick instead of a letter, yell. Don't say "no mail today."

## 6. Matching odds to games (`test_odds.py`, `MatchToSchedule`, 4 tests)

These run the real `MATCH_SQL` in a temporary in-memory DuckDB, so they check the SQL itself without touching MotherDuck.

### `test_same_home_team_keeps_sign`
**Engineer:** When both sources agree that Georgia is home, -18.0 stays -18.0.

**Like I'm five:** Everyone agrees who is home, so leave the number alone.

### `test_neutral_site_swap_flips_sign`
**Engineer:** If the Odds API lists BYU as home at +18.0 but ESPN lists Georgia, the stored value is -18.0. A mistake here would silently grade picks backwards.

**Like I'm five:** If two friends stand on opposite sides, one's left is the other's right. Flip it so they match.

### `test_two_watchlist_teams_give_one_row`
**Engineer:** When both teams are on the watchlist, the join matches twice. `DISTINCT` reduces that to one row, with the right sign either way round.

**Like I'm five:** Two of our favorite teams play each other. That's still one game, so count it once.

### `test_no_line_stays_null`
**Engineer:** Flipping the sign of `NULL` still gives `NULL`, so a missing line survives the swap.

**Like I'm five:** Turn an empty box around and it's still empty.

## 7. Loading the schedule (`test_ingest_schedule.py`, 3 classes, 4 tests)

### `test_include_playoff_refuses_prod_and_other_weeks`
**Engineer:** `--include-playoff` exits with an error unless it is used with week 16 and the dev database. Mocks (stand-ins for real functions) prove it stops before any network or database call.

**Like I'm five:** Practice games stay in the practice room. Try to carry them into the real game and the door won't open.

The next two run the real `write()` and `sql/create_tables.sql` in a temporary in-memory DuckDB.

### `test_rerun_adds_new_game_when_old_one_is_referenced`
**Engineer:** Regression test for the Jan 1 foreign key error. Once odds, results, and the slate all point at a game, rerunning the loader still works: the old game is untouched and a new one is added.

**Like I'm five:** Other lists already mention this game. We can still add a new game without upsetting them.

### `test_kickoff_change_on_referenced_game`
**Engineer:** A new kickoff time is saved even when other tables reference the game. Late-pick checks depend on that time.

**Like I'm five:** The game moved to a later time. Fix the clock, even if everyone already wrote the game down.

### `test_rows_survive_and_kickoff_becomes_editable`
**Engineer:** Migration test. Builds the old tables, confirms the kickoff update fails, runs `sql/migrate_drop_schedule_fks.sql`, then checks that every row survived, the update works, and new pick ids continue from the old ones.

**Like I'm five:** Move the toys to a new box. Count them before and after, and make sure none got lost.

## 8. Reading scores (`test_results.py`, `TestParseResults`, 5 tests)

### `test_final_scores`
**Engineer:** All 46 saved 2025 bowls parse as `final`, and one known game has the right scores on the right sides, as integers.

**Like I'm five:** The games are over. Copy down the scores and check one we already know.

### `test_scheduled_games_have_no_score`
**Engineer:** ESPN reports "0" to "0" before kickoff. We store `None`, so an unplayed game can't be graded as a 0-0 tie.

**Like I'm five:** A game that hasn't started has no score. That's different from zero to zero.

### `test_in_progress_is_not_final`
**Engineer:** A live game keeps its current score but is labeled `in_progress`, so grading can leave it out.

**Like I'm five:** You can peek at the score, but nobody wins until the game ends.

### `test_canceled_and_postponed_are_never_final`
**Engineer:** Even if ESPN marks these games completed, their status stays `canceled` or `postponed` and the score is `None`.

**Like I'm five:** If it rained and nobody played, nobody gets points.

### `test_final_without_score_fails_loudly`
**Engineer:** A final game missing a score raises `ValueError` instead of saving a blank result.

**Like I'm five:** If someone says "the game's over" but can't tell you the score, stop and ask.

## 9. Choosing weeks to score (`test_results.py`, `TestWeeksToScore`, 1 test)

### `test_current_and_previous_week`
**Engineer:** Just after the Monday rollover, `weeks_to_score()` returns weeks 13 and 14, so late Sunday finishes aren't missed.

**Like I'm five:** Check last week's games one more time, in case one went past bedtime.

## 10. Saving scores (`test_results.py`, `TestUpsert`, 2 tests)

These run the real SQL in a temporary in-memory DuckDB.

### `test_rerun_updates_the_same_row`
**Engineer:** Idempotency test. A live score becomes a final one in the same row, and running it again changes nothing.

**Like I'm five:** Erase the old score and write the new one. Don't start a second list.

### `test_unknown_game_or_swapped_home_team_is_ignored`
**Engineer:** Rows with an unknown event id, or a home team that disagrees with our schedule, don't match and aren't saved.

**Like I'm five:** If it isn't one of our games, or the teams are on the wrong sides, don't write it down.

## 11. Grading games (`dbt/models/grading.yml`, 1 unit test and 2 data tests)

### `grading_covers_pushes_and_missing_lines` (unit test)
**Engineer:** Eight mock games run through the `grading` model, and it must return exactly seven, leaving out the one in progress:

1. Georgia -8.0 wins 34-17 and covers.
2. Indiana -14.0 wins 31-21, but UCLA covers. Winning and covering are separate facts.
3. A 7-point favorite wins by exactly 7. That is a push, so `covering_team_id` is `NULL`.
4. No line, so the game is straight up and the winner is also the covering team.
5. A game in progress is left out.
6. A tie with no line is a push, and `winning_team_id` is `NULL` too.
7. A canceled game is kept, but its winner, cover, and push are all `NULL`, so nobody scores.
8. A home underdog at +3.5 loses but still covers. This checks that a positive spread is added.

**Like I'm five:** The big kid gives the little kid a head start. Winning the race isn't enough; the big kid has to win by more than the head start. If it's exactly even, nobody gets the prize.

### `unique` and `not_null` on `game_id` (data tests)
**Engineer:** Grain test. Each slate game appears at most once and always has an id, so a bad join can't count a point twice.

**Like I'm five:** Every game gets one line on the score sheet, and every line has a name on it.

## 12. Labeling picks (`dbt/models/pick_history.yml`, 1 unit test and 2 data tests)

### `pick_history_labels_counted_replaced_and_late` (unit test)
**Engineer:** Five mock submissions from three players for one game. Player 1's on-time pick counts and a change after kickoff is `late`. Player 2's first pick is `replaced` by an on-time change. Player 3's only pick is `late`, so nothing counts for that player.

**Like I'm five:** Your last answer before the whistle is the one we keep. Answers after the whistle go in the "too late" pile, but we still save them.

### `unique` and `not_null` on `pick_id` (data tests)
**Engineer:** Grain test: one row per submission. Catches a join that duplicates picks.

**Like I'm five:** Every answer sheet is in the pile once. No photocopies.

## 13. Scoring players (`dbt/models/player_scores.yml` and `dbt/tests/`, 1 unit test and 1 data test)

### `player_scores_awards_points_for_counted_picks` (unit test)
**Engineer:** A counted pick on the covering team earns 1 point and a counted pick on the other team earns 0. A push (`covering_team_id` is `NULL`) earns 0, not `NULL`. A late pick produces no row.

**Like I'm five:** Right answer, one point. Wrong answer or a tie, zero. Too late, you aren't on the list.

### `player_scores_one_row_per_player_game` (singular data test)
**Engineer:** Grain test on two columns together. `player_id` repeats across games and `game_id` repeats across players, so only the pair must be unique. Returns any pair that appears more than once.

**Like I'm five:** Each kid gets one score per game. Nobody gets scored twice for the same game.

## 14. Ranking players (`dbt/models/leaderboard.yml`, 1 unit test and 2 data tests)

### `leaderboard_ranks_players_and_breaks_ties` (unit test)
**Engineer:** Five mock players. Tiebreaker points stay out of `standings_points`, so Ann (2 standings, 0 tiebreaker) outranks Bob (1 and 1). Bob beats Cat on the tiebreaker. Cat and Dan are level on both, so they share rank 3. Eve has no picks but still appears with zeros, and ranks 5, because `RANK()` skips a number after a tie.

**Like I'm five:** Line up by points. If two kids match, peek at their bonus stickers. If those match too, they share a spot. Kids who didn't play still get to stand in line.

### `unique` and `not_null` on `player_id` (data tests)
**Engineer:** Grain test: one row per player, so a bad join can't list someone twice.

**Like I'm five:** Everyone is on the scoreboard once.

## 15. Links between raw tables (`dbt/models/sources.yml`, 3 data tests)

### `relationships` on `schedule_id` in `weekly_games`, `results`, and `odds`
**Engineer:** Every `schedule_id` must exist in `schedule`. These replace foreign keys, which stopped DuckDB from updating kickoff times. They catch a bad link when the tests run; they don't block it when it is written.

**Like I'm five:** If a note says "see game 246," check that there really is a game 246.

## Not tested yet

- Live calls to ESPN, The Odds API, and MotherDuck.
- The write steps in `ingest_rankings.py` and `ingest_odds.py`, and the seed files in `sql/`.
- Game selection and the pick form, which aren't built yet.
