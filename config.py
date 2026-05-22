import os
from cryptography.fernet import Fernet

# ===================== SECRET KEYS =====================
SECRET_KEY = os.environ.get("SECRET_KEY", "thanush-traders-secret-2026-xK9mP")
ENCRYPTION_KEY = os.environ.get("ENCRYPTION_KEY", "dGhhbnVzaC10cmFkZXJzLTIwMjYtZml4ZWQta2V5ISE=")

# ===================== DATABASE =====================
DATABASE = "database.db"
BACKUP_FOLDER = "backups"

# ===================== APP CONFIG =====================
SHOP_NAME = "THANUSH TRADERS"
SHOP_ADDRESS = "6/1171, Kettuvalasai, Pudhumadam Road, Uchipuli."
SHOP_PHONE = "9487276244"
SHOP_EMAIL = "thanushtradersucp@gmail.com"
SHOP_GST = "33BIDPP3757K1ZZ"
UPI_ID = "7418749752@ptyes"

# Bank Details
BANK_NAME = "Indian Overseas Bank"
BANK_ACCOUNT = "27102000000129"
BANK_IFSC = "IOBA0000271"
BANK_HOLDER = "Thanush Traders"

# ===================== STOCK ALERT =====================
LOW_STOCK_THRESHOLD = 5

# ===================== SESSION =====================
SESSION_TIMEOUT = 3600  # 1 hour