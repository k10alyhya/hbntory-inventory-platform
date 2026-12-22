# HBntory — API Contract
 
The agreed shape of every request and response between the services. Build against this contract; change it only by PR.
 
## 0. Overview
 
| Service | Method | Path | Who | Section |
|---|---|---|---|---|
| Backoffice | POST | `/api/auth/login` | Everyone | 2 |
| Backoffice | POST | `/api/auth/logout` | Logged in | 2 |
| Backoffice | GET | `/api/auth/csrf` | Everyone | 2 |
| Backoffice | GET | `/api/auth/me` | Logged in | 2 |
| Backoffice | GET | `/api/stock` | Common user | 3 |
| Backoffice | GET | `/api/stock/<sku>` | Common user | 3 |
| Backoffice | POST | `/api/stock/<sku>/add` | Common user | 3 |
| Backoffice | POST | `/api/stock/<sku>/remove` | Common user | 3 |
| Backoffice | GET | `/api/branches` | Admin | 4 |
| Backoffice | GET | `/api/users` | Admin | 4 |
| Backoffice | POST | `/api/users` | Admin | 4 |
| Backoffice | PATCH | `/api/users/<id>` | Admin | 4 |
| Backoffice | DELETE | `/api/users/<id>` | Admin | 4 |
| Backoffice (internal) | GET | `/internal/branches` | MCP server (token) | 5 |
| Backoffice (internal) | GET | `/internal/stock/product/<sku>` | MCP server (token) | 5 |
| Backoffice (internal) | GET | `/internal/stock/branch/<id>` | MCP server (token) | 5 |
| AI service | POST | `/api/ask` | Everyone | 6 |
| MCP server | tools | 6 tools | AI agent | 7 |
 
## 1. Conventions
 
| Rule | Value |
|---|---|
| Format | JSON in and out (`Content-Type: application/json`) |
| Names | `snake_case` for JSON fields |
| Product identifier | `sku`, as returned by the Product API (D8) |
| Success | `200 OK`, or `201 Created` when a resource is created |
| Error body | `{ "error": "<code>", "message": "<text for humans>" }` |
| Internal details | Never sent to the client (no stack traces, no SQL) |
| Password hashes | Never returned by any endpoint |
| Timestamps | Stored in UTC, returned as ISO 8601 with a `Z` suffix (for example `2026-12-05T10:00:00Z`). The UI converts them to local time (Riyadh) for display |
 
### Status codes
 
| Code | Meaning in HBntory |
|---|---|
| 200 | Success |
| 201 | User created |
| 400 | Invalid input (missing field, wrong type, quantity not a positive integer) |
| 401 | Not logged in, deleted user, wrong internal token |
| 403 | Logged in but not allowed (wrong role, admin touching stock, editing the admin) |
| 404 | Resource not found (product, user, branch) |
| 409 | Conflict (username taken, not enough stock) |
| 503 | A dependency is down (Product API, Backoffice, model) |
 
### Authentication (Web API)
 
- Flask-Login: `POST /api/auth/login` calls `login_user()`, which stores the `user_id` in a signed, HttpOnly session cookie (`SameSite=Lax`).
- The browser sends the cookie automatically.
- CSRF with Flask-WTF: the frontend gets a token from `GET /api/auth/csrf` and sends it in the header `X-CSRFToken` with every `POST`, `PATCH` and `DELETE` (login included).
- On every request the Backoffice loads the user from the database by the `user_id` in the session (`user_loader`), and treats deleted users as logged out (401).
 
---
 
## 2. Web API — Auth (everyone)
 
### `POST /api/auth/login`
 
Request:
```json
{ "username": "ahmed", "password": "secret123" }
```
 
Response `200` (+ session cookie):
```json
{ "user": { "id": 2, "username": "ahmed", "role": "common", "branch": { "id": 1, "name": "Riyadh" } } }
```
For the admin, `"branch": null`.
 
| Code | `error` | When |
|---|---|---|
| 400 | `invalid_input` | `username` or `password` missing |
| 400 | `csrf_failed` | `X-CSRFToken` header missing, wrong or expired |
| 401 | `invalid_credentials` | Wrong username or password, or user deleted (same message for all) |
 
### `POST /api/auth/logout`
 
Response `200` (session cleared):
```json
{ "message": "Logged out" }
```
 
### `GET /api/auth/csrf`
 
Returns a CSRF token for the next change requests. Public (no login needed).
 
- Call it on page load, before the first `POST` (login needs it too).
- Call it again after login and after logout.
- If a request fails with `400 csrf_failed` (token missing or expired), get a new token and retry once.
 
Response `200`:
```json
{ "csrf_token": "IjQ2..." }
```
 
### `GET /api/auth/me`
 
Returns the logged-in user, so the frontend can open the right page on load (JavaScript cannot read the HttpOnly session cookie).
 
Response `200` (common user):
```json
{ "user": { "id": 2, "username": "ahmed", "role": "common", "branch": { "id": 1, "name": "Riyadh" } } }
```
 
Response `200` (admin):
```json
{ "user": { "id": 1, "username": "admin", "role": "admin", "branch": null } }
```
 
