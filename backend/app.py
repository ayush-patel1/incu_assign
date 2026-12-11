import os, sqlite3, time
from contextlib import contextmanager
import bcrypt, jwt
from fastapi import FastAPI, Depends, HTTPException, Header
from pydantic import BaseModel, Field


@contextmanager
def database(path, write=False):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=8, max_length=72)


def create_app(path=None, secret=None):
    path = path or os.getenv("DB_PATH", "eventra.db")
    secret = secret or os.environ["JWT_SECRET"]
    if len(secret) < 32:
        raise ValueError("Use a secret of at least 32 characters")
    app = FastAPI()
    with database(path) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password BLOB, admin INTEGER DEFAULT 0)"
        )

    @app.post("/api/auth/register", status_code=201)
    def register(data: Credentials):
        if len(data.password.encode()) > 72:
            raise HTTPException(422, "Password exceeds 72 bytes")
        hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt())
        try:
            with database(path, True) as db:
                db.execute(
                    "INSERT INTO users(email,password) VALUES (?,?)",
                    (data.email.lower(), hashed),
                )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Email already registered")
        return {"registered": True}

    @app.post("/api/auth/login")
    def login(data: Credentials):
        with database(path) as db:
            row = db.execute(
                "SELECT * FROM users WHERE email=?", (data.email.lower(),)
            ).fetchone()
        if (
            not row
            or len(data.password.encode()) > 72
            or not bcrypt.checkpw(data.password.encode(), row["password"])
        ):
            raise HTTPException(401, "Invalid email or password")
        return dict(
            token=jwt.encode(
                dict(sub=str(row["id"]), exp=int(time.time()) + 28800),
                secret,
                algorithm="HS256",
            ),
            admin=bool(row["admin"]),
            email=row["email"],
        )

    def user(authorization: str = Header("")):
        try:
            scheme, token = authorization.split()
            if scheme.lower() != "bearer":
                raise ValueError()
            uid = jwt.decode(
                token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]}
            )["sub"]
            with database(path) as db:
                row = db.execute(
                    "SELECT id,admin FROM users WHERE id=?", (uid,)
                ).fetchone()
            if row:
                return dict(row)
        except (ValueError, jwt.InvalidTokenError):
            pass
        raise HTTPException(401, "Please sign in again")

    def admin(account=Depends(user)):
        if not account["admin"]:
            raise HTTPException(403, "Administrator access required")

    @app.get("/api/events")
    def events(account=Depends(user)):
        return []

    @app.post("/api/events", dependencies=[Depends(admin)])
    def create():
        raise HTTPException(501)

    return app
