# End-to-End Tests

**What this tests:** the 13 HBntory user stories through Playwright and Chromium. Stories 1–9 run against genuine staff pages, Flask, and temporary SQLite. A controlled test catalog is substituted for the external catalog in those runs. Stories 10–13 run only against the separately started local visitor stack; they do not fake an Ollama answer and do not accept a production URL.

## Run

Use Python 3.12 and a separate app checkout containing FE-04. The tests are kept on an unrelated branch, so point the runner at the app rather than copying app files here. On PowerShell, for example, set `$env:HBNTORY_APP_ROOT = "C:\path\to\app-checkout"`. On Bash, use `export HBNTORY_APP_ROOT=/path/to/app-checkout`.

From the test branch checkout, with a test Python virtual environment active:

```sh
python -m pip install -r "$HBNTORY_APP_ROOT/backoffice/requirements.txt" pytest playwright
python -m playwright install chromium
python -m pytest -q -rs tests/e2e
```

In PowerShell, use `"$env:HBNTORY_APP_ROOT/backoffice/requirements.txt"` in the install command. For an existing Chromium binary, set `CHROMIUM` to its path. For the optional visitor cases, follow the app's `ai_service/README.md` from a disposable app copy, start `client_web/serve_local.py`, and set `HBNTORY_QA_VISITOR_URL=http://127.0.0.1:8080`. Use fixture stock: Hasa 10 and Damam 4 for `HB-LAP-1001`, and a Damam supply of `HB-ACC-1212` sufficient for the shopping list.

## Observed results

Tested app snapshot: proposed merge `f2c4532` (FE-04 `2e74ef8` on `development` `f135794`). This is not the final deployment acceptance run.

| Story | Expected | Actual | Result |
| --- | --- | --- | --- |
| 1. Admin signs in | Wrong password rejected, valid admin sees management link | 401 on wrong password; management link appeared after valid sign-in | Pass |
| 2. Admin lists employees | Employee list and branches are visible without passwords | Hasa and Damam employees displayed; fixture password absent | Pass |
| 3. Admin creates employee | New user appears at the chosen branch | `qa-new` appeared at Hasa | Pass |
| 4. Admin updates employee | The updated branch appears in the list | Employee moved from Hasa to Damam | Pass |
| 5. Admin disables employee | Account leaves the active list; stock is retained | Account disappeared and Hasa stock stayed 10 | Pass |
| 6. Employee signs in | Valid account signs in; disabled account is denied | Valid sign-in succeeded; disabled sign-in returned 401 | Pass |
| 7. Employee adds stock | Quantity rises from 10 to 13 in Hasa only | Browser showed 13; SQLite had Hasa 13 and Damam 4 | Pass |
| 8. Employee removes stock | Removing 2 succeeds; taking 9 from the remaining 8 is denied | Browser showed 8, then displayed the insufficient-stock message | Pass |
| 9. Employee sees only their branch | Hasa is shown; Damam-only cable is absent | Hasa laptop count was 10 and cable was not listed | Pass |
| 10. Visitor asks about product details | Known SKU gives relevant product data; unknown SKU is reported missing | This suite was not run against the local visitor stack | Not run |
| 11. Visitor asks where stock is available | Hasa 10 and Damam 4 from the fixture database | This suite was not run against the local visitor stack | Not run |
| 12. Visitor asks about a branch | Known branch returns its stock; unknown branch is reported missing | This suite was not run against the local visitor stack | Not run |
| 13. Visitor submits a shopping list | Recommend a branch that can fill the list; explain a shortage | This suite was not run against the local visitor stack | Not run |

The earlier [FE-04 retest](https://github.com/k10alyhya/hbntory-inventory-platform/blob/2e74ef8eaa0136034143ee3c954e608e6c2ac367/docs/reports/FE-04.md) is separate evidence, not a pass for these four QA-01 tests. The final integrated acceptance run still needs the team's combined service setup.
