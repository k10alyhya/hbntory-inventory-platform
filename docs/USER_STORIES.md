# HBntory — User Stories

## 👑 Admin

| # | As an admin, I want to... | So that... | Check |
|---|---|---|---|
| 1 | log in | I can manage users | Wrong password → 401 |
| 2 | see all users | I know who works where | No password hashes shown |
| 3 | create a user with a branch | they can manage that branch | Password saved as hash |
| 4 | change a user's password or branch | their account stays correct | Unknown branch → 404 |
| 5 | soft-delete a user | they can't log in anymore | Stock is not deleted |

## 👷 Common user

| # | As a common user, I want to... | So that... | Check |
|---|---|---|---|
| 6 | log in | I can manage my branch | Deleted user → 401 |
| 7 | add stock | new deliveries are counted | SKU must exist in Product API |
| 8 | remove stock | sales are counted | More than available → 409 |
| 9 | see my branch's stock | I know what I have | Only my branch is shown |

## 🙋 Visitor

| # | As a visitor, I want to... | So that... | Check |
|---|---|---|---|
| 10 | ask about a product | I learn its details | Unknown product → "not found" |
| 11 | ask where a product is | I know which branch to visit | Answer comes from real stock |
| 12 | ask what a branch has | I can plan my visit | Unknown branch → "not found" |
| 13 | send a shopping list | I know the best branch(es) | Says clearly what is missing |

## 🔒 Rules for everyone

- Admin can't touch stock → 403
- Common user can't manage users or other branches → 403
- AI never invents data: if a service is down, it says so
