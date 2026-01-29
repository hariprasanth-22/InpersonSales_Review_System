"""
Database migration for multi-client support
Run once: python scripts/migration/001_multiclient.py
"""

import sqlite3
from pathlib import Path

def migrate():
    db_file = Path("deal_reviews.db")
    
    if not db_file.exists():
        print("❌ Database not found!")
        return
    
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    print("🔄 Starting migration...")
    
    # Backup existing data
    try:
        cursor.execute("CREATE TABLE IF NOT EXISTS _backup_reviews_20250122 AS SELECT * FROM reviews")
        print("✓ Backup created")
    except:
        print("⚠ Backup already exists")
    
    # Add new columns to reviews table
    new_columns = [
        ("client_id", "TEXT DEFAULT 'empire'"),
        ("rubric_version", "TEXT"),
        ("materials_json", "TEXT"),
        ("rubric_path", "TEXT")
    ]
    
    for col_name, col_type in new_columns:
        try:
            cursor.execute(f"ALTER TABLE reviews ADD COLUMN {col_name} {col_type}")
            print(f"✓ Added column: {col_name}")
        except sqlite3.OperationalError as e:
            if "duplicate" in str(e).lower():
                print(f"⚠ Column {col_name} already exists")
            else:
                raise
    
    # Create clients registry table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            client_id TEXT PRIMARY KEY,
            client_name TEXT NOT NULL,
            rubric_path TEXT NOT NULL,
            active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    print("✓ Created clients table")
    
    # Insert Empire as default client
    cursor.execute("""
        INSERT OR IGNORE INTO clients (client_id, client_name, rubric_path, active)
        VALUES ('empire', 'Empire Real Estate', 'api/rubrics/clients/empire_rubric_v2.yaml', 1)
    """)
    print("✓ Registered Empire client")
    
    # Create scoring logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scoring_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            review_id INTEGER,
            client_id TEXT,
            stage TEXT,
            status TEXT,
            details TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (review_id) REFERENCES reviews(id)
        )
    """)
    print("✓ Created scoring_logs table")
    
    conn.commit()
    conn.close()
    
    print("\n✅ Migration completed successfully!")
    print("📊 Verify with: sqlite3 deal_reviews.db 'SELECT * FROM clients;'")

if __name__ == "__main__":
    migrate()
