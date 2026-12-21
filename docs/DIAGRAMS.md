# HBntory — Diagrams (approved)
 
## 01 — Software architecture
 
```mermaid
flowchart TB
    BW[Backoffice Web]
    CW[Client Web]
    subgraph BO["Backoffice - Flask"]
        W[Web API]
        AU[Session Auth and Roles]
        LG[User and Stock Logic]
        I[Internal API]
        V[Token Validation]
        Q[Read-only Stock Queries]
        W --> AU
        AU -->|Authorized| LG
        I --> V
        V -->|Authorized| Q
    end
    subgraph AIS["AI Services"]
        A[AI Query Service]
        M[MCP Server]
        O[Ollama]
        A -->|MCP Tools| M
        A -->|LiteLLM| O
    end
    D[(SQLite)]
    P[Product Catalog API]
    BW -->|REST + Session Cookie| W
    CW -->|REST| A
    M -->|GET + Token| I
    M -->|GET| P
    LG -->|Read / Write| D
    LG -->|GET| P
    Q -->|Read-only| D
```
 
## 02 — Database schema (ERD)
 
```mermaid
erDiagram
    BRANCHES |o--o{ USERS : employs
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
        string role "admin or common"
        int branch_id FK "null only for admin"
        datetime created_at
        datetime updated_at
        datetime deleted_at "soft delete"
    }
    STOCK {
        int branch_id PK, FK
        string product_sku PK "SKU as returned by the API"
        int quantity "zero or more"
        datetime created_at
        datetime updated_at
    }
```
 
## 03 — Sequence: login by role
 
```mermaid
sequenceDiagram
    participant W as Browser
    participant B as Backoffice
    participant D as Database
    W->>B: 1. POST /api/auth/login {username, password}
    B->>D: 2. find user by username
    D-->>B: 3. user record (password_hash, role, deleted_at) or none
    B->>B: 4. not deleted? bcrypt check
    alt any check fails
        B-->>W: 401 Invalid credentials
    else all checks pass
        B->>B: 5. login_user (user_id in signed session)
        B-->>W: 200 {role} + HttpOnly session cookie
        W->>W: 6. open page by role
        Note over W: admin → users page<br/>common → own branch stock
    end
    Note over W,D: Client has no login, opens the chat page directly
```
 
## 04 — Sequence: admin
 
```mermaid
sequenceDiagram
    participant W as Browser
    participant B as Backoffice
    participant D as Database
    W->>B: 1. user request (session cookie)
    B->>D: 2. load user by session user_id
    D-->>B: 3. role + deleted_at
    alt no session, or user deleted
        B-->>W: 401 Unauthorized
    else not admin
        B-->>W: 403 Forbidden
    else admin
        alt list users
            B->>D: SELECT users
            B-->>W: 200 users (no hashes)
        else create + assign branch
            B->>B: validate + hash password
            B->>D: INSERT common + branch
            B-->>W: 201 Created
        else modify user
            B->>B: validate target and changes
            B->>D: UPDATE user info
            B-->>W: 200 OK
        else change password
            B->>B: hash new password (bcrypt)
            B->>D: UPDATE password_hash
            B-->>W: 200 OK
        else change branch
            B->>B: check branch exists
            B->>D: UPDATE branch_id
            B-->>W: 200 OK
        else soft delete
            B->>D: SET deleted_at = now
            B-->>W: 200 OK
        end
    end
    Note over W,D: Admin cannot manage stock: any stock request → 403
```
 
**Validation rules**
 
| Operation | Check |
|---|---|
| Create user | Username not taken (409), branch exists (404), role is always `common` |
| Modify user | Target exists (404) and is a common user (403 for admin) |
| Change password | New password hashed with bcrypt |
| Change branch | New branch exists (404) |
| Soft delete | Set `deleted_at`, stock is not deleted, admin cannot be deleted |
| List users | `password_hash` is never returned |
| Manage stock | Rejected with 403 |
 
## 05 — Sequence: common user
 
```mermaid
sequenceDiagram
    participant W as Browser
    participant B as Backoffice
    participant D as Database
    participant P as Product API
    W->>B: 1. stock request (session cookie)
    B->>D: 2. load user by session user_id
    D-->>B: 3. role + branch_id + deleted_at
    alt no session, or user deleted
        B-->>W: 401 Unauthorized
    else admin
        B-->>W: 403 Forbidden
    else common user
        Note over B,D: branch_id from the user record, never from the request
        Note over B,P: Product API is the catalog: any SKU it returns is valid
        alt add stock
            B->>B: validate qty (positive integer)
            alt invalid qty
                B-->>W: 400 Invalid quantity
            else valid qty
                B->>P: GET product by SKU
                alt product not found
                    B-->>W: 404 (stock not changed)
                else Product API down
                    B-->>W: 503 (stock not changed)
                else product found (discontinued included)
                    B->>D: add qty using the SKU returned by the API (atomic)
                    B-->>W: 200 new quantity
                end
            end
        else remove stock
            B->>B: validate qty (positive integer)
            alt invalid qty
                B-->>W: 400 Invalid quantity
            else valid qty
                B->>D: subtract only if enough (atomic)
                alt not enough
                    B-->>W: 409 Insufficient stock
                else enough
                    B-->>W: 200 new quantity
                end
            end
        else consult stock
            B->>D: get qty of SKU (0 is allowed)
            B->>P: get product name
            alt Product API down
                B-->>W: 200 qty + name unavailable
            else name found
                B-->>W: 200 qty + name
            end
        else list products
            B->>D: items with qty > 0
            B->>P: product names
            alt Product API down
                B-->>W: 200 list + names unavailable
            else names found
                B-->>W: 200 product list
            end
        end
    end
    Note over W,P: Another branch or user management → 403
```
 
## 06 — Sequence: client
 
```mermaid
sequenceDiagram
    participant W as Browser
    participant A as AI service
    participant M as MCP server
    participant B as Backoffice
    participant P as Product API
    W->>A: 1. POST /api/ask {question}
    A->>A: 2. check question (not empty, max 500 characters)
    alt invalid question
        A-->>W: 400 invalid_question
    else model or MCP server not reachable
        A-->>W: 503 ai_unavailable
    else valid question
        opt visitor gave a product name, not a SKU
            A->>M: 3. search_products(term)
            M->>P: GET search
            P-->>M: results
        end
        A->>M: 4. call tool (agent chooses)
        alt product details
            M->>P: GET product
            P-->>M: details or not found
        else stock, branch or shopping list
            M->>B: GET /internal/... + token
            B-->>M: quantity per branch
            M->>P: GET product names
            P-->>M: names
        else service down
            M-->>A: error: unavailable
        end
        M-->>A: 5. tool result
        A->>A: 6. answer only from tool results
        A-->>W: 7. 200 {answer}
    end
    Note over W,P: No login · AI never touches the database · never invents data
```
 
