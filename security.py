from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
import os
import jwt
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
from jwt.exceptions import InvalidTokenError
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing!")

def create_access_token(data: dict) -> str:
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(minutes=30)

    to_encode.update({"exp": expire})

    encoded_jwt = jwt.encode(
        to_encode,
        os.getenv("SECRET_KEY"),
        algorithm="HS256"
    )

    return encoded_jwt

def decode_access_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        os.getenv("SECRET_KEY"),
        algorithms=["HS256"],
        options={"require": ["sub", "exp"]}
    )

    return payload



password_hasher = PasswordHasher()

def hash_password(password: str) -> str:
    return password_hasher.hash(password)

def verify_password(password: str, stored_hash: str) -> bool:
    try:
        return password_hasher.verify(stored_hash, password)
    except VerifyMismatchError:
        return False

