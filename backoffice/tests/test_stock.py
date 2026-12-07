from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.db.models import Base, Branch
from app.db.stock import (
    BranchNotFound,
    InsufficientStock,
    InvalidQuantity,
    add_stock,
    remove_stock,
)

engine = create_engine("sqlite://")
failed = 0


@event.listens_for(engine, "connect")
def fk_on(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")


Base.metadata.create_all(engine)


def check(label, ok):
    global failed
    if not ok:
        failed += 1
    print("✅" if ok else "❌", label)


with Session(engine) as s:
    s.add(Branch(id=1, name="Riyadh"))
    s.commit()

    check("First add = 5", add_stock(s, 1, "HB-HDS-5301", 5) == 5)
    check("Second add = 8", add_stock(s, 1, "HB-HDS-5301", 3) == 8)
    check("Another product is not affected", add_stock(s, 1, "HB-ACC-1212", 2) == 2)

    for bad in (0, -1, "5", 2.5, True, None):
        try:
            add_stock(s, 1, "HB-HDS-5301", bad)
            check(f"Rejected quantity: {bad!r}", False)
        except InvalidQuantity:
            check(f"Rejected quantity: {bad!r}", True)

    check(
        "Quantity unchanged after the bad attempts",
        add_stock(s, 1, "HB-HDS-5301", 1) == 9,
    )

    try:
        add_stock(s, 99, "HB-HDS-5301", 1)
        check("Non-existent branch", False)
    except BranchNotFound:
        check("Non-existent branch", True)

    # Remove stock (current quantity is 9)
    check("Remove 4 = 5", remove_stock(s, 1, "HB-HDS-5301", 4) == 5)
    check("Remove all = 0", remove_stock(s, 1, "HB-HDS-5301", 5) == 0)

    for label, sku, qty in [
        ("Remove more than available", "HB-ACC-1212", 50),
        ("Remove from zero quantity", "HB-HDS-5301", 1),
        ("Remove a product that is not in the branch", "HB-LAP-1001", 1),
    ]:
        try:
            remove_stock(s, 1, sku, qty)
            check(label, False)
        except InsufficientStock:
            check(label, True)

    check(
        "Quantity not reduced after the rejection",
        add_stock(s, 1, "HB-ACC-1212", 1) == 3,
    )

    for bad in (0, -1, "2", 1.5, True, None):
        try:
            remove_stock(s, 1, "HB-ACC-1212", bad)
            check(f"Rejected remove quantity: {bad!r}", False)
        except InvalidQuantity:
            check(f"Rejected remove quantity: {bad!r}", True)

    try:
        remove_stock(s, 99, "HB-ACC-1212", 1)
        check("Remove from a non-existent branch", False)
    except BranchNotFound:
        check("Remove from a non-existent branch", True)

print("\nResult:", "Everything works" if failed == 0 else f"{failed} check(s) failed")
