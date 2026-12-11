"""Local operator commands. Registration never grants admin privileges."""

import argparse, os
from datetime import timedelta, datetime, timezone
from app import create_app
from storage import database

shows = [
    ("Sunset Sessions", "Palace Grounds, Bengaluru", "Music", 1499),
    ("Afterglow Festival", "JLN Stadium, Delhi", "Festival", 2499),
    ("The Midnight Stage", "NCPA, Mumbai", "Theatre", 899),
    ("City Sprint 10K", "Marine Drive, Mumbai", "Sports", 499),
    ("The Long Table", "Cubbon Park, Bengaluru", "Food", 1199),
    ("Indie Weekender", "Phoenix Arena, Hyderabad", "Community", 699),
]
parser = argparse.ArgumentParser()
parser.add_argument("--admin", metavar="REGISTERED_EMAIL")
parser.add_argument("--seed", action="store_true")
args = parser.parse_args()
create_app()
with database(os.getenv("DB_PATH", "eventra.db"), True) as db:
    if args.admin:
        if not db.execute(
            "UPDATE users SET admin=1 WHERE email=?", (args.admin.lower(),)
        ).rowcount:
            raise SystemExit("Register this email first")
    if args.seed:
        for i, (name, venue, category, price) in enumerate(shows, 1):
            start = datetime.now(timezone.utc).replace(
                hour=13, minute=30, second=0, microsecond=0
            ) + timedelta(days=i * 7)
            db.execute(
                "INSERT OR IGNORE INTO events(code,name,venue,category,starts_at,cents,seats) VALUES(?,?,?,?,?,?,?)",
                (
                    f"DEMO{i}",
                    name,
                    venue,
                    category,
                    start.isoformat(),
                    price * 100,
                    100 * i,
                ),
            )
