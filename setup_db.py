#SECTION 1: IMPORTS
import sqlite3

#SECTION 2: CONNECTIONS
conn = sqlite3.connect("database/recon_pipeline.db")
cursor = conn.cursor()

#SECTION 3: CREATE TABLES
cursor.execute("""
CREATE TABLE IF NOT EXISTS accounts (
        account_id TEXT, 
        status TEXT,
        client TEXT
        
    )
""")
cursor.execute("DROP TABLE IF EXISTS recon_records")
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

# SECTION 4: INSERT SAMPLE DATA
sample_accounts = [
    ('ACC001', 'active', 'CLIENT_A'),
    ('ACC002', 'closed', 'CLIENT_A'),
    ('ACC003', 'active', 'CLIENT_B'),
    ('ACC004', 'closed', 'CLIENT_B'),
    ('ACC005', 'active', 'CLIENT_A'),
    ('ACC006', 'active', 'CLIENT_C'),
    ('ACC007', 'closed', 'CLIENT_C'),
]

cursor.executemany("""
    INSERT OR IGNORE INTO accounts 
    (account_id, status, client) 
    VALUES (?, ?, ?)
""", sample_accounts)

conn.commit()
conn.close()
print("Database setup complete. ")