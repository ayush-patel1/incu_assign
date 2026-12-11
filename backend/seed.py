from datetime import datetime, timedelta, timezone

shows = [
    ("Sunset Sessions", "Palace Grounds, Bengaluru", "Music", 1499),
    ("Afterglow Festival", "JLN Stadium, Delhi", "Festival", 2499),
    ("The Midnight Stage", "NCPA, Mumbai", "Theatre", 899),
    ("City Sprint 10K", "Marine Drive, Mumbai", "Sports", 499),
    ("The Long Table", "Cubbon Park, Bengaluru", "Food", 1199),
    ("Indie Weekender", "Phoenix Arena, Hyderabad", "Community", 699),
]


def seed(db):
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
