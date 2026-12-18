# Step 3: clean the tables. Every step is written to cleaning_log.

import pandas as pd

cleaning_log = []
MAX_OVERS = {"t20": 20, "odi": 50}


def log(table, step, before, after):
    cleaning_log.append({"table": table, "step": step, "rows_before": before,
                         "rows_after": after, "rows_removed": before - after})


def tidy_text(column):
    # remove spaces at the start/end and double spaces in the middle
    return column.astype("string").str.strip().str.replace(r"\s+", " ", regex=True)


def overs_to_balls(overs):
    # 12.3 overs = 12 * 6 + 3 = 75 balls. Something like 12.7 is impossible -> None
    if pd.isna(overs):
        return None
    full_overs = int(overs)
    extra_balls = round((overs - full_overs) * 10)
    if extra_balls > 5:
        return None
    return full_overs * 6 + extra_balls


def official_name(name, team1, team2):
    # 'bahrain' -> 'Bahrain' (use the spelling from the match's team list)
    for team in [team1, team2]:
        if pd.notna(name) and pd.notna(team) and str(name).lower() == str(team).lower():
            return team
    return name


def clean_matches(matches):
    before = len(matches)
    matches = matches.dropna(subset=["match_id"])
    log("matches", "remove rows without match_id", before, len(matches))

    for col in ["match_name", "venue", "team1", "team2", "toss_winner", "winner", "status"]:
        matches[col] = tidy_text(matches[col])
    matches["match_type"] = matches["match_type"].str.lower()
    matches["toss_decision"] = matches["toss_decision"].str.lower()

    # every file repeats the same matches: keep one row per match with the latest information
    before = len(matches)
    matches = matches.sort_values("collected_at").groupby("match_id").last().reset_index()
    log("matches", "one row per match", before, len(matches))

    matches["toss_winner"] = matches.apply(lambda r: official_name(r["toss_winner"], r["team1"], r["team2"]), axis=1)
    matches["winner"] = matches.apply(lambda r: official_name(r["winner"], r["team1"], r["team2"]), axis=1)
    return matches


def add_batting_team(table, matches):
    # The API labels are messy: 'bahrain Inning 1', 'Bhutan,Bahrain Inning 1'.
    # 1) match the label to one of the two teams
    # 2) if that fails in the 2nd innings, it's the team that did NOT bat first
    teams = matches.set_index("match_id")[["team1", "team2"]]
    batting_team = []
    for _, row in table.iterrows():
        name = str(row["innings_label"]).lower().split(" inning")[0].strip()
        team1, team2 = teams.loc[row["match_id"]] if row["match_id"] in teams.index else (None, None)
        if pd.notna(team1) and name == str(team1).lower():
            batting_team.append(team1)
        elif pd.notna(team2) and name == str(team2).lower():
            batting_team.append(team2)
        else:
            batting_team.append(None)
    table["batting_team"] = batting_team

    first = table[table["innings_no"] == 1].dropna(subset=["batting_team"])
    first = first.drop_duplicates("match_id").set_index("match_id")["batting_team"]
    for i, row in table.iterrows():
        if pd.isna(row["batting_team"]) and row["innings_no"] == 2 and row["match_id"] in first.index:
            team1, team2 = teams.loc[row["match_id"]]
            table.at[i, "batting_team"] = team2 if first[row["match_id"]] == team1 else team1
    return table


def clean_snapshots(snapshots, matches):
    for col in ["runs", "wickets", "overs"]:
        snapshots[col] = pd.to_numeric(snapshots[col], errors="coerce")

    before = len(snapshots)
    snapshots = snapshots.dropna(subset=["runs", "wickets", "overs"])
    log("live_snapshots", "remove rows with missing score", before, len(snapshots))

    snapshots["balls"] = snapshots["overs"].apply(overs_to_balls)
    snapshots = snapshots.merge(matches[["match_id", "match_type"]], on="match_id")
    max_balls = snapshots["match_type"].map(MAX_OVERS).fillna(1000) * 6
    before = len(snapshots)
    valid = (snapshots["balls"].notna() & (snapshots["runs"] >= 0)
             & (snapshots["wickets"] <= 10) & (snapshots["balls"] <= max_balls))
    snapshots = snapshots[valid].drop(columns="match_type")
    log("live_snapshots", "remove impossible scores", before, len(snapshots))

    # the score is saved again even when nothing changed: keep the first time only
    before = len(snapshots)
    snapshots = snapshots.sort_values("collected_at")
    snapshots = snapshots.drop_duplicates(["match_id", "innings_no", "runs", "wickets", "overs"])
    log("live_snapshots", "remove repeated scores", before, len(snapshots))

    snapshots = add_batting_team(snapshots.reset_index(drop=True), matches)
    return snapshots


def make_innings(scorecard_innings, snapshots, matches):
    # final score of each innings: from the scorecard, or the last snapshot of a finished innings
    finished = snapshots[snapshots["innings_finished"] == True]
    last_snapshot = finished.sort_values("collected_at").groupby(["match_id", "innings_no"]).last().reset_index()
    last_snapshot = last_snapshot[["match_id", "innings_no", "innings_label", "runs", "wickets", "overs"]]

    scorecard_innings["source"] = "scorecard"
    last_snapshot["source"] = "live snapshot"
    innings = pd.concat([scorecard_innings, last_snapshot])

    before = len(innings)
    innings = innings.drop_duplicates(["match_id", "innings_no"])  # scorecard comes first, so it wins
    log("innings", "one row per innings", before, len(innings))

    for col in ["runs", "wickets", "overs"]:
        innings[col] = pd.to_numeric(innings[col], errors="coerce")
    innings["balls"] = innings["overs"].apply(overs_to_balls)
    before = len(innings)
    innings = innings.dropna(subset=["runs", "wickets", "balls"])
    log("innings", "remove impossible innings", before, len(innings))

    innings = add_batting_team(innings.reset_index(drop=True), matches)
    innings["all_out"] = innings["wickets"] == 10
    return innings


def clean_players(table, name_col, table_name, matches):
    if table.empty:
        return table
    table[name_col] = tidy_text(table[name_col])
    for col in table.columns:
        if col not in ["match_id", "innings_no", "innings_label", name_col, "dismissal"]:
            table[col] = pd.to_numeric(table[col], errors="coerce")

    before = len(table)
    table = table.dropna(subset=[name_col])
    table = table.drop_duplicates(["match_id", "innings_no", name_col])
    log(table_name, "remove empty and duplicate players", before, len(table))
    return add_batting_team(table.reset_index(drop=True), matches)
