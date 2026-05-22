"""
Data Migration Script
SQLite → PostgreSQL (Railway)

Run this on your LOCAL PC:
python migrate_data.py

It will export all data to migration_data.sql
Then run that SQL on Railway PostgreSQL
"""
import sqlite3
import json
import os

# ===================== CONFIG =====================
# Update this path to your database.db location
DB_PATH = r"C:\Users\91948\Desktop\adventure\APP_BILL\FINAL BILL\database.db"
OUTPUT_FILE = "migration_data.sql"

def escape(val):
    if val is None:
        return "NULL"
    if isinstance(val, (int, float)):
        return str(val)
    # Escape single quotes
    val = str(val).replace("'", "''")
    return f"'{val}'"

def export_table(conn, table_name, output):
    try:
        cursor = conn.execute(f"SELECT * FROM {table_name}")
        rows = cursor.fetchall()
        cols = [d[0] for d in cursor.description]

        if not rows:
            output.append(f"-- Table {table_name}: No data\n")
            return 0

        output.append(f"\n-- ===================== {table_name.upper()} ({len(rows)} rows) =====================\n")

        for row in rows:
            values = ", ".join([escape(v) for v in row])
            col_names = ", ".join(cols)
            # Skip id column for auto-increment
            cols_no_id = [c for c in cols if c != 'id']
            vals_no_id = [escape(row[i]) for i, c in enumerate(cols) if c != 'id']
            col_str = ", ".join(cols_no_id)
            val_str = ", ".join(vals_no_id)
            output.append(f"INSERT INTO {table_name} ({col_str}) VALUES ({val_str});\n")

        return len(rows)
    except Exception as e:
        output.append(f"-- ERROR exporting {table_name}: {e}\n")
        return 0

def main():
    if not os.path.exists(DB_PATH):
        print(f"❌ Database not found: {DB_PATH}")
        print("Please update DB_PATH in this script!")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    output = []
    output.append("-- =============================================\n")
    output.append("-- THANUSH TRADERS — Data Migration\n")
    output.append("-- SQLite → PostgreSQL\n")
    output.append("-- =============================================\n\n")

    # Tables to migrate
    tables = [
        'products',
        'customers',
        'tmt_brands',
        'tmt_price_history',
        'invoices',
        'users',
        'web_users',
        'activity_logs',
        'pending_payments',
        'orders',
    ]

    total = 0
    for table in tables:
        count = export_table(conn, table, output)
        print(f"✅ {table}: {count} rows exported")
        total += count

    conn.close()

    # Write to file
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.writelines(output)

    print(f"\n✅ Done! Total {total} rows exported")
    print(f"📄 File saved: {OUTPUT_FILE}")
    print("\nNext steps:")
    print("1. Open Railway → PostgreSQL → Database tab")
    print("2. Click 'Connect' → Copy connection string")
    print("3. Run: python import_to_railway.py")

if __name__ == "__main__":
    main()