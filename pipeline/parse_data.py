# Step 2: turn the JSON into tables (pandas DataFrames).

import pandas as pd


def match_info(match, collected_at):
    teams = match.get("teams", []) + [None, None]
    return {
        "match_id": match.get("id"),
        "match_name": match.get("name"),
        "match_type": match.get("matchType"),
        "match_date": match.get("date"),
        "venue": match.get("venue"),
        "team1": teams[0],
        "team2": teams[1],
        "toss_winner": match.get("tossWinner"),
        "toss_decision": match.get("tossChoice"),
        "winner": match.get("matchWinner"),
        "status": match.get("status"),
        "match_ended": match.get("matchEnded"),
        "collected_at": collected_at,
    }


def parse_live(live_files):
    matches = []
    snapshots = []
    for record in live_files:
        for match in record["response"]["data"]:
            matches.append(match_info(match, record["collected_at"]))
            scores = match.get("score", [])
            for i, score in enumerate(scores):
                snapshots.append({
                    "match_id": match["id"],
                    "collected_at": record["collected_at"],
                    "innings_no": i + 1,
                    "innings_label": score.get("inning"),
                    "runs": score.get("r"),
                    "wickets": score.get("w"),
                    "overs": score.get("o"),
                    # finished if the next innings has started or the match is over
                    "innings_finished": i + 1 < len(scores) or match.get("matchEnded", False),
                })
    return pd.DataFrame(matches), pd.DataFrame(snapshots)


def parse_scorecards(scorecard_files):
    matches = []
    innings = []
    batting = []
    bowling = []
    for record in scorecard_files:
        match = record["response"]["data"]
        match_id = match["id"]
        matches.append(match_info(match, record["collected_at"]))

        for i, score in enumerate(match.get("score", [])):
            innings.append({
                "match_id": match_id,
                "innings_no": i + 1,
                "innings_label": score.get("inning"),
                "runs": score.get("r"),
                "wickets": score.get("w"),
                "overs": score.get("o"),
            })

        for i, card in enumerate(match.get("scorecard", [])):
            for b in card.get("batting", []):
                batting.append({
                    "match_id": match_id,
                    "innings_no": i + 1,
                    "innings_label": card.get("inning"),
                    "batter": b.get("batsman", {}).get("name"),
                    "dismissal": b.get("dismissal-text"),
                    "runs": b.get("r"),
                    "balls": b.get("b"),
                    "fours": b.get("4s"),
                    "sixes": b.get("6s"),
                    "strike_rate": b.get("sr"),
                })
            for b in card.get("bowling", []):
                bowling.append({
                    "match_id": match_id,
                    "innings_no": i + 1,
                    "innings_label": card.get("inning"),
                    "bowler": b.get("bowler", {}).get("name"),
                    "overs": b.get("o"),
                    "maidens": b.get("m"),
                    "runs": b.get("r"),
                    "wickets": b.get("w"),
                    "economy": b.get("eco"),
                })

    return pd.DataFrame(matches), pd.DataFrame(innings), pd.DataFrame(batting), pd.DataFrame(bowling)
