"""Demo data: 5 machines, 5 people, 7 cards (see seed_cards.py). Run:  python -m app.seed

Everything here is invented for the demo (the plant, the people, the success counts).
Replace the cards with real fault stories once we have them. Safe to run repeatedly.
"""

import uuid

from psycopg import Connection

from app import repo
from app.db import apply_schema, get_pool
from app.seed_cards import (
    COOLANT_TUNE,
    FIXTURE_4417,
    HYD_PRESSURE,
    INJ_WINTER,
    POUCH_CHANGEOVER,
    SPINDLE_ALARM,
    TAPER_NOISE,
)

NS = uuid.UUID("6f1c1a52-0c5e-4f7e-9d0e-5a6b7c8d9e01")  # fixed namespace -> stable card ids

USERS = [
    # id, name, role, is_expert, leaving_date
    ("ramesh", "Ramesh Patil", "technician", True, "2027-02-28"),
    ("vijay", "Vijay Jadhav", "technician", True, None),
    ("sagar", "Sagar More", "technician", False, None),
    ("anil", "Anil Kulkarni", "supervisor", False, None),
    ("owner", "Mr. Deshmukh", "head", False, None),
]

MACHINES = [
    (
        "CNC-03",
        "CNC Lathe 03",
        "Fanuc 0i-TF",
        "Shop floor A",
        "Spindle drive alarm: check cabinet fan filter.",
    ),
    ("CNC-07", "CNC Lathe 07", "Fanuc 0i-TF", "Shop floor A", ""),
    ("HYD-02", "Hydraulic Press 02", "150 ton", "Shop floor B", ""),
    ("INJ-01", "Injection Moulding 01", "Haitian 120T", "Shop floor C", ""),
    ("PKG-05", "Packing Line 05", "", "Dispatch", ""),
]


CARDS = [
    # (key, machine, expert, verified_by (None = draft), card)
    ("cnc03-spindle-alarm", "CNC-03", "ramesh", "anil", SPINDLE_ALARM),
    ("cnc03-setup-4417", "CNC-03", "ramesh", "anil", FIXTURE_4417),
    ("cnc03-tune-coolant", "CNC-03", "vijay", None, COOLANT_TUNE),
    ("cnc07-bearing-noise", "CNC-07", "ramesh", "anil", TAPER_NOISE),
    ("hyd02-pressure-drop", "HYD-02", "vijay", "anil", HYD_PRESSURE),
    ("inj01-winter-tune", "INJ-01", "vijay", "anil", INJ_WINTER),
    ("pkg05-changeover", "PKG-05", "vijay", "anil", POUCH_CHANGEOVER),
]


def seed(conn: Connection) -> None:
    apply_schema(conn)
    for u in USERS:
        conn.execute(
            "insert into users (id, name, role, is_expert, leaving_date) values (%s,%s,%s,%s,%s) "
            "on conflict (id) do nothing",
            u,
        )
    for m in MACHINES:
        conn.execute(
            "insert into machines (id, name, model, location, context) values (%s,%s,%s,%s,%s) "
            "on conflict (id) do nothing",
            m,
        )
    conn.execute("delete from feedback where is_sample")
    for key, machine, expert, verifier, card in CARDS:
        card_id = uuid.uuid5(NS, key)
        if conn.execute("select 1 from cards where id = %s", (card_id,)).fetchone():
            repo.update_draft_body(conn, str(card_id), card)  # keep demo cards current on re-seed
        else:
            new_id = repo.insert_card(conn, machine_id=machine, expert_id=expert, card=card)
            conn.execute("update cards set id = %s where id = %s", (card_id, new_id))
            if verifier:
                repo.approve_card(conn, str(card_id), verifier, card)


if __name__ == "__main__":
    pool = get_pool()
    with pool.connection() as connection:
        seed(connection)
    pool.close()  # close explicitly so the interpreter does not have to clean up threads
    print("seeded")
