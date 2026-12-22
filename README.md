# HBntory | Inventory Management Platform

[Documentation index](docs/README.md) · [Delivery sequence](#work-breakdown-and-delivery-sequence) · [System flows](#architecture-summary) · [Setup and run](#setup-and-run) · [Release status](#release--handoff)

## Project Overview

HBntory is a Holberton team project for managing stock across multiple branches. The external catalog provides product details, but it does not know how many units each branch has. HBntory stores those quantities in its own database and uses the product's SKU to link them to the catalog.

### Problem, Goal, and Stakeholders

The team set out to connect the catalog to live branch inventory without letting visitors change stock. Admins and employees use the Backoffice, and visitors use a separate public page. The team builds and tests the platform, and the mentor reviews the work and its evidence.

| User | What they can do |
| --- | --- |
| Admin | List employee accounts, create accounts, assign or change branches, change passwords, and deactivate accounts. The admin does not manage stock. |
| Employee (API role: `common`) | View the stock in their assigned branch, check the quantity of a product, and add or remove stock. They cannot manage another branch's stock. |
| Visitor | Ask for product details, check availability across branches, view stock at a branch, or ask which branches can fill a shopping list. No account is required. |

**Project charter at a glance:** Build a branch inventory system with a public, read-only lookup. Keep staff actions within their permissions, use the external catalog as the source for product details, and review changes through the shared sprint plan and GitHub workflow. This is a summary of how the team worked, not a separate signed charter.

## Requirements & Scope

| Area | What the MVP covers |
| --- | --- |
| Staff accounts | Staff sign in. Admins manage employee accounts and branch assignments. |
| Branch inventory | Employees view, add, and remove stock for their own branch. The Product API checks SKUs, and a withdrawal cannot make stock negative. |
| Visitor questions | Visitors can ask about product details, availability across branches, stock in a branch, or a shopping list without signing in. |

**Success Criteria:** The MVP is successful when staff can securely update branch inventory, visitors can retrieve accurate product and stock information without signing in, and stock changes are reflected in subsequent visitor queries.

**Non-functional requirements:** The server enforces roles and branch boundaries. Backoffice requests that change state, including sign-in, require CSRF protection. The visitor's tools are read-only. The visitor page shows a waiting message or a clear error when it cannot get an answer.

**MVP:** The first usable version connects staff stock updates to the visitor lookup. When an employee changes a quantity, a visitor can ask about the SKU and see the updated stock by branch. Checkout, payments, reservations, catalog editing, and visitor chat history are out of scope.

See the [user stories and acceptance checks](docs/USER_STORIES.md) and the [original MVP plan](docs/MVP.md). See the [API contract](docs/API_CONTRACT.md) for the current service interfaces.

### What We Prioritized

| Priority | How it applied to HBntory |
| --- | --- |
| Must have | Sign-in and role checks, employee accounts, branch inventory, and public questions backed by real data. |
| Should have | Readable pages and useful waiting and error messages; additional frontend cleanup was reviewed separately from the core features. |
| Could have | Backoffice search and filters or streaming answers. These are not needed for the MVP. |
| Not in this release | Checkout, payments, reservations, catalog editing, and visitor chat history. |

**Acceptance example:** If an employee has four units and tries to remove five, the API rejects the request and the quantity stays at four. The [user stories](docs/USER_STORIES.md) describe the expected behavior, and the [API contract](docs/API_CONTRACT.md) defines the requests and responses. Together with the [MVP plan](docs/MVP.md), they serve as the requirements references without repeating them in a separate PRD or SRS here.

## Project Planning & Development Workflow

Arwa led sprint planning, set priorities, and assigned tasks according to their dependencies. Abdulrahman owned the database and the APIs that use it and reviewed code across the team. Khaled owned the backend services that needed to work together. Arwa built the frontend and coordinated acceptance testing across those services.

The team agreed on the API contract first. Staff pages were connected as the login and stock APIs became available. The visitor page was checked against the AI Query Service after it was integrated. This let team members work in parallel while keeping a clear order for integration.

The [Notion sprint plan](https://app.notion.com/p/HBntory-Sprint-Plan-42d6c4d4ca3781fe9a1afdb57d4d5651) tracks task owners, dependencies, and progress. See the [GitHub team workflow](docs/team-workflow.md) for branch naming, reviews, and merges.

### Work Breakdown and Delivery Sequence

The sprint backlog separated foundation and permissions, staff inventory, the read-only visitor integration, and release verification. Arwa kept the frontend work aligned with the API dependencies; Abdulrahman handled the schema and stock-facing APIs together; Khaled handled the interfaces and connected backend services. Each task had an owner, and review and test evidence stayed attached to the task.

~~~mermaid
flowchart TD
    contract["Agree on the API contract"] --> foundation["Build the database and staff sign-in"]
    foundation --> staffApis["Build staff and internal stock APIs"]
    staffApis --> staffUi["Connect the staff pages"]
    staffApis --> visitorServices["Connect MCP tools and the AI service"]
    visitorServices --> visitorUi["Connect the visitor page"]
    staffUi --> integrated["Verify the integrated setup"]
    visitorUi --> integrated
    integrated --> acceptance["Run the 13 acceptance scenarios"]
    acceptance --> release["Review release and handoff"]
~~~

This is the **delivery sequence**: the order of dependencies, not the order of messages during a visitor request. The last steps are release gates, not completed milestones.

## Team and Task Reports

| Team member | Project tasks | GitHub management | Contribution and teamwork |
| --- | --- | --- | --- |
| **Arwa Ahmad Alhomrani** ([@Liorwa0](https://github.com/Liorwa0)) | [FE-00](docs/reports/FE-00.md), [FE-01](docs/reports/FE-01.md), [FE-02](docs/reports/FE-02.md), [FE-03](docs/reports/FE-03.md), [FE-04](docs/reports/FE-04.md), `QA-01`, `REL-01` | Set up branch naming and PR and report templates ([GIT-01](docs/reports/GIT-01.md)), opened frontend PRs, and provided independent reviews for Abdulrahman's PRs when needed. Opens the release PR after the final checks. | Kept the team aligned on dependencies and tested the frontend across service boundaries. |
| **Khaled Fahd Alyahya** ([@k10alyhya](https://github.com/k10alyhya)) | `DOC-01`, [BE-01](docs/reports/BE-01.md), [BE-02](docs/reports/BE-02.md), [BE-06](docs/reports/BE-06.md), [BE-07](docs/reports/BE-07.md), `BE-08` | Set up the repository (`GIT-00`), configured branch protection, and merged reviewed PRs. Handles the final release merge after review. | Kept the API and service integration consistent, and worked with reviewers to resolve issues before merging. |
| **Abdulrahman Saleh Alduqail** ([@d7ome989](https://github.com/d7ome989)) | [DB-01](docs/reports/DB-01.md), [DB-02](docs/reports/DB-02.md), `DB-03`, [BE-03](docs/reports/BE-03.md), [BE-04](docs/reports/BE-04.md), [BE-05](docs/reports/BE-05.md) | Reviewed team PRs and workflow templates, coordinated conflict fixes with owners, and reviews the release PR. | Tested database constraints carefully and gave specific review feedback that improved the team's work. |

The table lists task ownership, not completion. We keep task reports in the shared [`docs/reports/`](docs/reports/) folder and name them by task ID. This helps us document changes and lets our mentor find the relevant pull request and test evidence. The team worked well across roles: frontend tests checked how backend changes reached users, and review feedback led to fixes before merge.

## Architecture Summary

~~~mermaid
flowchart LR
    STAFF["Admin and employee"] --> BO["Backoffice · Flask"]
    BO --> DB[("SQLite")]
    BO -->|"Validate a product SKU"| CAT["External Product API"]
    VIS["Visitor"] --> WEB["Client Web Interface"]
    WEB -->|"POST /api/ask"| AI["AI Query Service"]
    AI -->|"Run the model"| OL["Ollama"]
    AI -->|"Call tools over MCP"| MCP["Product MCP Server"]
    MCP -->|"Read product details"| CAT
    MCP -->|"Read branch stock"| BO
~~~

| Component | Responsibility |
| --- | --- |
| [Backoffice](backoffice/) | Serves the staff pages and handles sign-in, employee accounts, and branch stock. It checks the user's role and takes the employee's branch from their account, not from the browser request. |
| [Database](backoffice/app/db/) | SQLite stores users, branches, and stock. A stock record uses both the branch ID and the product SKU, so the same product can have different quantities at different branches. Names, prices, and descriptions are not stored here. |
| [External Product API](https://github.com/hbtn-edu/hbntory-products-api) | Provides read-only catalog data. It does not store HBntory's stock quantities. |
| [Product MCP Server](product_mcp_server/) | Provides six read-only tools. The catalog tools read the Product API. The stock tools use the Backoffice's internal API and cannot change stock or access staff accounts. |
| [AI Query Service](ai_service/README.md) | Takes one question at a time. Google ADK and the Ollama model use the available tools to get data and write an answer. The service does not access SQLite directly. |
| [Client Web Interface](client_web/) | Sends the question to `POST /api/ask` and shows a waiting message, an answer, or an error. It does not send staff credentials. |

### Two Paths Through the System

1. **Staff path (read and write):** The admin or employee opens the Backoffice. Flask checks the session and role before reading or writing SQLite. An admin changes employee accounts; an employee changes stock only in their assigned branch.
2. **Visitor path (read only):** The public page sends a question to the AI Query Service. The service uses the model and MCP tools to read the catalog or stock data. Neither the visitor nor the MCP tools can change inventory.

### Staff Sequence 1: Sign-in by Role

The staff page gets a CSRF token before signing in. The server creates the session and the browser opens the workspace for the returned role. Visitors do not use this flow.

~~~mermaid
sequenceDiagram
    actor Staff
    participant Page as Sign-in page
    participant App as Flask Backoffice
    participant DB as SQLite
    Staff->>Page: Enter username and password
    Page->>App: GET /api/auth/csrf
    App-->>Page: CSRF token
    Page->>App: POST /api/auth/login with CSRF token
    App->>DB: Look up the user
    DB-->>App: Account, role and password hash if found
    App->>App: Check password and whether the account is active
    alt Valid credentials
        App-->>Page: Signed session cookie and user role
        Page-->>Staff: Open admin or employee workspace
    else Invalid credentials or inactive account
        App-->>Page: 401 Invalid credentials
        Page-->>Staff: Show sign-in error
    end
~~~

Evidence: [FE-01](docs/reports/FE-01.md) and [BE-02](docs/reports/BE-02.md).

The role is determined by Flask, not by a choice on the page. After sign-in, the browser uses the returned role to open the right workspace. Later requests still have to pass the server's permission checks.

### Staff Sequence 2: Admin Manages Employees

The Backoffice checks the session and the admin role. Only admins can load the full branch list. Disabling an account keeps its database record and does not remove stock.

~~~mermaid
sequenceDiagram
    actor Admin
    participant Page as Employee management page
    participant App as Flask Backoffice
    participant DB as SQLite
    Admin->>Page: Open employee management
    Page->>App: GET /api/users and GET /api/branches
    App->>DB: Check admin and read active employees and branches
    App-->>Page: Employees without password hashes and branch choices
    Admin->>Page: Save or deactivate an employee
    alt Create an account
        Page->>App: POST /api/users with CSRF token
        App->>DB: Save common account and assigned branch
    else Edit an account
        Page->>App: PATCH /api/users/id with CSRF token
        App->>DB: Update account fields after validation
    else Deactivate an account
        Page->>App: DELETE /api/users/id with CSRF token
        App->>DB: Set the account deactivation timestamp
    end
    App-->>Page: Return success or a validation error
    Page-->>Admin: Update the list or show what needs fixing
~~~

Evidence: [FE-02](docs/reports/FE-02.md) and [BE-03](docs/reports/BE-03.md). In the paths above, `id` is the employee ID.

For example, when an admin assigns an employee to another branch, the page sends the new branch ID and Flask updates the employee account. It does not move stock between branches. Lists never return password hashes.

### Staff Sequence 3: Employee Updates Stock

The server takes the employee's branch from the authenticated account, not the request. Adding stock validates the SKU against the catalog. Removing stock cannot take the quantity below zero.

~~~mermaid
sequenceDiagram
    actor Employee
    participant Page as Branch inventory page
    participant App as Flask Backoffice
    participant Catalog as Product API
    participant DB as SQLite
    Employee->>Page: Enter an SKU and quantity
    alt Add stock
        Page->>App: POST /api/stock/sku/add with CSRF token
        App->>App: Check role, assigned branch and quantity
        App->>Catalog: Validate SKU
        alt SKU found
            Catalog-->>App: Valid catalog SKU
            App->>DB: Add to stock for the assigned branch
            App-->>Page: Updated quantity
        else SKU not found or catalog unavailable
            Catalog-->>App: Lookup failed
            App-->>Page: Error without changing stock
        end
    else Remove stock
        Page->>App: POST /api/stock/sku/remove with CSRF token
        App->>App: Check role, assigned branch and quantity
        App->>DB: Subtract only if current quantity is enough
        alt Sufficient stock
            App-->>Page: Updated quantity
        else Insufficient stock
            App-->>Page: 409 Insufficient stock
        end
    end
    Page-->>Employee: Show the result
~~~

Evidence: [FE-03](docs/reports/FE-03.md) and [BE-04](docs/reports/BE-04.md). In the paths above, `sku` is the product SKU.

For example, removing five units when only four are available returns an error and leaves the quantity at four. If stock is updated successfully, a later visitor lookup reads the new quantity through the Backoffice's internal API.

### Visitor Sequence: From Question to Answer

~~~mermaid
sequenceDiagram
    actor V as Visitor
    participant W as Visitor page
    participant A as AI Query Service
    participant O as Ollama
    participant M as MCP Server
    participant P as Product API
    participant B as Backoffice
    V->>W: Enter a question
    W->>A: POST /api/ask
    A->>O: Send the question and tool descriptions
    O-->>A: Select a tool
    A->>M: Call the tool
    alt Product details
        M->>P: Read the catalog
        P-->>M: Product data or not found
    else Branch stock
        M->>B: Read stock through the internal API
        B-->>M: Branch quantities
    end
    M-->>A: Return the result
    A->>O: Pass the tool result to the model
    O-->>A: Write the answer
    A-->>W: Return the answer as JSON
    W-->>V: Show the answer
~~~

Some questions need more than one tool call. For example, availability requires checking the SKU in the catalog and reading its quantities from the Backoffice. See the [architecture](docs/ARCHITECTURE.md), [database design](docs/DATABASE.md), and [API contract](docs/API_CONTRACT.md). For shopping lists, the stock tool tries one branch for the whole list first. If none can fill it, it uses the first branch with enough stock for each product and reports any shortages. It does not minimize the number of branches or split quantities of a single product across branches.

**Example:** When a visitor asks how many `HB-LAP-1001` units are available in each branch, the catalog identifies the SKU and the Backoffice returns the quantities. The model puts those results into a sentence. It does not look up stock by reading SQLite itself.

### Data Model: Branches, Users, and Stock

A branch can have many employee accounts and stock records. An admin account has no branch. Each stock row belongs to one branch, and the branch ID plus SKU form the primary key. Product descriptions and other catalog details stay outside SQLite.

~~~mermaid
erDiagram
    BRANCHES |o--o{ USERS : assigns
    BRANCHES ||--o{ STOCK : holds
    BRANCHES {
        int id PK
        string name UK
        datetime created_at
    }
    USERS {
        int id PK
        string username UK
        string password_hash
        string role
        int branch_id FK
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }
    STOCK {
        int branch_id PK, FK
        string product_sku PK
        int quantity
        datetime created_at
        datetime updated_at
    }
~~~

Evidence: [database design](docs/DATABASE.md), [DB-01](docs/reports/DB-01.md), and [DB-02](docs/reports/DB-02.md).

Think of a stock row as an answer to one question: how many units of this SKU does this branch have? Hasa and Damam can each store a row for the same SKU. The catalog describes that SKU; SQLite stores the quantity for each branch.

## Repository Structure

This tree shows the main files and folders on `development`. The external Product API is maintained in a separate repository.

```text
hbntory-inventory-platform/
├── backoffice/                  # Staff application
│   ├── app/                     # Flask routes, pages, and database code
│   │   ├── __init__.py          # Creates the Flask application
│   │   ├── auth.py              # Sign-in, sign-out, and session endpoints
│   │   ├── permissions.py       # Server-side access checks
│   │   ├── admin_users.py       # Employee account management API
│   │   ├── branches.py          # Branch list API
│   │   ├── stock_routes.py      # Employee inventory API
│   │   ├── internal_api.py      # Read-only inventory API for MCP
│   │   ├── db/                  # SQLite setup, models, and stock operations
│   │   ├── templates/           # HTML templates served by Flask
│   │   │   ├── backoffice/login.html  # Staff sign-in page
│   │   │   ├── admin/users.html       # Admin employee management page
│   │   │   └── inventory/stock.html   # Employee branch inventory page
│   │   └── static/              # JavaScript and CSS for staff pages
│   │       ├── backoffice/      # Sign-in JavaScript and styles
│   │       ├── admin/           # Employee management JavaScript and styles
│   │       ├── inventory/       # Stock JavaScript and styles
│   │       └── css/             # Shared Backoffice styles
│   └── tests/                   # Python and JavaScript staff checks
├── client_web/                  # Public visitor interface
│   ├── index.html               # Question form and answer area
│   ├── ask.js                   # Form behavior and answer display
│   ├── ask-api.js               # Sends the question to POST /api/ask
│   ├── styles.css               # Visitor page styles
│   ├── serve_local.py           # Local server and API forwarding
│   ├── preview/                 # FE-00 mock-data preview
│   └── tests/                   # Visitor JavaScript and browser checks
├── product_mcp_server/          # Read-only tools for the AI service
│   ├── server.py                # Defines and serves the MCP tools
│   ├── product_api.py           # Reads the external catalog
│   ├── backoffice_api.py        # Reads stock through the internal API
│   └── test_client.py           # MCP client checks
├── ai_service/                  # Answers visitor questions
│   ├── app.py                   # Exposes POST /api/ask
│   └── agent.py                 # Connects the model to MCP tools
├── docs/                        # Requirements, design, and evidence
│   ├── API_CONTRACT.md          # Service requests and responses
│   ├── ARCHITECTURE.md          # System components
│   ├── DATABASE.md              # Database design
│   ├── DIAGRAMS.md              # System and data diagrams
│   ├── team-workflow.md         # Branch, review, and merge workflow
│   └── reports/                 # Task reports and test evidence
└── README.md                    # Project overview and setup
```

## Main Technical Decisions

| Decision | Why we chose it | Trade-off |
| --- | --- | --- |
| Flask serves the staff pages, and vanilla JavaScript calls REST endpoints. | The page code can focus on the user interface, and the server rules can be tested through the API. | The browser must handle waiting and errors, and the server still needs to check each protected request. |
| The visitor page uses REST rather than WebSockets. | Each question is independent and needs one request and one response. | The page waits for the full answer instead of displaying it as it is generated. |
| SQLite and SQLAlchemy store local inventory. | One service owns the writes, so a separate database server is not required. | SQLite has limited concurrent writes. Product details still depend on the external catalog. |
| The Backoffice uses Flask-Login sessions and CSRF protection. | Staff sign in to a single web app. The server decides what each role can access. | Requests that change state need a CSRF token, including the sign-in request before a session is established. |
| The agent calls MCP tools over Streamable HTTP and reads stock through an internal API. | The AI and MCP services run separately, and the agent has no direct database access or stock-write permission. | A new MCP connection is opened for each question. |

See the [decision records](docs/DECISIONS.md) for the alternatives the team considered.

## Testing & Quality Assurance

| Check | What was verified | Evidence |
| --- | --- | --- |
| Database tests | SQLite constraints: foreign keys, branch/SKU uniqueness, and non-negative stock. | [DB-02 report](docs/reports/DB-02.md) |
| API and service tests | Staff sign-in, employee management, stock rules, the internal stock API, MCP tools, and AI service responses. | [BE-02](docs/reports/BE-02.md), [BE-03](docs/reports/BE-03.md), [BE-04](docs/reports/BE-04.md), [BE-05](docs/reports/BE-05.md), [BE-06](docs/reports/BE-06.md), [BE-07](docs/reports/BE-07.md) |
| Backoffice browser checks | Admin and employee workflows were checked on the Backoffice cleanup branch before merge. | [Backoffice cleanup PR #22](https://github.com/k10alyhya/hbntory-inventory-platform/pull/22) |
| Visitor browser checks | After BE-07 merged, the FE-04 integration retest used live Ollama to verify stock lookup, unknown SKUs, changes made by an employee, handling of an Ollama outage, and regression checks. The later cleanup passed eight Node tests and browser checks with fixed API responses. Live Ollama was not rerun for the cleanup. | [FE-04 report](docs/reports/FE-04.md), [visitor cleanup PR #24](https://github.com/k10alyhya/hbntory-inventory-platform/pull/24) |

The [recorded QA-01 run](https://github.com/k10alyhya/hbntory-inventory-platform/blob/test/qa-01/tests/e2e/README.md) passed scenarios 1–9 (Backoffice). Scenarios 10–13 (visitor) were not run in that run. The separate FE-04 tests above do not count as a pass for those QA-01 scenarios. All 13 still need to run on the same release build.

### Test Plan and Completion Criteria

- **Unit and database checks:** Verify input handling and inventory constraints in isolation.
- **Integration checks:** Verify the API, database, external catalog, MCP tools, and AI service boundaries.
- **End-to-end and acceptance checks:** Use browser journeys to check the three roles. Run the complete acceptance set on one release build before handoff.

An **acceptance criterion** applies to one task, such as rejecting a withdrawal without changing stock. The team's **completion checks** apply to the whole change: run the relevant tests, record the actual results in the task report, and have the PR reviewed before merging. See the [team workflow](docs/team-workflow.md) for the process.

## Setup and Run

Use Bash on Linux or Windows with WSL. You need Git, Python 3.12, and Ollama for the local model. Keep each running service in a separate terminal. These instructions start the services locally; they are not production deployment steps.

### 1. Clone the Repositories and Run the Product API

From a folder where you want to keep both repositories:

~~~bash
git clone --branch development https://github.com/k10alyhya/hbntory-inventory-platform.git
git clone https://github.com/hbtn-edu/hbntory-products-api.git
cd hbntory-products-api
HBN_PRODUCTS_HOST=127.0.0.1 HBN_PRODUCTS_PORT=5001 python3 app.py
~~~

From another terminal, check that the catalog is running:

~~~bash
curl http://localhost:5001/health
~~~

### 2. Initialize the Database and Run the Backoffice

From the root of the `hbntory-inventory-platform` repository, run the commands below. They create the Backoffice environment and generate local secrets only if `.env` does not already exist. Keep any existing settings, and do not commit `.env` or the database file.

~~~bash
cd backoffice
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

if [ ! -e .env ]; then
  (
    umask 077
    printf 'SECRET_KEY=%s\nINTERNAL_API_TOKEN=%s\nPRODUCT_API_URL=http://localhost:5001\n' \
      "$(python -c 'import secrets; print(secrets.token_hex(32))')" \
      "$(python -c 'import secrets; print(secrets.token_hex(32))')" > .env
  )
fi

read -rsp "Choose a local admin password: " ADMIN_PASSWORD; echo
ADMIN_PASSWORD="$ADMIN_PASSWORD" python -m app.db.init_db
unset ADMIN_PASSWORD
flask --app app run --port 5000
~~~

On a new database, initialization creates the `admin` account, the Hasa and Damam branches, and sample stock. The password is stored as a hash. Running initialization again on an already initialized database does not create duplicate records. See the [database setup notes](backoffice/app/db/README.md).

### 3. Start Ollama and Download the Model

If Ollama is not running, start it with `ollama serve` in its own terminal. In another terminal, run:

~~~bash
ollama pull qwen2.5:7b
curl http://localhost:11434
~~~

The model runs locally. Allow time for the download and for the first response after starting it.

### 4. Run the Product MCP Server

From the HBntory repository root, in a new terminal:

~~~bash
cd product_mcp_server
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
[ -e .env ] || cp .env.example .env
~~~

In `product_mcp_server/.env`, set `INTERNAL_API_TOKEN` to the same value as in `backoffice/.env`. Keep both files local. Then start the server in that terminal:

~~~bash
python server.py
~~~

The local MCP endpoint is `http://127.0.0.1:8000/mcp`.

### 5. Run the AI Query Service

From the HBntory repository root, in a new terminal:

~~~bash
cd ai_service
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
[ -e .env ] || cp .env.example .env
flask --app app run --port 5002
~~~

Check the endpoint once before opening the visitor page:

~~~bash
curl -X POST http://127.0.0.1:5002/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"How many HB-LAP-1001 units are in each branch?"}'
~~~

See the [AI Query Service guide](ai_service/README.md) for model settings, request and response examples, and error behavior.

### 6. Run the Client Web Interface

From the HBntory repository root, in a new terminal:

~~~bash
python3 client_web/serve_local.py
~~~

The script serves the page locally and forwards `/api/ask` to the AI Query Service.

| Service | Local port |
| --- | --- |
| External Product API | `5001` |
| Backoffice | `5000` |
| Ollama | `11434` |
| MCP Server | `8000` |
| AI Query Service | `5002` |
| Client Web Interface | `8080` |

## Access the Backoffice

1. Open [Staff sign-in](http://127.0.0.1:5000/backoffice/login). Sign in as `admin` with the password you chose during database initialization.
2. Open the employee management page, create an employee account, and assign it to a branch. An admin can manage accounts but cannot change stock.
3. Sign out, then sign in as the employee. On the Staff workspace, select **Open branch inventory** to view, add, or remove stock for the assigned branch. A withdrawal greater than the current stock is rejected without changing the quantity.

## Use the Client Web Interface

Open [Public product lookup](http://127.0.0.1:8080/). Enter a question and select **Check stock**. The page shows a waiting message while it works and displays an error if the service is unavailable. You do not need to sign in.

Try these questions with the sample data:

1. `What are the details of HB-LAP-1001?`
2. `How many HB-LAP-1001 units are available in each branch?`
3. `What is in stock at Hasa?`
4. `Which branch can fill an order for 2 units of HB-LAP-1001 and 1 unit of HB-ACC-1212?`

With a fresh database, the second question should match the sample inventory: 10 units in Hasa and 4 in Damam. If an employee changes the stock, the result should reflect the updated quantities.

## Release & Handoff

The core staff and visitor features are merged into `development`, including [visitor integration #21](https://github.com/k10alyhya/hbntory-inventory-platform/pull/21), [Backoffice cleanup #22](https://github.com/k10alyhya/hbntory-inventory-platform/pull/22), and [visitor cleanup #24](https://github.com/k10alyhya/hbntory-inventory-platform/pull/24). The setup above is for local use. Before release, the team still needs to verify the final Compose setup and SQLite persistence, run the full acceptance checklist on that build, and review the release pull request from `development` to `main`.

- **Handoff:** [Project documentation](docs/README.md), [database setup notes](backoffice/app/db/README.md), [AI Service guide](ai_service/README.md), and [Notion delivery tracker](https://app.notion.com/p/HBntory-4346c4d4ca378146a2f2e24aa0267da8).
- **Live URL:** Not published yet.
- **Retrospective:** After handoff, review what helped the team work in parallel and what could improve the next integration and test cycle. No retrospective outcome is recorded here yet.

## Known Limitations

- The first response from the local Ollama model may exceed the page's 180-second timeout on a cold machine. Load the model and try a question before the demo.
- The service does not keep conversation history. Include the product or branch in each question. English questions with an exact SKU were the most consistent in local tests.
- A shopping-list answer may describe the requested quantity as if it were the branch's full stock. Ask directly about availability when you need the actual quantity.
- The setup above is for local use. It does not publish the application.
