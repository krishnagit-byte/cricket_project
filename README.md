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




 read me
 