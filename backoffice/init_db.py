import os

import bcrypt

from app.database import SessionLocal, engine
from app.models import Base, Branch, Stock, User


def main():
    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        raise SystemExit("Set ADMIN_PASSWORD first")

    Base.metadata.create_all(engine)

    with SessionLocal() as session:
        # Do nothing if the data already exists
        if session.query(User).filter_by(role="admin").first():
            print("Database already initialized")
            return

        # Branches
        riyadh = Branch(name="Riyadh")
        jeddah = Branch(name="Jeddah")
        session.add_all([riyadh, jeddah])
        session.flush()

        # Admin (the password is stored as a hash)
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        session.add(User(username="admin", password_hash=hashed, role="admin"))

        # Sample stock (SKUs come from the Product API)
        session.add_all([
            Stock(branch_id=riyadh.id, product_sku="HB-LAP-1001", quantity=10),
            Stock(branch_id=riyadh.id, product_sku="HB-HDS-5301", quantity=25),
            Stock(branch_id=jeddah.id, product_sku="HB-LAP-1001", quantity=4),
            Stock(branch_id=jeddah.id, product_sku="HB-ACC-1212", quantity=40),
        ])

        session.commit()
        print("Database initialized")


if __name__ == "__main__":
    main()
