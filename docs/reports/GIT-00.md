# GIT-00 — Repository setup

**Report by Khaled**

- Notion card: [GIT-00](https://app.notion.com/p/42d6c4d4ca3781fcb8a8cbc3d4294e4a)
- Pull request: [#1](https://github.com/k10alyhya/hbntory-inventory-platform/pull/1) — `chore/project-skeleton` → `main`
- Merged commit: [`1ac4638`](https://github.com/k10alyhya/hbntory-inventory-platform/commit/1ac46389c7e7f19f457bb1a1ef80198a78dc51b8)
- Started: 1 December 2026 (initial commit `99223cb`)
- Completed: 3 December 2026
- Report submitted: 21 December 2026

## Scope

Create the shared repository and the folder layout from the project brief, so each teammate can start a task on its own folder without conflicts.

In scope: the folders, `.gitignore`, `.env.example` and a first README.
Out of scope: the `development` branch, branch protection and templates (done later in [GIT-01](GIT-01.md)), and the setup instructions (part of BE-08).

## Implementation

PR #1 added 10 files, 39 lines:

| Path | Purpose |
| --- | --- |
| `backoffice/` (`app/static`, `app/templates`, `tests`) | Flask Backoffice: users, branches, stock |
| `product_mcp_server/` | MCP server for the Product API |
| `ai_service/` | AI Query Service |
| `client_web/` | Public question page |
| `docs/` | Architecture, decisions, diagrams |
| `.gitignore` | Keeps secrets and local files out of Git: `.env`, `venv/`, `.venv/`, `__pycache__/`, `*.pyc`, `*.db`, `.DS_Store` |
| `.env.example` | Variable names only, with `change_me` values |
| `README.md` | Project name, team and folder structure |

The layout follows the repository structure suggested in the project brief. Empty folders hold a `.gitkeep` file, because Git does not track empty folders.

`.gitignore` lists `.env` but not `.env*`, so `.env.example` stays tracked while the real `.env` never is. `*.db` keeps the local SQLite file out of Git.

The first `.env.example` used MySQL settings. The team switched to SQLite on 3 December, and the file was updated later (BE-02 #9, then the Docker work).

## Verification

| Case | Steps | Expected | Actual | Result |
| --- | --- | --- | --- | --- |
| Files added by PR #1 | `git show --stat 1ac4638` | 10 files: folders, `.gitignore`, `.env.example`, `README.md` | 10 files, 39 insertions | Pass |
| `.env` is ignored | `touch .env && git check-ignore .env` | Prints `.env` | Prints `.env` | Pass |
| `.env` never committed | `git log --all --format=%h -- .env` | No output | No output | Pass |
| `.env.example` is tracked | `git log --format=%h -- .env.example` | At least one commit | `1ac4638` (PR #1) and later updates | Pass |

Checked on 21 December 2026 on a fresh clone of `development`.

## Evidence

- [PR #1](https://github.com/k10alyhya/hbntory-inventory-platform/pull/1) and its merged commit [`1ac4638`](https://github.com/k10alyhya/hbntory-inventory-platform/commit/1ac46389c7e7f19f457bb1a1ef80198a78dc51b8).
- The folder layout is still the base of `development` today: every later task added its code inside these folders.

## Limits and dependencies

- The README said "Setup instructions coming soon." Setup and run steps belong to BE-08.
- PR #1 targeted `main`, because `development` did not exist yet. From GIT-01 on, every task branch targets `development`.
