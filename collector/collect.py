# Collects cricket data from the cricketdata.org API and saves it as JSON files.
import json
import os
import sys
import time
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv

# api key is stored
load_dotenv()
API_KEY = os.getenv("API_KEY")
API_URL = "https://api.cricapi.com/v1"
DATA_FOLDER = "data"

#send a request to the api,returns the status and data.
def call_api(endpoint, params):
    params["apikey"] = API_KEY
    response = requests.get(API_URL + "/" + endpoint, params=params, timeout=30)
    data = response.json()
    data.pop("apikey", None)
    return response.status_code, data

#save api ans into json file 
def save_json(folder, file_name, endpoint, status_code, data):
    now = datetime.now(timezone.utc)
    record = {
        "collected_at": now.isoformat(timespec="seconds"),
        "timestamp": int(now.timestamp() * 1000),
        "endpoint": endpoint,
        "http_status": status_code,
        "response": data,
    }
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, file_name), "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2)


def collect():
    now = datetime.now(timezone.utc)

    # 1. current matches (live scores)
    status_code, data = call_api("currentMatches", {"offset": 0})
    folder = os.path.join(DATA_FOLDER, "live", now.strftime("%Y-%m-%d"))
    save_json(folder, "currentMatches_" + now.strftime("%H-%M-%S") + ".json",
              "currentMatches", status_code, data)

    hits = data.get("info", {}).get("hitsToday", 0)
    print(now.strftime("%H:%M:%S"), "| status:", status_code, data.get("status"), "| API calls today:", hits)
    if data.get("status") != "success":
        print("  API problem:", data.get("reason"))
        return 0, hits

    matches = data.get("data", [])
    live_t20 = 0
    for match in matches:
        if match.get("matchType") == "t20" and match.get("matchStarted") and not match.get("matchEnded"):
            live_t20 += 1
            print("  LIVE:", match["name"], match.get("score"))

    # 2. scorecards of finished matches (2 per run, to save API calls)
    new_scorecards = 0
    for match in matches:
        file_name = match["id"] + ".json"
        if match.get("matchEnded") and not os.path.exists(os.path.join(DATA_FOLDER, "scorecards", file_name)):
            if new_scorecards == 2 or hits >= 95:
                break
            status_code, scorecard = call_api("match_scorecard", {"id": match["id"]})
            hits += 1
            if scorecard.get("status") == "success":
                save_json(os.path.join(DATA_FOLDER, "scorecards"), file_name,
                          "match_scorecard", status_code, scorecard)
                print("  scorecard saved:", match["name"])
            new_scorecards += 1

    return live_t20, hits


if __name__ == "__main__":
    if API_KEY is None:
        print("API_KEY missing: add it to the .env file")
        sys.exit()

    if "--loop" not in sys.argv:
        collect()
    else:
        while True:
            live_t20, hits = collect()
            if hits >= 90:
                print("Stopping: close to the daily limit of 100 calls")
                break
            minutes = 5 if live_t20 > 0 else 15
            print("  next check in", minutes, "minutes\n")
            time.sleep(minutes * 60)
# Run once:python collector/collect.py
# Keep running (hours):  python collector/collect.py --loop