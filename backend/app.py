import os
import sqlite3
import time
from contextlib import contextmanager

import bcrypt
import jwt
from fastapi import Depends, FastAPI, Header, HTTPException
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


from datetime import date, datetime, timezone
from decimal import Decimal

from pydantic import AwareDatetime, ConfigDict


class Event(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    venue: str = Field(min_length=1, max_length=180)
    category: str = Field(min_length=1, max_length=48)
    starts_at: AwareDatetime
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    seats: int = Field(strict=True, ge=0, le=1000000)


class Tickets(BaseModel):
    tickets: int = Field(strict=True, gt=0, le=1000000)


class Seats(BaseModel):
    seats: int = Field(strict=True, gt=0, le=1000000)


def now():
    return datetime.now(timezone.utc).isoformat()


def event_by_id(db, eid):
    row = db.execute("SELECT * FROM events WHERE id=? AND deleted=0", (eid,)).fetchone()
    if not row:
        raise HTTPException(404, "Event not found")
    return dict(row)


def public_event(row):
    return {k: v for k, v in dict(row).items() if k not in ("deleted", "cents")} | {
        "price": row["cents"] / 100
    }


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

    with database(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY,code TEXT UNIQUE COLLATE NOCASE,name TEXT,venue TEXT,
        category TEXT,starts_at TEXT,cents INTEGER,seats INTEGER CHECK(seats>=0),deleted INTEGER DEFAULT 0)""")

    @app.get("/api/events", dependencies=[Depends(user)])
    @app.get("/api/events/search", dependencies=[Depends(user)])
    def events(
        name: str = "",
        venue: str = "",
        category: str = "",
        date_from: date | None = None,
        date_to: date | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ):
        sql = "SELECT * FROM events WHERE deleted=0 AND starts_at>?"
        params = [now()]
        for col, value in [("name", name), ("venue", venue), ("category", category)]:
            if value:
                sql += f" AND instr(lower({col}),lower(?))>0"
                params.append(value)
        for condition, value in [
            ("substr(starts_at,1,10)>=?", date_from),
            ("substr(starts_at,1,10)<=?", date_to),
            ("cents/100.0>=?", min_price),
            ("cents/100.0<=?", max_price),
        ]:
            if value is not None:
                sql += " AND " + condition
                params.append(
                    float(value) if isinstance(value, Decimal) else value.isoformat()
                )
        with database(path) as db:
            return [
                public_event(row)
                for row in db.execute(sql + " ORDER BY starts_at,id", params)
            ]

    def save(data, eid=None):
        values = (
            data.code.upper(),
            data.name,
            data.venue,
            data.category,
            data.starts_at.astimezone(timezone.utc).isoformat(),
            int(data.price * 100),
            data.seats,
        )
        with database(path, True) as db:
            try:
                if eid is None:
                    eid = db.execute(
                        "INSERT INTO events(code,name,venue,category,starts_at,cents,seats) VALUES (?,?,?,?,?,?,?)",
                        values,
                    ).lastrowid
                else:
                    event_by_id(db, eid)
                    db.execute(
                        "UPDATE events SET code=?,name=?,venue=?,category=?,starts_at=?,cents=?,seats=? WHERE id=?",
                        (*values, eid),
                    )
            except sqlite3.IntegrityError:
                raise HTTPException(409, "Event code already exists")
            return public_event(event_by_id(db, eid))

    @app.post("/api/events", dependencies=[Depends(admin)], status_code=201)
    def create(data: Event):
        return save(data)

    @app.put("/api/events/{eid}", dependencies=[Depends(admin)])
    def update(eid: int, data: Event):
        return save(data, eid)

    @app.delete("/api/events/{eid}", dependencies=[Depends(admin)])
    def delete(eid: int):
        with database(path, True) as db:
            event_by_id(db, eid)
            db.execute("UPDATE events SET deleted=1 WHERE id=?", (eid,))
            return {"deleted": True}

    @app.post("/api/events/{eid}/add-seats", dependencies=[Depends(admin)])
    def add(eid: int, data: Seats):
        with database(path, True) as db:
            db.execute("UPDATE events SET seats=seats+? WHERE id=?", (data.seats, eid))
            return public_event(event_by_id(db, eid))

    with database(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS bookings(
         id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users,event_id INTEGER REFERENCES events,
         tickets INTEGER,total_cents INTEGER,booked_at TEXT,status TEXT DEFAULT 'confirmed')""")

    @app.post("/api/events/{eid}/book", status_code=201)
    def book(eid: int, data: Tickets, account=Depends(user)):
        with database(path, True) as db:
            event = event_by_id(db, eid)
            timestamp = now()
            if event["starts_at"] <= timestamp:
                raise HTTPException(409, "Event has already started")
            if event["seats"] < data.tickets:
                raise HTTPException(409, "Not enough seats available")
            total = data.tickets * event["cents"]
            db.execute(
                "UPDATE events SET seats=seats-? WHERE id=?", (data.tickets, eid)
            )
            bid = db.execute(
                "INSERT INTO bookings(user_id,event_id,tickets,total_cents,booked_at) VALUES(?,?,?,?,?)",
                (account["id"], eid, data.tickets, total, timestamp),
            ).lastrowid
            return dict(id=bid, total=total / 100, status="confirmed")

    @app.get("/api/bookings/me")
    def bookings(account=Depends(user)):
        with database(path) as db:
            return [
                dict(r)
                for r in db.execute(
                    """SELECT b.id,b.tickets,b.total_cents/100.0 total,b.booked_at,b.status,
            e.name,e.venue,e.category,e.starts_at,e.code FROM bookings b JOIN events e ON e.id=b.event_id
            WHERE b.user_id=? ORDER BY b.id DESC""",
                    (account["id"],),
                )
            ]

    @app.post("/api/bookings/{bid}/cancel")
    def cancel(bid: int, account=Depends(user)):
        with database(path, True) as db:
            row = db.execute(
                "SELECT b.*,e.starts_at FROM bookings b JOIN events e ON e.id=b.event_id WHERE b.id=?",
                (bid,),
            ).fetchone()
            if not row:
                raise HTTPException(404, "Booking not found")
            if row["user_id"] != account["id"]:
                raise HTTPException(403, "This booking belongs to another user")
            if row["status"] != "confirmed" or row["starts_at"] <= now():
                raise HTTPException(409, "Booking cannot be cancelled")
            db.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (bid,))
            db.execute(
                "UPDATE events SET seats=seats+? WHERE id=?",
                (row["tickets"], row["event_id"]),
            )
            return {"status": "cancelled"}

    return app
