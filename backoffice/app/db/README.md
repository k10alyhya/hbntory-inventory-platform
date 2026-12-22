# Database layer

SQLite database for the HBntory Backoffice, built with SQLAlchemy 2.0.
Product details (name, price, ...) are **not** stored here. Only the product
SKU is stored, and everything else comes from the external Product API.

## Files

| File | Purpose |
| --- | --- |
| `database.py` | Connection: the `engine`, foreign keys enabled, and `SessionLocal` |
| `models.py` | Tables, relationships and constraints (`Branch`, `User`, `Stock`) |
| `init_db.py` | Creates the tables and inserts the initial data |
| `stock.py` | `add_stock` and `remove_stock` functions |

The database file `hbntory.db` is created in this folder. It is ignored by Git
and must not be committed.

## Tables

- `branches`: `id`, `name` (unique), `created_at`
- `users`: `id`, `username` (unique), `password_hash`, `role` (`admin` or
  `common`), `branch_id`, `created_at`, `updated_at`, `deleted_at`
- `stock`: composite primary key (`branch_id`, `product_sku`), `quantity`,
  `created_at`, `updated_at`

Rules enforced by the database:

- The admin has no branch, and a common user must have one.
- There is only one admin.
- `quantity` is an integer and never negative.
- A product appears only once per branch.
- Foreign keys are enabled on every connection.
- Users are soft-deleted (`deleted_at`), never removed.

## Setup

All commands run from the `backoffice` folder.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Initialize the database

```bash
ADMIN_PASSWORD=<your password> python -m app.db.init_db
```

Expected output: `Database initialized successfully`.

This creates the tables, two branches (`Hasa` and `Damam`), the `admin` user
and 4 sample stock rows. The password is hashed with bcrypt, and it is never
stored in plain text.

Running it again on an initialized database does nothing and does not need
the password:

```bash
python -m app.db.init_db
```

Expected output: `admin is found`.

## Reset the database

`create_all` does not change tables that already exist, so after changing a
model or a constraint, delete the file and initialize again:

```bash
rm -f app/db/hbntory.db
ADMIN_PASSWORD=<your password> python -m app.db.init_db
```

## Inspect the data (optional)

Needs the `sqlite3` command line tool.

```bash
sqlite3 app/db/hbntory.db "SELECT * FROM branches;"
sqlite3 app/db/hbntory.db "SELECT username, role, branch_id FROM users;"
sqlite3 app/db/hbntory.db "SELECT * FROM stock;"
```

## Run the tests

```bash
python -m tests.test_constraints
python -m tests.test_stock
```

Both run on a temporary in-memory database, so they do not touch
`hbntory.db`. The last line of each should be `Result: All constraints work`
and `Result: Everything works`.

## Stock functions

```python
from app.db.database import SessionLocal
from app.db.stock import add_stock, remove_stock

with SessionLocal() as session:
    add_stock(session, branch_id=1, product_sku="HB-HDS-5301", quantity=5)
    remove_stock(session, branch_id=1, product_sku="HB-HDS-5301", quantity=2)
```

Both return the new quantity and raise:

- `InvalidQuantity`: the quantity is not a positive integer
- `BranchNotFound`: the branch does not exist
- `InsufficientStock` (remove only): not enough stock, or the product is not
  in that branch

These functions do not check the SKU against the Product API. That check
belongs to the layer that calls them.

## Notes

- Never write the admin password in code, in a report, or in a screenshot.
- Dates are stored in UTC as `YYYY-MM-DD HH:MM:SS`, without a time zone
  marker. The API layer must add the `Z` suffix when it returns them.
- The `typeof(quantity) = 'integer'` constraint is SQLite specific.
