# Step 4: save the clean tables in a SQLite database (and as CSV files).

import os
import sqlite3

# columns that make each row unique: the database refuses duplicates
UNIQUE_KEYS = {
    "matches": "match_id",
    "innings": "match_id, innings_no",
    "live_snapshots": "match_id, innings_no, runs, wickets, overs",
    "batting": "match_id, innings_no, batter",
    "bowling": "match_id, innings_no, bowler",
}


def save_tables(tables, db_path="database/cricket.db", csv_folder="exports"):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    os.makedirs(csv_folder, exist_ok=True)

    connection = sqlite3.connect(db_path)
    for name, table in tables.items():
        table.to_sql(name, connection, if_exists="replace", index=False)
        if name in UNIQUE_KEYS:
            connection.execute(f"CREATE UNIQUE INDEX idx_{name} ON {name} ({UNIQUE_KEYS[name]})")
        table.to_csv(os.path.join(csv_folder, name + ".csv"), index=False)
        print(f"  {name}: {len(table)} rows")
    connection.commit()
    connection.close()
    print("Saved to", db_path)