Response `401`:
```json
{ "error": "unauthorized", "message": "Login required." }
```
 
| Code | `error` | When |
|---|---|---|
| 401 | `unauthorized` | Not logged in, or user deleted |
 
---
 
## 3. Web API — Stock (common user only)
 
The branch always comes from the user record, never from the request. Any stock endpoint called by the admin returns `403 forbidden`.
 
### `GET /api/stock`
 
Lists the products of the user's branch with quantity > 0.
 
Response `200`:
```json
{
  "branch": { "id": 1, "name": "Riyadh" },
  "names_available": true,
  "items": [
    { "sku": "HB-LAP-1001", "name": "Laptop ...", "quantity": 12 }
  ]
}
```
If the Product API is down: `"names_available": false` and every `"name": null`. Quantities are still returned.
 
### `GET /api/stock/<sku>`
 
The Backoffice first checks the SKU in the Product API, then reads the quantity of the user's branch.
 
| Case | Code | Body |
|---|---|---|
| Product exists, branch has stock | 200 | `{ "sku": "HB-LAP-1001", "name": "Laptop ...", "quantity": 12, "name_available": true }` |
| Product exists, branch has none | 200 | `{ "sku": "HB-LAP-1001", "name": "Laptop ...", "quantity": 0, "name_available": true }` |
| SKU not in the Product API | 404 | `{ "error": "product_not_found", "message": "Product not found." }` |
| Product API down or timeout | 200 | `{ "sku": "HB-LAP-1001", "name": null, "quantity": 12, "name_available": false }` |
 
- `quantity: 0` means the product is real but this branch has none.
- `404 product_not_found` means the SKU does not exist in the catalog.
- When the Product API is down the SKU cannot be checked: the quantity comes from our database (`0` if no row), `name` is `null` and `name_available` is `false`. The UI shows "product details unavailable".
- `sku` in the response is the one returned by the Product API (the stored form).
 
Example `200`:
```json
{ "sku": "HB-LAP-1001", "name": "Laptop ...", "quantity": 0, "name_available": true }
```
 
Example `404`:
```json
{ "error": "product_not_found", "message": "Product not found." }
```
 
### `POST /api/stock/<sku>/add`
 
Request:
```json
{ "quantity": 5 }
```
 
Response `200` (the new total):
```json
{ "sku": "HB-LAP-1001", "quantity": 17 }
```
The stored `sku` is the one returned by the Product API. Discontinued products are accepted.
 
| Code | `error` | When |
|---|---|---|
| 400 | `invalid_quantity` | Not a positive integer |
| 404 | `product_not_found` | SKU not in the Product API |
| 503 | `product_api_unavailable` | Product API down or timeout. Stock not changed |
 
### `POST /api/stock/<sku>/remove`
 
Request:
```json
{ "quantity": 3 }
```
 
Response `200`:
```json
{ "sku": "HB-LAP-1001", "quantity": 14 }
```
 
| Code | `error` | When |
|---|---|---|
| 400 | `invalid_quantity` | Not a positive integer |
| 409 | `insufficient_stock` | Quantity larger than available (including no stock row). Stock not changed |
 
Common errors for all stock endpoints: `401 unauthorized`, `403 forbidden` (admin).
 
---
 
## 4. Web API — Users and branches (admin only)
 
Any of these called by a common user returns `403 forbidden`.
 
### `GET /api/branches`
 
Response `200`:
```json
{ "branches": [ { "id": 1, "name": "Riyadh" }, { "id": 2, "name": "Jeddah" } ] }
```
 
### `GET /api/users`
 
Lists active users (not soft-deleted).
 
Response `200`:
```json
{
  "users": [
    { "id": 2, "username": "ahmed", "role": "common", "branch": { "id": 1, "name": "Riyadh" }, "created_at": "2026-12-05T10:00:00Z" }
  ]
}
```
 
### `POST /api/users`
 
Creates a common user. The role is always `common`; a `role` field in the request is ignored.
 
Request:
```json
{ "username": "sara", "password": "secret123", "branch_id": 2 }
```
 
Response `201`:
```json
{ "user": { "id": 3, "username": "sara", "role": "common", "branch": { "id": 2, "name": "Jeddah" }, "created_at": "2026-12-06T09:30:00Z" } }
```
Same wrapper as login and `/me`: the object is inside `"user"`. Admin endpoints also return `created_at`.
 
| Code | `error` | When |
|---|---|---|
| 400 | `invalid_input` | Missing field, username not 3–30 characters, password shorter than 8 |
| 404 | `branch_not_found` | `branch_id` does not exist |
| 409 | `username_taken` | Username already used |
 
### `PATCH /api/users/<id>`
 
Changes the username, password and/or branch. Send only the fields to change.
 
Request (any combination):
```json
{ "username": "sara2", "password": "newsecret123", "branch_id": 1 }
```
 
Response `200` (the user after the change):
```json
{ "user": { "id": 3, "username": "sara2", "role": "common", "branch": { "id": 1, "name": "Riyadh" }, "created_at": "2026-12-06T09:30:00Z" } }
```
 
