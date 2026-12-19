# Unit Tests

**What this tests:** one HBntory function at a time. The frontend uses a fake `fetch`. The backend and data-layer cases call pure functions directly. There is no browser, HTTP request, Flask server, or database connection in this suite.

**Run from the test branch checkout:** Set `HBNTORY_APP_ROOT` to a separate HBntory app checkout containing FE-04. Use Node.js 18+ and Python 3.12. Install the app's `backoffice/requirements.txt` into a test virtual environment and install `pytest`.

```sh
node --test tests/unit/frontend.test.cjs
python -m pytest -q tests/unit
```

| Code under test | Expected | Observed on app snapshot `f2c4532` |
| --- | --- | --- |
| Frontend: `askStock` | Blank input rejects without a request; valid input trims and returns the answer; service 503 maps to `unavailable` | 3 passed; all requests used a fake dependency |
| Backend: `clean_username` | Trims valid text and rejects short or non-text values with `invalid_input` | 3 passed |
| Data: `check_quantity` | Accepts positive integers; rejects zero, negative, boolean, text, and decimal values | 6 passed, with no SQLite connection |
