"""Local operator commands. Registration never grants admin privileges."""

import argparse, os
from seed import seed
from app import create_app
from storage import database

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
        seed(db)