| Code | `error` | When |
|---|---|---|
| 400 | `invalid_input` | No fields, or a field breaks the rules above |
| 403 | `forbidden` | Target is the admin |
| 404 | `user_not_found` / `branch_not_found` | User missing or deleted / branch missing |
| 409 | `username_taken` | New username already used |
 
### `DELETE /api/users/<id>`
 
Soft delete: sets `deleted_at`. The user's stock is not touched.
 
Response `200`:
```json
{ "message": "User deleted" }
```
 
| Code | `error` | When |
|---|---|---|
| 403 | `forbidden` | Target is the admin |
| 404 | `user_not_found` | User missing or already deleted |
 
Common errors for all admin endpoints: `401 unauthorized`, `403 forbidden` (common user).
 
---
 
## 5. Internal API (MCP server only)
 
- `GET` only. Not published outside the Docker network.
- Header `Authorization: Bearer <INTERNAL_API_TOKEN>`, checked with `hmac.compare_digest()`.
- Header `X-Request-ID: <id>` (optional): the Backoffice reads it and logs it. The MCP server does not send it yet, so the log shows `id=-`.
- Never returns user data. Returns quantities only; product names come from the Product API.
 
| Code | `error` | When (all endpoints) |
|---|---|---|
| 401 | `unauthorized` | Missing or wrong token |
 
### `GET /internal/branches`
 
Response `200`:
```json
{ "branches": [ { "id": 1, "name": "Riyadh" }, { "id": 2, "name": "Jeddah" } ] }
```
 
### `GET /internal/stock/product/<sku>`
 
Branches that have this product with quantity > 0.
 
Response `200` (empty list if none):
```json
{ "sku": "HB-LAP-1001", "branches": [ { "branch_id": 1, "branch_name": "Riyadh", "quantity": 12 } ] }
```
 
### `GET /internal/stock/branch/<id>`
 
Products of one branch with quantity > 0.
 
Response `200`:
```json
{ "branch": { "id": 1, "name": "Riyadh" }, "items": [ { "sku": "HB-LAP-1001", "quantity": 12 } ] }
```
 
| Code | `error` | When |
|---|---|---|
| 404 | `branch_not_found` | Branch id does not exist |
 
---
 
## 6. AI service
 
### `POST /api/ask`
 
Public, no login.
 
Request:
```json
{ "question": "Which branch has HB-LAP-1001?" }
```
 
Response `200`:
```json
{ "answer": "Riyadh has 12 units of ..." }
```
When `DEBUG_TOOLS=true`, the response also includes `"tools_used": ["get_product_availability"]`.
 
| Code | `error` | When |
|---|---|---|
| 400 | `invalid_question` | Missing, empty, or longer than 500 characters |
| 503 | `ai_unavailable` | Model or MCP server not reachable |
 
If a tool reports a service is down, the response is still `200`, and the answer says the information is unavailable.
 
---
 
## 7. MCP tools
 
Every tool returns JSON. On failure, every tool returns:
```json
{ "error": "product_api_unavailable | backoffice_unavailable | timeout", "message": "..." }
```
`product` objects contain only these public fields from the Product API:
`sku`, `name`, `description`, `category`, `brand`, `unit_price`, `currency`,
`discontinued`, `tags`. Internal fields (`id`, supplier data, weight,
`updated_at`) are removed by the MCP server.
 
| Tool | Input | Output |
|---|---|---|
| `search_products` | `query: str` | `{ "found": bool, "products": [product, ...] }` |
| `list_products` | `limit: int = 20` (1 to 20), `offset: int = 0` | `{ "found": bool, "total": int, "limit": int, "offset": int, "products": [product, ...] }` |
| `get_product_details` | `sku: str` | `{ "found": true, "product": product }` or `{ "found": false }` |
| `get_product_availability` | `sku: str` | `{ "found": bool, "sku", "name", "branches": [ { "branch_name", "quantity" } ] }` |
| `get_branch_stock` | `branch_name: str` | `{ "found": true, "branch", "items": [ { "sku", "quantity" } ] }` or `{ "found": false, "branches": [ branch names ] }` |
| `find_branches_for_order` | `items: [ { "sku", "quantity" } ]` | `{ "single_branch": name or null, "plan": [ { "branch", "items" } ], "missing": [ { "sku", "quantity_missing" } ] }` |
 
- `found: false` means the product or branch does not exist (not an error).
- `find_branches_for_order` tries one branch for the whole list first. Otherwise each product comes from the first branch that has enough of it (first-fit; a product is not split across branches). `missing` lists the products that no single branch can cover, with `quantity_missing` = wanted quantity - the largest quantity in one branch.
- `get_branch_stock` matches the branch name without case or extra spaces. For an unknown name it returns the real branch names, so the agent can suggest them.
- `list_products` reads the product **catalog**, not stock: a listed product may have no units in any branch. Use the stock tools to check availability. Out-of-range `limit` and `offset` are corrected (not rejected): `limit` is kept between 1 and 20, `offset` is at least 0. `total` is the number of products in the whole catalog.
