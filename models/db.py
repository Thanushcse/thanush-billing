import sqlite3
import os
from models.encryption import hash_password
from config import DATABASE, BACKUP_FOLDER
from datetime import datetime
import shutil

def connect():
    conn = sqlite3.connect(DATABASE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = connect()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT DEFAULT 'staff',
        created_at TEXT
    )""")

    conn.execute("""
    CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        hsn TEXT,
        price REAL,
        stock INTEGER,
        unit TEXT DEFAULT 'Nos'
    )""")

    conn.execute("""
    CREATE TABLE IF NOT EXISTS customers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        address TEXT,
        gst_no TEXT
    )""")

    conn.execute("""
    CREATE TABLE IF NOT EXISTS invoices(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_no TEXT,
        customer TEXT,
        phone TEXT,
        address TEXT,
        customer_gst TEXT,
        items TEXT,
        taxable REAL,
        cgst REAL,
        sgst REAL,
        total REAL,
        paid REAL,
        balance REAL,
        date TEXT,
        html TEXT,
        bill_type TEXT,
        notes TEXT,
        created_by TEXT
    )""")

    conn.execute("""
    CREATE TABLE IF NOT EXISTS tmt_brands(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        brand TEXT,
        mm TEXT,
        rate_type TEXT DEFAULT 'weight_based',
        rate REAL DEFAULT 0,
        updated_at TEXT,
        hsn TEXT DEFAULT ''
    )""")

    # Migrate — add hsn column if missing
    try:
        conn.execute("ALTER TABLE tmt_brands ADD COLUMN hsn TEXT DEFAULT ''")
        conn.commit()
    except:
        pass

    conn.execute("""
    CREATE TABLE IF NOT EXISTS tmt_price_history(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        brand TEXT,
        mm TEXT,
        old_rate REAL,
        new_rate REAL,
        rate_type TEXT,
        changed_by TEXT,
        changed_at TEXT
    )""")

    # Insert default brands if empty
    existing = conn.execute("SELECT COUNT(*) as c FROM tmt_brands").fetchone()
    if existing["c"] == 0:
        defaults = [
            ("Aiswariyam", "6mm",  "weight_based", 65.0, "72141000"),
            ("Aiswariyam", "8mm",  "weight_based", 65.0, "72141000"),
            ("Aiswariyam", "10mm", "weight_based", 65.0, "72141000"),
            ("Aiswariyam", "12mm", "weight_based", 65.0, "72141000"),
            ("Aiswariyam", "16mm", "weight_based", 65.0, "72141000"),
            ("TATA",       "6mm",  "piece_based",  180.0, "72141000"),
            ("TATA",       "8mm",  "piece_based",  285.0, "72141000"),
            ("TATA",       "10mm", "piece_based",  445.0, "72141000"),
            ("TATA",       "12mm", "piece_based",  640.0, "72141000"),
            ("TATA",       "16mm", "piece_based",  1140.0, "72141000"),
        ]
        for brand, mm, rtype, rate, hsn in defaults:
            conn.execute(
                "INSERT INTO tmt_brands(brand,mm,rate_type,rate,hsn,updated_at) VALUES(?,?,?,?,?,?)",
                (brand, mm, rtype, rate, hsn, datetime.now().strftime("%d-%m-%Y %H:%M"))
            )

    conn.execute("""
    CREATE TABLE IF NOT EXISTS activity_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user TEXT,
        action TEXT,
        details TEXT,
        timestamp TEXT
    )""")

    conn.execute("""
    CREATE TABLE IF NOT EXISTS pending_payments(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_no TEXT,
        customer TEXT,
        phone TEXT,
        total REAL,
        paid REAL,
        balance REAL,
        date TEXT,
        due_date TEXT,
        notes TEXT,
        status TEXT DEFAULT 'pending',
        created_by TEXT
    )""")

    existing = conn.execute("SELECT * FROM users WHERE username='admin'").fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO users(username, password, role, created_at) VALUES(?,?,?,?)",
            ("admin", hash_password("admin123"), "admin", datetime.now().strftime("%d-%m-%Y %H:%M"))
        )

    conn.commit()
    conn.close()

def log_activity(user, action, details=""):
    conn = connect()
    conn.execute(
        "INSERT INTO activity_logs(user, action, details, timestamp) VALUES(?,?,?,?)",
        (user, action, details, datetime.now().strftime("%d-%m-%Y %H:%M:%S"))
    )
    conn.commit()
    conn.close()

def auto_backup():
    if not os.path.exists(BACKUP_FOLDER):
        os.makedirs(BACKUP_FOLDER)
    backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    shutil.copy(DATABASE, os.path.join(BACKUP_FOLDER, backup_name))
    backups = sorted(os.listdir(BACKUP_FOLDER))
    while len(backups) > 7:
        os.remove(os.path.join(BACKUP_FOLDER, backups.pop(0)))