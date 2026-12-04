# HBntory — Minimum Viable Product
 
The MVP covers every mandatory requirement and nothing extra. Tracks: **A** foundation and security, **B** backoffice features, **C** AI side.
 
## 1. Implement first (must have)
 
### Day 1: agreements (everyone)
- [ ] API contract: Backoffice endpoints, `/internal/*`, `/api/ask`, MCP tool inputs and outputs
- [ ] Repository: folders, `.env.example`, protected `main` branch
 
### Phase 1: foundation (A)
- [ ] SQLAlchemy models (approved ERD):
  - `branches`: `id`, `name` (unique), `created_at`
  - `users`: `id`, `username` (unique), `password_hash`, `role` (admin or common), `branch_id` (FK, empty only for admin), `created_at`, `updated_at`, `deleted_at`
  - `stock`: composite PK (`branch_id` + `product_sku`), `quantity`, `created_at`, `updated_at`
- [ ] Database rules (CHECK): `quantity >= 0`, `role IN ('admin', 'common')`, admin has no branch, common has a branch
- [ ] SQLite with `PRAGMA foreign_keys=ON`
- [ ] Soft delete: `deleted_at` is set on delete, empty for active users
- [ ] Seed: one admin (password from `.env`, hashed), two branches, sample stock
 
### Phase 2: security (A)
- [ ] Login with bcrypt, deleted users rejected, session cookie with Flask-Login, CSRF protection with Flask-WTF
- [ ] Role checks: `admin_required` and `user_required` (on top of `@login_required`)
- [ ] Branch from the user record in the database (the session holds only `user_id`), never from the request
 
### Phase 3: backoffice features (B)
- [ ] Common user: add, remove, consult and list stock of their branch, with quantity validation
- [ ] Before **adding** stock: check the SKU in the Product API. 404 or 503 → rejected, stock not changed. Store the SKU returned by the API. The Product API is the reference catalog: any SKU it returns is valid, discontinued included
- [ ] Admin: list, create, modify, soft-delete users, change password and branch; no stock access
- [ ] Product names from the Product API
- [ ] UI: login, employee page (branch shown, not editable), admin page. The frontend opens the page by role and sends `X-CSRFToken` with every change request
- [ ] Internal API (GET only): `/internal/branches`, `/internal/stock/product/<sku>`, `/internal/stock/branch/<id>`
- [ ] `/internal/*` protected by the token with `hmac.compare_digest()`, 401 if wrong
 
### Phase 4: MCP server (C), starts on a mock until B is ready
- [ ] `search_products(query)`
- [ ] `get_product_details(sku)` returns `found`
- [ ] `list_branches()`
- [ ] `get_product_availability(sku)`
- [ ] `get_branch_stock(branch_name)`: resolves the name to an ID, fetches products page by page (`limit` max 100)
- [ ] `find_branches_for_order(items)`: one branch first, otherwise the fewest branches
- [ ] Clear errors: product not found (404), API down, API slow
- [ ] Error tests with `?force_error=true` and `?simulate_delay_ms=750`
- [ ] Manual test of every tool with MCP Inspector
 
### Phase 5: AI service (C)
- [ ] Test tool calling early: try 2–3 models that support tools and pick the best
- [ ] Ollama as a service in `docker-compose`, with model download steps in the README
- [ ] `POST /api/ask` receives `{question}` and returns `{answer}`
- [ ] Instructions: answer only from tool results, low temperature
- [ ] If a data question gets no tool call, answer "I could not verify this"
- [ ] Maximum question length + rate limiting (Flask-Limiter)
- [ ] `tools_used` shown only when `DEBUG_TOOLS=true`
- [ ] Logging: ADK callbacks and `request_id` in both services
 
### Phase 6: client page and integration (everyone)
- [ ] Page: input, button, answer, loading and error states, longer timeout for local answers
- [ ] `docker-compose`: no published port for `/internal/*`
- [ ] Test the 13 critical scenarios (including unknown product and branch)
- [ ] README + presentation
 
## 2. Leave for later
 
- UI polish
- Search and filters in the Backoffice
- Reusing the MCP connection instead of opening one per request
 
## 3. Only if time allows (optional)
 
- Streaming answers (WebSockets)
- Rate limiting on login
- Audit log of stock changes
- More automated tests than the critical ones
- A hosted model as a fallback for the demo if Ollama is slow
 
## Known limitations
 
- Answer speed depends on the server machine
- Tool-calling quality depends on the model size
- A new MCP connection is opened for every question
 