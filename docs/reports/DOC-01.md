# DOC-01 — Task 0 and Task 1 documentation

**Report by Khaled**

- Notion card: [DOC-01](https://app.notion.com/p/42d6c4d4ca3781009d6dc0ef6f20d57a)
- Pull request: [#3](https://github.com/k10alyhya/hbntory-inventory-platform/pull/3) — `docs/task-0-and-1` → `main`
- Merged commit: [`c6956af`](https://github.com/k10alyhya/hbntory-inventory-platform/commit/c6956af)
- Completed: 5 December 2026
- Report submitted: 21 December 2026

## Scope

Write down the team's design before any feature code: the architecture, the main decisions with their trade-offs, the database, the diagrams, the user stories and the MVP plan. Every later task builds on these files.

Out of scope: the API contract. Its first draft was removed from PR #3 and added later by Abdulrahman in BE-01 ([#7](https://github.com/k10alyhya/hbntory-inventory-platform/pull/7)).

## Implementation

PR #3 added 7 files under `docs/`, 585 lines in total:

| File | Contents |
| --- | --- |
| [README.md](../README.md) | Index of the documentation |
| [ARCHITECTURE.md](../ARCHITECTURE.md) | Services and their jobs, how they talk (`/api/*` with a session, `/internal/*` with a token), who owns which data, how the AI reaches products and stock |
| [DECISIONS.md](../DECISIONS.md) | Decision records D1 to D8, each with the options, the main benefit and the main trade-off |
| [DATABASE.md](../DATABASE.md) | Tables `branches`, `users`, `stock`, their constraints, validation rules and initial data |
| [DIAGRAMS.md](../DIAGRAMS.md) | 6 Mermaid diagrams: architecture, ERD, and sequences for login, admin, common user and visitor |
| [USER_STORIES.md](../USER_STORIES.md) | Stories for the admin, the common user and the visitor, plus rules for everyone |
| [MVP.md](../MVP.md) | What to build first (phases 1 to 6), what to leave for later, optional features, known limits |

The decisions that answer the questions in the project brief:

| Question | Decision |
| --- | --- |
| Client to AI: REST or WebSocket | D2: REST, one endpoint `POST /api/ask`, because each question is independent |
| How the AI reaches stock | D4: our own read-only MCP tools calling a Backoffice internal API with a token, not database access and not MCP Toolbox (least privilege) |
| Authentication | D5: session cookies with Flask-Login, plus CSRF tokens |
| Password hashing | D6: bcrypt, with why plain SHA256 is not enough |
| Database | D7: SQLite through SQLAlchemy |
| Product identifier | D8: the SKU from the Product API |

Two decisions changed during the review of PR #3 and are recorded in its commits: authentication moved from JWT to Flask-Login (`docs: switch authentication from JWT to Flask-Login`), and the API contract draft was moved out of the PR.

## Verification

| Case | Steps | Expected | Actual | Result |
| --- | --- | --- | --- | --- |
| Files added by PR #3 | `git show --stat c6956af` | 7 documents under `docs/` | 8 files (7 documents and `.gitkeep`), 585 insertions | Pass |
| Index links work | Open every link in `docs/README.md` | Every file exists | All 7 files found | Pass |
| Diagrams render | Open `docs/DIAGRAMS.md` on GitHub | 6 diagrams shown, no Mermaid errors | 6 diagrams render | Pass |
| Code follows the decisions | Compare D2, D4, D5, D6, D7 with `development` | Same choices in the code | `POST /api/ask` (BE-07), `/internal/*` with a Bearer token (BE-05), Flask-Login and CSRF (BE-02), bcrypt, SQLite (DB-01) | Pass |

Checked on 21 December 2026 on `development`.

## Evidence

- [PR #3](https://github.com/k10alyhya/hbntory-inventory-platform/pull/3) and its merged commit [`c6956af`](https://github.com/k10alyhya/hbntory-inventory-platform/commit/c6956af).
- The decisions are reused in later reports and in the final presentation (architecture and decisions slides).

## Limits and dependencies

- These documents describe the plan from 5 December. Two points in D3 and D4 are not fully built: the Backoffice logs a request ID on `/internal/*`, but the MCP server does not send one yet, so tool calls are not traced across services.
- D4 planned to start the MCP stock tools on a mock. The final tools call the real internal API (BE-05, BE-06 #19).
- PR #3 targeted `main`, because `development` did not exist yet (it was created in GIT-01).
