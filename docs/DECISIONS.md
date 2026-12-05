# HBntory — Decision Records
 
Each record: the decision, the options considered, the main benefit and the main trade-off.
 
## D1 — Backoffice: REST + HTML/CSS/JS vs Server-Side Rendering
 
- **Decision:** REST API + lightweight HTML/CSS/vanilla JS, served by the same Flask app.
- **Options considered:** REST + HTML/CSS/JS, Server-Side Rendering.
- **Main benefit:** The same pattern as the client side (JSON APIs + `fetch`), clear separation between data and UI, and endpoints are easy to test with `curl`.
- **Main trade-off:** More code than SSR (an API plus JavaScript to render it), and every endpoint must be protected on its own.
 
## D2 — Client web ↔ AI service: REST vs WebSockets
 
- **Decision:** REST, a single endpoint `POST /api/ask` that receives `{question}` and returns `{answer}`.
- **Options considered:** REST, WebSockets.
- **Main benefit:** Each question is independent (no conversation history), so a simple request/response fits perfectly and is easy to debug.
- **Main trade-off:** No streaming: the visitor waits for the full answer, which can be slow with a local Ollama model. We show a loading indicator and use a longer timeout.
 
## D3 — AI Query service ↔ MCP tools
 
- **Decision:** The AI agent (Google ADK) connects to our MCP server as an MCP client, using `McpToolset` over Streamable HTTP (not stdio, because the services run in separate containers).
- **Options considered:** Streamable HTTP, stdio.
- **Main benefit:** The agent discovers and calls the tools in a standard way, and each service stays independent. Tool calls are logged with a request ID so we can trace them.
- **Main trade-off:** A new MCP connection is opened for every question (simple but slower), and the quality of tool choice depends on the Ollama model, so we test tool calling early.
 
## D4 — How the AI accesses stock
 
- **Decision:** Extend our own MCP server with read-only stock tools that call a Backoffice internal API (`/internal/*`, GET only), protected by `INTERNAL_API_TOKEN` and carrying a request ID.
- **Options considered:** Own MCP tools reading the database directly, MCP Toolbox for Databases, own MCP tools + Backoffice internal API.
- **Main benefit:** Least privilege: the AI has no database credentials, cannot modify data and cannot read users. The Backoffice stays the only owner of the database.
- **Main trade-off:** Extra endpoints and token checks in the Backoffice, and the AI track depends on them (we start with a mock).
 
## D5 — Authentication: session vs token
 
- **Decision:** Session cookies with Flask-Login. The signed, HttpOnly session cookie holds only the `user_id`; role and branch are loaded from the database on every request (`user_loader`), and deleted users are rejected.
- **Options considered:** Session cookies (Flask-Login), JWT (Flask-JWT-Extended).
- **Main benefit:** Simpler and less code: `login_user`, `logout_user`, `current_user` and `@login_required` are ready to use. Only one client logs in (the Backoffice web, served by the same Flask app), so we do not need the stateless benefit of JWT.
- **Main trade-off:** Cookie-based, so it needs CSRF protection from another library (Flask-WTF `CSRFProtect`, sent as `X-CSRFToken`). The session is tied to this Flask app and would not fit well if other services or mobile apps had to share the login.
 
## D6 — Password hashing
 
- **Decision:** bcrypt.
- **Options considered:** bcrypt, Argon2, PBKDF2.
- **Why it fits password storage:** It is slow on purpose and adds a random salt to every password, so two identical passwords get different hashes. Its cost factor can be raised over time.
- **Why plain SHA256 is not enough:** SHA256 is built to be fast, so an attacker with a stolen database can try billions of guesses per second. Without a salt, identical passwords give identical hashes, and precomputed tables (rainbow tables) can crack them quickly.
 
## D7 — Database engine
 
- **Decision:** SQLite through SQLAlchemy.
- **Options considered:** SQLite, MySQL.
- **Main benefit:** No extra server or database password, fast setup, and only one service (the Backoffice) writes to the database.
- **Main trade-off:** Limited concurrent writes, foreign keys must be enabled manually (`PRAGMA foreign_keys=ON`), and the database file needs a Docker volume.
 
## D8 — Product identifier and catalog
 
- **Decision:** Store the SKU (for example `HB-LAP-1001`), as returned by the Product API, in `stock.product_sku`. The Product API is the reference catalog: any SKU it returns is valid, discontinued products included.
- **Options considered:** Numeric id, SKU.
- **Main benefit:** A readable, stable business key that the Product API accepts directly. We checked the catalog: 40 products, 40 unique SKUs.
- **Main trade-off:** The API contract does not explicitly guarantee that SKUs stay unique, and a text key is slightly larger than an integer.