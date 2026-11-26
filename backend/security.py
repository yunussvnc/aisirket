import hashlib
import hmac
import secrets


def password_key(password: str, salt: str) -> str:
    return hashlib.scrypt(
        password.encode(), salt=bytes.fromhex(salt), n=32768, r=8, p=1, maxmem=64 * 1024**2
    ).hex()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    return f"{salt}:{password_key(password, salt)}"


def verify_password(password: str, stored: str) -> bool:
    salt, key = stored.split(":", 1)
    return hmac.compare_digest(password_key(password, salt), key)
