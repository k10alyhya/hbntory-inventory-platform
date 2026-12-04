# HBntory — Architecture
 
## 1. Overview
 
HBntory is an inventory management system for a retail company with multiple branches.
 
- **Backoffice:** internal users log in. The admin manages users. Common users manage the stock of their own branch.
- **Client web:** anonymous visitors ask questions about products and stock in natural language, and an AI agent answers from real data.
 
Product details (names, prices, descriptions) live in an external, read-only **Product API**. Our database stores only users, branches and stock quantities linked to a product SKU.
 
## 2. Services and responsibilities
 
| Service | Responsible for | Not responsible for | Tech | Login |
|---|---|---|---|---|
| Backoffice service | Login, roles, user management, stock operations, branch rules, internal API for the MCP server | Storing product details, answering visitor questions | Flask, SQLAlchemy, Flask-Login, Flask-WTF (CSRF), bcrypt | Yes (session cookie) |
| Database | Storing users, branches and stock; enforcing rules (quantity ≥ 0, one product per branch) | Any product data except the SKU | SQLite | Internal |
| Product API (provided) | Product list and details (read-only catalog) | Stock, users, any writes | Provided Docker container | No |
| Product MCP server | Exposing tools to the AI agent, returning clear errors | Business decisions, writing data | FastMCP | Internal |
| AI Query service | Understanding questions, calling tools, answering from real data; serves the client web page | Changing stock, user management, inventing data | Flask, Google ADK, LiteLLM, Ollama | No (public) |
| Client web | Sending the question, showing the answer, loading and error states | Any logic or direct data access | HTML, CSS, JavaScript | No (public) |
 
## 3. Communication
 
| From → To | How |
|---|---|
| Backoffice web → Backoffice (Web API) | REST + session cookie (HttpOnly) |
| Backoffice → SQLite | SQLAlchemy (read / write) |
| Backoffice → Product API | HTTP GET |
| Client web → AI service | REST (`POST /api/ask`) |
| AI service → Ollama | LiteLLM |
| AI service → MCP server | MCP over Streamable HTTP |
| MCP server → Product API | HTTP GET |
| MCP server → Backoffice (Internal API) | HTTP GET + `INTERNAL_API_TOKEN` + request ID |
| Backoffice (Internal API) → SQLite | Read-only |
 
The Backoffice has two entry points:
 
- **Web API (`/api/*`):** for the admin and common users, protected by the login session (Flask-Login) and role checks.
- **Internal API (`/internal/*`):** for the MCP server only, GET only, protected by `INTERNAL_API_TOKEN`. It never returns user data.
 
## 4. Data ownership
 
| Data | Stored where | Why |
|---|---|---|
| Users, roles, password hashes, `deleted_at` | SQLite | Internal data needed for login and access control |
| Branches | SQLite | Our company structure |
| Stock (`branch_id`, `product_sku`, `quantity`) | SQLite | We track quantities per branch |
| Product name, price, description, images, metadata | Product API only | Owned by an external system. Copying it would create two sources of truth |
 
## 5. How the AI accesses data
 
- **Products:** through our MCP server tools, which call the Product API.
- **Stock:** through read-only MCP tools that call the Backoffice internal API with a token.
- The AI service has **no database credentials**. It cannot modify data or read users (least privilege).
- The agent answers only from tool results. If a service is down, it says the information is unavailable.
 
## 6. Diagrams
 
See [DIAGRAMS.md](DIAGRAMS.md): software architecture (01), database (02), and the sequences for login (03), admin (04), common user (05) and client (06).
 