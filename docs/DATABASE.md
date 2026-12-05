# HBntory — Database

SQLite, accessed through SQLAlchemy. Only the Backoffice service connects to it. Diagram: [DIAGRAMS.md](DIAGRAMS.md) (02 — ERD).

## Tables

### `branches`

| Column | Type | Notes |
|---|---|---|
| `id` | integer | Primary key |
| `name` | text | Unique |
| `created_at` | datetime | Set automatically |

### `users`

| Column | Type | Notes |
|---|---|---|
| `id` | integer | Primary key |
| `username` | text | Unique |
| `password_hash` | text | bcrypt hash, never plain text |
| `role` | text | `admin` or `common` |
| `branch_id` | integer | FK → `branches.id`. Empty only for the admin |
| `created_at` | datetime | Set automatically |
| `updated_at` | datetime | Updated automatically |
| `deleted_at` | datetime | Soft delete: empty = active, a date = deleted |

### `stock`

| Column | Type | Notes |
|---|---|---|
| `branch_id` | integer | Part of the primary key, FK → `branches.id` |
| `product_sku` | text | Part of the primary key. SKU as returned by the Product API |
| `quantity` | integer | Zero or more |
| `created_at` | datetime | Set automatically |
| `updated_at` | datetime | Updated automatically |

## Constraints

| Constraint | Table |
|---|---|
| `CHECK (quantity >= 0)` | `stock` |
| `CHECK (role IN ('admin', 'common'))` | `users` |
| `CHECK`: admin → `branch_id` is empty, common → `branch_id` is set | `users` |
| `FOREIGN KEY` on `branch_id` | `users`, `stock` |
| `UNIQUE` | `users.username`, `branches.name` |
| `PRIMARY KEY (branch_id, product_sku)` | `stock` |

SQLite does not enforce foreign keys by default, so every connection runs `PRAGMA foreign_keys=ON`.

## How the schema supports the required rules

| Rule | How |
|---|---|
| A common user belongs to exactly one branch | `users.branch_id` is a single FK, and a CHECK requires it for `common` users |
| The admin has no stock responsibilities | A CHECK keeps the admin's `branch_id` empty, and the backend rejects stock requests from the admin (403) |
| Stock is linked to a branch and an external product identifier | `stock.branch_id` (FK) + `stock.product_sku` |
| Product details are not stored locally | There is no products table; `stock` holds only the SKU |
| Deleted users are soft-deleted | `users.deleted_at` is set instead of deleting the row; stock is never deleted |

## Stock data

| Requirement | How we support it |
|---|---|
| Branch identification | `branch_id` |
| Product identification | `product_sku` |
| Available quantity | `quantity` |
| Never negative | `CHECK (quantity >= 0)` |
| Validate the requested quantity | The backend rejects non-positive or non-integer values (400) and removals larger than the available stock (409) |

## Validation rules and where they live

We validate in **two layers**:

| Rule | Backend (service code) | Database |
|---|---|---|
| Quantity is a positive integer | ✅ 400 if not | — |
| Stock never becomes negative | ✅ atomic "subtract only if enough", 409 if not | ✅ `CHECK (quantity >= 0)` |
| Valid branch | ✅ branch taken from the user record, never from the request | ✅ FK to `branches` |
| Product exists in the Product API (when adding) | ✅ GET by SKU: 404 if not found, 503 if the API is down, stock not changed | — |
| One row per product per branch | — | ✅ composite primary key |

**Why two layers:** the backend gives clear error messages and status codes to the user. The database is the last line of defense: if a bug in the code skips a check, the database still refuses invalid data.

## Initial data

A seed script creates:

- One admin user (`admin`). The password comes from `ADMIN_PASSWORD` in `.env` and is hashed with bcrypt before saving. No plain-text password is written in the code or the database.
- Two branches.
- Sample stock using real SKUs from the Product API catalog.
