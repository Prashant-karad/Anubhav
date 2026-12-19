"""Create or update the database tables, optionally add the demo data.

    python -m scripts.migrate            # tables only (safe to repeat)
    python -m scripts.migrate --seed     # also load demo users, machines and sample cards

Run this once against a new database (local or the hosted one named in DATABASE_URL). Lambda does
not do it at start-up, because a function can start hundreds of times and each would race.
"""

import sys

import psycopg
from psycopg.rows import dict_row

from app import seed
from app.config import get_settings
from app.db import apply_schema


def main() -> None:
    with psycopg.connect(
        get_settings().database_url, row_factory=dict_row, autocommit=True
    ) as conn:
        apply_schema(conn)
        print("tables ready")
        if "--seed" in sys.argv:
            seed.seed(conn)
            print("demo data loaded")


if __name__ == "__main__":
    main()
