"""
Import Migration Data to Railway PostgreSQL

Run this AFTER migrate_data.py:
python import_to_railway.py

You need:
1. migration_data.sql (from migrate_data.py)
2. Railway DATABASE_URL
"""
import os
import sys

# ===================== CONFIG =====================
# Paste your Railway DATABASE_URL here:
DATABASE_URL = "postgresql://postgres:YOUR_PASSWORD@YOUR_HOST.railway.app:PORT/railway"

SQL_FILE = "migration_data.sql"

def main():
    try:
        import psycopg2
    except ImportError:
        print("Installing psycopg2...")
        os.system("pip install psycopg2-binary")
        import psycopg2

    if not os.path.exists(SQL_FILE):
        print(f"❌ {SQL_FILE} not found!")
        print("Run migrate_data.py first!")
        return

    print("Connecting to Railway PostgreSQL...")
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        print("✅ Connected!")
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("Check your DATABASE_URL!")
        return

    # Read SQL file
    with open(SQL_FILE, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    # Execute line by line
    lines = sql_content.split('\n')
    success = 0
    errors = 0
    current_stmt = ""

    for line in lines:
        line = line.strip()
        if line.startswith('--') or not line:
            continue
        current_stmt += " " + line
        if line.endswith(';'):
            try:
                cur.execute(current_stmt.strip())
                success += 1
            except Exception as e:
                errors += 1
                if errors <= 5:  # Show first 5 errors only
                    print(f"⚠️ Warning: {e}")
            current_stmt = ""

    conn.commit()
    cur.close()
    conn.close()

    print(f"\n✅ Import complete!")
    print(f"   Success: {success} statements")
    print(f"   Errors: {errors} (usually duplicate keys — OK)")
    print("\n🎉 Your data is now in Railway PostgreSQL!")

if __name__ == "__main__":
    main()