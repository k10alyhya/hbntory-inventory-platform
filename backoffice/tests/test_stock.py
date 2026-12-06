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

    check("اضافة اول مرة = 5", add_stock(s, 1, "HB-HDS-5301", 5) == 5)
    check("اضافة ثانية = 8", add_stock(s, 1, "HB-HDS-5301", 3) == 8)
    check("منتج ثاني ما يتأثر", add_stock(s, 1, "HB-ACC-1212", 2) == 2)

    for bad in (0, -1, "5", 2.5, True, None):
        try:
            add_stock(s, 1, "HB-HDS-5301", bad)
            check(f"كمية مرفوضة: {bad!r}", False)
        except InvalidQuantity:
            check(f"كمية مرفوضة: {bad!r}", True)

    check("الكمية ما تغيرت بعد المحاولات الغلط", add_stock(s, 1, "HB-HDS-5301", 1) == 9)

    try:
        add_stock(s, 99, "HB-HDS-5301", 1)
        check("فرع غير موجود", False)
    except BranchNotFound:
        check("فرع غير موجود", True)
    # السحب (الكمية الحالية 9)
    check("سحب 4 = 5", remove_stock(s, 1, "HB-HDS-5301", 4) == 5)
    check("سحب الكل = 0", remove_stock(s, 1, "HB-HDS-5301", 5) == 0)

    for label, sku, qty in [
        ("سحب اكثر من المتوفر", "HB-ACC-1212", 50),
        ("سحب من كمية صفر", "HB-HDS-5301", 1),
        ("سحب منتج مو موجود بالفرع", "HB-LAP-1001", 1),
    ]:
        try:
            remove_stock(s, 1, sku, qty)
            check(label, False)
        except InsufficientStock:
            check(label, True)

    check("الكمية ما نقصت بعد الرفض", add_stock(s, 1, "HB-ACC-1212", 1) == 3)

    for bad in (0, -1, "2", 1.5, True, None):
        try:
            remove_stock(s, 1, "HB-ACC-1212", bad)
            check(f"سحب كمية مرفوضة: {bad!r}", False)
        except InvalidQuantity:
            check(f"سحب كمية مرفوضة: {bad!r}", True)

    try:
        remove_stock(s, 99, "HB-ACC-1212", 1)
        check("سحب من فرع غير موجود", False)
    except BranchNotFound:
        check("سحب من فرع غير موجود", True)

print("\nالنتيجة:", "كل شي يشتغل" if failed == 0 else f"{failed} ما اشتغل")
