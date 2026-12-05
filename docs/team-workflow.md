# HBntory team workflow

1. Read the task code, acceptance criteria, deadlines and dependencies in Notion.
2. Start from the latest `development`. Name the branch after the task, in lowercase with hyphens and a type prefix. Do not use a person's name.
3. Implement and test the task. Once the work is verified, write `docs/reports/TASK-XX.md` and store screenshots in `docs/reports/assets/TASK-XX/`. Record actual results, not planned tests.
4. The task branch owner opens a PR into `development`. Include the task code, Notion link, what changed, and how to verify it. Put the PR in Notion's work link field.
5. Abdulrahman reviews the code and coordinates conflicts with the affected owners. When he owns the branch, Arwa provides the independent approval if required. Make review fixes on the same task branch.
6. Khaled manages branch protection and merges reviewed PRs. After the report is on GitHub, put a direct link to the merged report file in Notion's evidence field, not a repository or PR link.
7. Keep `main` for the release. After an end-to-end check from a clean checkout, Arwa opens the release PR from `development` to `main`, Abdulrahman reviews, and Khaled merges.

## Branch examples
- `docs/team-workflow` — GIT-01
- `feature/backoffice-login-ui` — FE-01
- `feature/admin-users-ui` — FE-02
- `feature/employee-stock-ui` — FE-03
- `feature/public-ask-ui` — FE-04
- `test/db-constraints` — DB-02

Branch protection is a separate repository setting. Do not mark it complete until both branches have been checked.
