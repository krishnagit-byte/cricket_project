# Runs the whole pipeline: load JSON -> make tables -> clean -> save to database.
#
#   python run_pipeline.py

import pandas as pd

from pipeline.load_data import load_all
from pipeline.parse_data import parse_live, parse_scorecards
from pipeline.clean_data import (clean_matches, clean_snapshots, make_innings,
                                 clean_players, cleaning_log)
from pipeline.save_to_db import save_tables

print("1. Loading JSON files")
live_files, scorecard_files = load_all("data")

print("2. Making tables")
live_matches, snapshots = parse_live(live_files)
sc_matches, sc_innings, batting, bowling = parse_scorecards(scorecard_files)

print("3. Cleaning")
matches = clean_matches(pd.concat([live_matches, sc_matches]))
snapshots = clean_snapshots(snapshots, matches)
innings = make_innings(sc_innings, snapshots, matches)
batting = clean_players(batting, "batter", "batting", matches)
bowling = clean_players(bowling, "bowler", "bowling", matches)
log_table = pd.DataFrame(cleaning_log)
print(log_table.to_string(index=False))

print("4. Checking")
assert matches["match_id"].is_unique, "duplicate matches"
assert not innings.duplicated(["match_id", "innings_no"]).any(), "duplicate innings"
assert innings["wickets"].between(0, 10).all(), "impossible wickets"
assert snapshots["match_id"].isin(matches["match_id"]).all(), "snapshot without a match"
print("All checks passed")

print("5. Saving")
save_tables({
    "matches": matches,
    "innings": innings,
    "live_snapshots": snapshots,
    "batting": batting,
    "bowling": bowling,
    "cleaning_log": log_table,
})
