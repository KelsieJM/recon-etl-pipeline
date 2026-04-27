A pre-load validation tool used to detect and remove closed accounts in DCA (Debt Collection Agencies) reconciliation files before they get sent to load. It also checks what recon files are in and whether they are duplications.

## The problem

The purpose of this pipeline, at its most basic level, is to load reconciliation data into the database so we have an up to date view on what accounts the DCAs are working on for each client. Only live accounts can be in this file type, no closed accounts. However, sometimes closed accounts are included, which prevents them being loaded in a timely manner as they either have to go back to the DCA or to our analytics team for investigation.

It has three scenarios: it checks to see if there is any file to run, if not, it throws up a warning message e.g. 'no recon file detected: recon not ran', and then exits. 2: it detects to see if there is more than 1 reconciliation file detected and again, throws up an appropriate error message and exits. 3: the correct recon file is loaded into the database.

It then validates the data inside the file by comparing it to what's in the run log. If that file name has already been processed, it throws an appropriate error message e.g. 'this file has already been processed: exiting.'

Depending on what's in the file and the database, it can produce an amended reconciliation file if the original contains closed account(s), along with a closed_account_report.csv to let the operator know what accounts were in that file that were closed. If all rows were removed, no amended recon file is created, just a closed account report. If the data is correct, it will go to autoload and the appropriate data gets sent into the database and any duplicates get rejected by being compared to the unique constraint: account_id and source_file.

The recon file is then moved to the processed folder. A file summary is created detailing the name of the closed account report, how many rows removed and the total in it. It will detail the amount of clean rows in the amended recon file and amount of accounts removed. A log file is made containing timestamps, filenames, total_rows, removed_rows, clean_rows, status and duration in seconds.

## How to run it

```bash
python setup_db.py  # first time only
python main.py
```

## Project structure
```
drop_zone/        # place incoming recon files here
processed/        # files are archived here after processing
reports/          # amended recon files and closed account reports
database/         # SQLite database
run_log.csv       # logs of every pipeline run
main.py           # main pipeline
setup_db.py       # database setup and sample data seeding
```


## Tech used

Python 3, SQLite — standard library only (csv, os, glob, shutil, sqlite3, datetime)
