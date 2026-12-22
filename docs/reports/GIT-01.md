# GIT-01 — Branch protection and team templates

**Report by Arwa**

- [Notion task](https://app.notion.com/p/42d6c4d4ca37815eb732e2e013108614)
- [Pull request #5](https://github.com/k10alyhya/hbntory-inventory-platform/pull/5): `docs/team-workflow` → `development`.
- Protection verified: 5 December 2026.
- Status at upload: protection active; pull request under review.

## What changed

- Created `development` from the current `main` and started this task on `docs/team-workflow` from `development`.
- Added the [workflow](../team-workflow.md), [PR template](../../.github/PULL_REQUEST_TEMPLATE.md), and [task report template](../report-template.md). New task branches use the feature or task name, not the contributor name.
- The repository owner enabled protection for `main` and `development`. The rules require a PR and one approval, dismiss stale approvals after new reviewable commits, and block branch deletion and force pushes.

## Verification

Checked the active rules reported by GitHub for [main](https://api.github.com/repos/k10alyhya/hbntory-inventory-platform/rules/branches/main) and [development](https://api.github.com/repos/k10alyhya/hbntory-inventory-platform/rules/branches/development). Both showed the same ruleset and one required approval. No direct push, deletion, or merge was attempted as a test.

![Active ruleset covering main and development](assets/GIT-01/ruleset-saved.jpg)

Saved ruleset targeting both branches.

![Pull request rule requires one approval](assets/GIT-01/required-review.jpg)

One approval is required before merging.

![PR 5 targets development](assets/GIT-01/pr-5-target.jpg)

The PR header shows this task going from its own branch into `development`. The older frontend preview PR was not changed by this task.
