"""تهيئة قاعدة بيانات HBntory لأول مرة."""

import os

import bcrypt

from app.db.database import SessionLocal, engine
from app.db.models import Base, Branch, Stock, User


def main():
    # بناء الجداول في القاعدة
    Base.metadata.create_all(engine)

    with SessionLocal() as session:
        # نتأكد إذا الأدمن موجود من قبل نوقف وما نكرر البيانات
        if session.query(User).filter_by(role="admin").first():
            print("admin is found")
            return

        # ناخذ باسورد الأدمن من متغير البيئة
        password = os.environ.get("ADMIN_PASSWORD")
        if not password:
            raise SystemExit("Set ADMIN_PASSWORD first")

        # نضيف الفروع ونسوي flush عشان ناخذ أرقام الـ id حقتها
        hasa = Branch(name="Hasa")
        dmam = Branch(name="Damam")
        session.add_all([hasa, dmam])
        session.flush()

        # نشفر باسورد الأدمن ونضيفه
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        session.add(User(username="admin", password_hash=hashed, role="admin"))

        # نضيف مخزون تجريبي للفروع (نفس صيغة الـ SKU اللي تجي من الـ API)
        session.add_all(
            [
                Stock(
                    branch_id=hasa.id, product_sku="HB-LAP-1001", quantity=10
                ),
                Stock(
                    branch_id=hasa.id, product_sku="HB-HDS-5301", quantity=25
                ),
                Stock(
                    branch_id=dmam.id, product_sku="HB-LAP-1001", quantity=4
                ),
                Stock(
                    branch_id=dmam.id, product_sku="HB-ACC-1212", quantity=40
                ),
            ]
        )

        # نحفظ كل التغييرات في القاعدة
        session.commit()
        print("Database initialized successfully")


if __name__ == "__main__":
    main()
