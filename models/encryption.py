from cryptography.fernet import Fernet
import os
import base64
import hashlib

# ===================== ENCRYPTION KEY =====================
KEY_FILE = "secret.key"

def get_or_create_key():
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f:
            return f.read()
    else:
        key = Fernet.generate_key()
        with open(KEY_FILE, "wb") as f:
            f.write(key)
        return key

def get_cipher():
    key = get_or_create_key()
    return Fernet(key)

# ===================== ENCRYPT =====================
def encrypt(text):
    if not text or str(text).strip() == "":
        return ""
    try:
        cipher = get_cipher()
        return cipher.encrypt(str(text).encode()).decode()
    except:
        return str(text)

# ===================== DECRYPT =====================
def decrypt(token):
    if not token or str(token).strip() == "":
        return ""
    try:
        cipher = get_cipher()
        return cipher.decrypt(str(token).encode()).decode()
    except:
        return str(token)

# ===================== PASSWORD HASH =====================
def hash_password(password):
    import bcrypt
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def check_password(password, hashed):
    import bcrypt
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except:
        return False