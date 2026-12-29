"""Local password hashing and verification using the Python standard library."""
import hashlib
import secrets


def hash_password(password):
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), 240000)
    return digest.hex(), salt


def verify_password(password, password_hash, salt):
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), 240000)
    return secrets.compare_digest(digest.hex(), password_hash)
