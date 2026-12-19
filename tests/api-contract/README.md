# API Contract Test: Happy Paths and Exploratory Cases

**What this tests:** exact requests against the app's local Flask test client, using the same disposable database and fake catalog as the integration suite. No requests go to a deployed site. Happy paths assert documented results. Exploratory cases check plausible variations; when the contract is silent, we check for a controlled response and record the actual outcome without turning it into a new contract rule.

**Run:** Set `HBNTORY_APP_ROOT` to a separate app checkout and install the app's Backoffice dependencies and `pytest`. Run:

```sh
python -m pytest -q -s tests/api-contract
```

## Five happy paths

| Request | Expected | Observed on app snapshot `f2c4532` |
| --- | --- | --- |
| GET `/api/health` | 200 and `status: ok` | 200, `ok` |
| POST `/api/auth/login` with the fixture admin | 200 and admin role | 200, `admin` |
| GET `/api/auth/me` as the fixture employee | 200 and assigned branch Hasa | 200, Hasa |
| GET `/api/users` as the fixture admin | 200, employee list without password hashes | 200, two fixture employees, no hashes |
| GET `/api/stock/HB-LAP-1001` as the fixture employee | 200 and quantity 10 | 200, 10 |

## Five exploratory cases

| Request or variation | Expected or observation goal | Observed on app snapshot `f2c4532` |
| --- | --- | --- |
| Stock SKU in lowercase | Does the response normalize it to the catalog's SKU? | 200, canonical `HB-LAP-1001`, 10 |
| Known catalog SKU with no row in Hasa | Known item returns zero, not not-found | 200, quantity 0 |
| Unrecognized SKU in the fixture catalog | A structured not-found response | 404, `product_not_found` |
| Add a trailing slash to `/api/health` | Observe exact route handling; no server error | 404, `not_found` |
| Add an extra query parameter to `/api/health` | Observe how a route with no query arguments responds | 200, `status: ok` |

References: [Microsoft Learn: testing a web API](https://learn.microsoft.com/azure/architecture/best-practices/api-implementation) and [ISTQB: exploratory testing](https://glossary.istqb.org/en_US/term/1261). These are repeatable cases based on exploration, not a random scan.
