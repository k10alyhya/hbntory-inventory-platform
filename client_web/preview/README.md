# HBntory frontend preview

Vanilla HTML, CSS and JavaScript, with sample data. No build or framework is required.

From the repository root:

```sh
python -m http.server 8000
```

- Staff UI: http://localhost:8000/client_web/preview/
- Public lookup: http://localhost:8000/client_web/preview/#lookup
- Employee demo: `noor.h` / `demo1234`
- Administrator demo: `admin` / `demo1234`

Staff and stock changes are kept in memory for the demo and reset on reload. Only the theme preference survives a reload. Never enter a real password. The login, answers and role restrictions in this preview are simulations, not a security boundary.

Based on the [HBntory Figma design](https://www.figma.com/design/6C4dNFmuVuudovfmZORb6Q?node-id=1-16). Light and dark colors are documented in `styles.css`, and the small Figma SVGs are local to the preview.

## Integration still pending

- Move or adapt the staff HTML for Flask once template/static routing is agreed.
- Replace the preview's in-memory state with the agreed Flask API, including login, current user, logout and CSRF token delivery. Flask will enforce access and branch permissions.
- Replace the lookup simulator with the actual public AI endpoint. The preview does not generate an optimized split order plan.
- Confirm deployed routes and verify staff and public flows against the running services.

## Where to start in the code

- `index.html` is the browser entry point. Opening it after extracting the ZIP works without a server.
- `styles.css` controls the layout, colors and dark mode.
- `app.js` renders the screens, handles form events and calls an asynchronous data source.
- `mock-data.js` supplies that data source for the preview. It owns the fake sign-in, catalog fixtures, stock and employee data, and lookup answers.

### Connecting Flask later

Keep the same data-source methods and add a Flask-backed implementation once the team confirms the actual routes and payloads. These are **frontend methods**, not proposed API routes.

| UI feature | Data-source methods |
| --- | --- |
| Staff sign-in and session | `login`, `currentUser`, `logout` |
| Stock table and quantity forms | `inventory`, `adjustStock` |
| Employee management | `staffDirectory`, `saveEmployee`, `deactivateEmployee` |
| Public lookup | `ask` |

Start by connecting sign-in and current user: verify a real employee lands on their assigned branch, a real admin lands on user management, and a refresh restores a valid session. Confirm Flask's CSRF delivery before sending a state-changing request. Keep branch authorization, quantities and permissions enforced on the server. When mapping a real catalog, confirm where the Add stock picker gets products with no stock row.

For a local check of the data source: `node --test client_web/preview/tests/mock-data.test.cjs`.

### Check a SKU in the employee screen

Type an exact SKU in the stock search and select **Check SKU** (or press Enter).
`HB-CBL-2120` is in the demo catalog but starts with zero stock at Riyadh North.
`HB-X-0000` is not in the demo catalog. A found product can be restocked right
from the lookup result. The lookup adapter method is `lookupSku`; confirm the
actual Flask endpoint and its not-found response before integration.
