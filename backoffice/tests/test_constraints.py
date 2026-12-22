from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Base, Branch, Stock, User

engine = create_engine("sqlite://")
failed = 0


@event.listens_for(engine, "connect")
def fk_on(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")


Base.metadata.create_all(engine)


def user(name, role, branch_id):
    return User(username=name, password_hash="x", role=role, branch_id=branch_id)


def must_fail(label, obj):
    global failed
    with Session(engine) as s:
        s.add(obj)
        try:
            s.commit()
        except IntegrityError:
            print("✅ Rejected:", label)
            return
    failed += 1
    print("❌ Accepted (wrong):", label)


with Session(engine) as s:
    s.add_all([Branch(id=1, name="Riyadh"), Branch(id=2, name="Jeddah")])
    s.commit()
    s.add_all([
        user("admin", "admin", None),
        user("khaled", "common", 1),
        Stock(branch_id=1, product_sku="HB-HDS-5301", quantity=5),
    ])
    s.commit()
    print("✅ Valid data accepted")

must_fail("Second admin", user("admin2", "admin", None))
must_fail("Common user without a branch", user("sara", "common", None))
must_fail("Admin with a branch", user("boss", "admin", 1))
must_fail("Unknown role", user("x", "manager", 1))
must_fail("Duplicate username", user("khaled", "common", 2))
must_fail("User in a non-existent branch", user("fahad", "common", 99))
must_fail("Duplicate branch name", Branch(name="Riyadh"))
must_fail("Negative quantity", Stock(branch_id=1, product_sku="HB-ACC-1212", quantity=-1))
must_fail("Text quantity", Stock(branch_id=2, product_sku="HB-LAP-1001", quantity="abc"))
must_fail("Same product in the same branch", Stock(branch_id=1, product_sku="HB-HDS-5301", quantity=1))
must_fail("Stock in a non-existent branch", Stock(branch_id=99, product_sku="HB-ACC-1212", quantity=1))

print("\nResult:", "All constraints work" if failed == 0 else f"{failed} constraint(s) did not work")
