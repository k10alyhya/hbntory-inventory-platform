# Integration Tests

**What this tests:** the Flask routes, authentication, and actual SQLAlchemy/SQLite changes together. Functions in `fixtures.py` build a unique temporary database per test, with two branches and generated test accounts. The external catalog lookup is a controlled stand-in in this suite. Production data, URLs, and credentials are not used.

**Run:** Set `HBNTORY_APP_ROOT` to a separate app checkout. Install its `backoffice/requirements.txt` and `pytest` in a test virtual environment. Run from the test branch checkout:

```sh
python -m pytest -q tests/integration
```

| Case | Expected | Observed on app snapshot `f2c4532` |
| --- | --- | --- |
| Add 3 at the employee's branch | Hasa 10 → 13 persists; Damam remains 4 | Passed: 13 and 4 in SQLite |
| Remove more than available | HTTP 409; both branches unchanged | Passed: 10 and 4 remained |
| Create an employee | HTTP 201; stored password is a valid hash; response does not contain the password or hash | Passed |
| Disable an employee | The employee can no longer sign in, but existing stock is retained | Passed: subsequent sign-in 401; Hasa stock stayed 10 |
