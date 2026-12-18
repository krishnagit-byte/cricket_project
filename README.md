## Results

- 13 live JSON files and 24 scorecards collected from the API
- All quality checks passed
- Database: 25 matches, 50 innings, 50 live snapshots, 432 batting rows, 293 bowling rows
- T20 was live during collection, so the live score timeline only contains final scores

 cricketdata.org API
         │  every 5-15 minutes
         ▼
 collector/collect.py ──► data/live/<date>/currentMatches_<time>.json
                      └─► data/scorecards/<match_id>.json
                                   │
                                   ▼
 run_pipeline.py
   1. load_data.py     read all JSON files
   2. parse_data.py    turn JSON into tables
   3. clean_data.py    fix problems, log every change
   4. checks           stop if the data is not valid
   5. save_to_db.py ──► database/cricket.db  +  exports/*.csv
                                   │
                                   ▼
 notebooks/explore_data.ipynb      SQL queries and charts




#

# Cricket Data Pipeline

In this project I collect live cricket data from the cricketdata.org API, save it as JSON files with the time it was collected, clean it, and store it in a SQLite database.

## How it works

1. **Collect** – `collector/collect.py` calls the API (`currentMatches`) every 5–15 minutes and saves each response as a JSON file in `data/live/`. For finished matches it also saves the scorecard in `data/scorecards/`.
2. **Load and parse** – `load_data.py` reads the JSON files and `parse_data.py` turns them into tables.
3. **Clean** – `clean_data.py` removes duplicates, fixes team names and converts overs to balls. Every step is saved in a cleaning log.
4. **Check** – before saving, the pipeline checks there are no duplicate matches or innings and no impossible values.
5. **Store** – `save_to_db.py` saves the tables in `database/cricket.db` and as CSV files in `exports/`.
6. **Explore** – `notebooks/explore_data.ipynb` shows the data with SQL queries and charts.

## Cleaning problems I found

- The same matches were in every file, so I kept one row per match.
- The same scores were saved again when nothing changed, so I kept only the first one.
- Some innings labels were messy, like `bahrain Inning 1` or `Bhutan,Bahrain Inning 1`. I matched them to the real team names.
- Overs like 12.3 were converted to balls (75).

## Database tables

`matches`, `innings`, `live_snapshots`, `batting`, `bowling`, `cleaning_log`

## How to run

```bash
pip install -r requirements.txt
python collector/collect.py --loop
python run_pipeline.py
```

Put your API key in a `.env` file: `API_KEY=your-key`

## Results

From 13 live files and 24 scorecards, the database has 25 matches, 50 innings, 432 batting rows and 293 bowling rows. The cleaning removed 324 duplicate match rows and 600 repeated scores. All checks passed.

## Limitations

- The free API only allows 100 calls a day.
- No ball-by-ball data on the free plan.
- No T20 was live while I was collecting, so there is no live score timeline yet.