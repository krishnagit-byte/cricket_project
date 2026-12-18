# Step 1: read all the JSON files saved by the collector.

import glob
import json


def read_json_files(pattern):
    records = []
    for path in sorted(glob.glob(pattern)):
        with open(path, encoding="utf-8") as f:
            record = json.load(f)
        # keep only successful API calls
        if record["response"].get("status") == "success":
            records.append(record)
    return records


def load_all(data_folder="data"):
    live = read_json_files(data_folder + "/live/*/*.json")
    scorecards = read_json_files(data_folder + "/scorecards/*.json")
    print("Live files:", len(live), "| Scorecard files:", len(scorecards))
    return live, scorecards
