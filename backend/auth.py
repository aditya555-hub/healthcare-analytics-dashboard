import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import text

from live_store import engine

# The signing key is created once and kept in a file
KEY_FILE = Path(__file__).parent / "secret.key"
if not KEY_FILE.exists():
    KEY_FILE.write_text(secrets.token_hex(32))
SECRET_KEY = KEY_FILE.read_text().strip()
ALGORITHM = "HS256"
TOKEN_HOURS = 8

router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)

DEMO_USERS = [
    ("admin", "admin123", "admin"),
    ("doctor", "doctor123", "doctor"),
    ("analyst", "analyst123", "analyst"),
]


def init_users():
    """Create the users table and add the demo users (passwords are hashed)."""
    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS users ("
            "username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT NOT NULL)"
        ))
        for username, password, role in DEMO_USERS:
            exists = conn.execute(
                text("SELECT 1 FROM users WHERE username = :u"), {"u": username}
            ).first()
            if not exists:
                hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
                conn.execute(
                    text("INSERT INTO users (username, password_hash, role) VALUES (:u, :h, :r)"),
                    {"u": username, "h": hashed, "r": role},
                )


class LoginBody(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginBody):
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT password_hash, role FROM users WHERE username = :u"),
            {"u": body.username},
        ).first()
    if not row or not bcrypt.checkpw(body.password.encode(), row[0].encode()):
        raise HTTPException(401, "Incorrect username or password")

    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    token = jwt.encode(
        {"sub": body.username, "role": row[1], "exp": expires},
        SECRET_KEY, algorithm=ALGORITHM,
    )
    return {"access_token": token, "token_type": "bearer",
            "username": body.username, "role": row[1]}


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    """Reads the token from the request and returns who the user is."""
    if creds is None:
        raise HTTPException(401, "Not logged in")
    try:
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(401, "Session expired. Please log in again.")
    return {"username": payload["sub"], "role": payload["role"]}


def require_roles(*roles):
    """Allow only the listed roles."""
    def checker(user=Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "You do not have permission for this action")
        return user
    return checker


@router.get("/me")
def me(user=Depends(get_current_user)):
    return user