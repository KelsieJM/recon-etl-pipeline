# Incoming recon file — ingestion
# Grab the account IDs — part of validation setup
# Query SQL for closed accounts — validation
# Remove closed ones — transformation
# Keep clean ones, insert into DB — loading
# Archive the recon file — archive
# Produce amended file and report — output
# Tell operator what happened — summary

#SECTION 1: IMPORTS
import csv
import os
import time
from datetime import datetime
from pathlib import Path
import glob
import sqlite3
import shutil

#SECTION 2: CONFIGURATION
# CLOSED_ACCOUNTS = queried from DB in Section 4
CLOSED_ACCOUNT_REPORT = "reports/closed_account_report.csv"
LOG_FILE = "run_log.csv"
DROP_ZONE = "drop_zone"
RECON_FILE_PATTERN = "recon_file_*.csv"

#SECTION 3: INGESTION — watch drop_zone, detect file arrival, pick it up
# if empty, watchdog safety net, log warning, exit
# if more than one, ambiguous, alert operator, exit
# if one, happy > proceed! :D
files = glob.glob(os.path.join(DROP_ZONE, RECON_FILE_PATTERN))

if not files:
    print("WARNING: No reconciliation file detected. ")
    print("Validation could not be run. ")
    exit(1)

elif len(files) > 1:
    print("WARNING: More than 1 reconciliation file detected. ")
    print("Validation could not be run. ")
    exit(1)

else:
    recon_file = files[0]
    base_name = os.path.basename(recon_file)
    amended_name = base_name.replace(".csv", "_amended.csv")
    RECON_FILE_AMENDED = os.path.join("reports", amended_name)

# SECTION 3.5: INTIALISATION
run_start = time.time()
run_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

removed_rows = []
clean_rows = []
total_rows = 0

conn = sqlite3.connect("database/recon_pipeline.db")
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS recon_records (
    account_id TEXT,
    agency TEXT,
    client TEXT,
    loaded_at TEXT,
    source_file TEXT,
    UNIQUE (account_id, source_file)
)
""")

#SECTION 4: VALIDATION - check closed accounts against DB, remove if found. duplicate file check also - compare file name to whats in run log
if os.path.exists(LOG_FILE):
    with open(LOG_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        processed_files = [row["filename"] for row in reader]
        if recon_file in processed_files:
            print(f"WARNING: {recon_file} has already been processed. Exiting.")
            conn.close()
            exit(1)

cursor.execute("SELECT account_id FROM accounts WHERE status = 'closed'") #sneds query to DB
# returns a list of tuples, each containing one row
closed_accounts = set(row[0] for row in cursor.fetchall()) #grabs the the account id and puts them in a set

#SECTION 5: TRANSFORMATION — produce amended file and closed account report
with open(recon_file, newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    recon_fieldnames = reader.fieldnames
    for row in reader:
        total_rows +=1
        if row["account_id"] in closed_accounts:
            removed_rows.append(row)
        else:
            clean_rows.append(row)

#SECTION 6: OUTPUT FILES
# produce amended recon file and closed accounts report
file_empty = len(clean_rows) == 0
rows_removed = len(removed_rows) > 0
file_clean = len(removed_rows) == 0

#SECTION 7: LOAD 
try:
    cursor.executemany("""
        INSERT INTO recon_records
        (account_id, agency, client, loaded_at, source_file)           
        VALUES (?, ?, ?, ?, ?)
    """, [
        (row["account_id"], row["agency"], row["client"], 
         run_timestamp, recon_file)
        for row in clean_rows
    ])
    conn.commit()
    conn.close()
    print(f"Loaded {len(clean_rows)} clean rows into recon_records.")
except sqlite3.Error as e:
    print(f"ERROR: Database operation failed: {e}")
    conn.close()
    exit(1)


if rows_removed:
     with open (RECON_FILE_AMENDED, "w", newline="", encoding="utf-8") as file:
          writer = csv.DictWriter(file, fieldnames=recon_fieldnames)
          writer.writeheader()
          writer.writerows(clean_rows)

     with open (CLOSED_ACCOUNT_REPORT, "w", newline="", encoding="utf-8") as file:
         writer = csv.DictWriter(file, fieldnames=recon_fieldnames)
         writer.writeheader()
         writer.writerows(removed_rows)
     print(f"NOTICE: The {recon_file} contained closed accounts. An amended file has been produced {(RECON_FILE_AMENDED)} and sent to autoload. ") 
     print(f"A list of closed accounts has been created: {CLOSED_ACCOUNT_REPORT}. ")
     
elif file_empty:
    with open (CLOSED_ACCOUNT_REPORT, "w", newline="", encoding="utf-8") as file:
               writer = csv.DictWriter (file, fieldnames=recon_fieldnames)
               writer.writeheader()
               writer.writerows(removed_rows)
    print(f"WARNING: All rows were removed. {RECON_FILE_AMENDED} has not been created. ")
    print(f"All acounts in the {recon_file} were closed. Please see {CLOSED_ACCOUNT_REPORT}. ")
    print("Do not trigger autoload. ")

else:
     print(f"{recon_file} has been sent to autoload. ")      

#SECTION 8: ARCHIVE
# move file from drop_zone to processed/
shutil.move(recon_file, "processed/")
print(f"Archived: {recon_file} moved to processed/")

#SECTION 9: SUMMARY & RUN LOG
run_duration = round(time.time() - run_start, 2)

print("----- FILE  SUMMARY -----")
print(f"Total rows in file: {total_rows}")
print(f"Total rows removed: {len(removed_rows)}")
if not file_empty:
    print(f"Total rows in the {RECON_FILE_AMENDED}: {len(clean_rows)}")
print(f"Accounts removed: {len(removed_rows)}")
print(f"Removal report: {CLOSED_ACCOUNT_REPORT}")

log_exists = os.path.exists(LOG_FILE)

with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
    fieldnames = ["timestamp", "filename", "total_rows", 
              "removed_rows", "clean_rows", "status", "duration_seconds"]
    writer = csv.DictWriter(f, fieldnames=fieldnames)

    if not log_exists:
        writer.writeheader()

    writer.writerow({
        "timestamp": run_timestamp,
        "filename": recon_file,
        "total_rows": total_rows,
        "removed_rows": len(removed_rows),
        "clean_rows": len(clean_rows),
        "status": "FILE_EMPTY" if file_empty else "ROWS_REMOVED" if rows_removed else "FILE_CLEAN",
        "duration_seconds": run_duration
    })