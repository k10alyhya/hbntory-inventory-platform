# Running the Product API locally

The backoffice checks SKUs against the academy Product API. You only need it
for manual testing (curl or the UI). The automated tests (`pytest`) use a
fake catalog and do not need Docker.

## Requirements

- Docker Desktop (or Docker Engine with the compose plugin)
- Access to the academy repo: https://github.com/hbtn-edu/hbntory-products-api

## Start

```bash
git clone https://github.com/hbtn-edu/hbntory-products-api.git
cd hbntory-products-api
docker compose up -d
```

The service is published on port **5001** of your machine.

## Check it works

```bash
curl -s http://localhost:5001/health
curl -s http://localhost:5001/api/v1/products/HB-LAP-1001
curl -s http://localhost:5001/api/v1/products/NOPE-0000
```

Expected: a health answer, a product JSON with `name`, and a 404
`not_found` for the unknown SKU.

### List the catalog

```bash
curl -s "http://localhost:5001/api/v1/products?limit=3&offset=3"
```

Returns one page of the catalog:

```json
{ "count": 39, "limit": 3, "offset": 3, "results": [ ... ] }
```

| Parameter | Default | Meaning |
|---|---|---|
| `limit` | 20 | Products per page (the API caps it at 100) |
| `offset` | 0 | How many products to skip (next page = `offset + limit`) |

`count` is the total number of catalog products, not the page size. This is
**catalog data only**: it says nothing about stock in our branches. The
results include supplier fields; the MCP tool `list_products` removes them.

Useful query parameters for testing:

| Parameter | Effect |
|---|---|
| `?force_error=true` | Returns 503 `supplier_unavailable` |
| `?simulate_delay_ms=N` | Delays the answer by N milliseconds |

## Connect the backoffice

The backoffice reads `PRODUCT_API_URL` (default `http://localhost:5001`)
and `PRODUCT_API_TIMEOUT` (default 5 seconds). If your port is different:

```bash
export PRODUCT_API_URL=http://localhost:5001
```

## Stop

```bash
docker compose down
```

## Troubleshooting

- **Port 5001 already used**: another container is holding it. Run
  `docker ps`, stop the extra ones, then `docker compose up -d` again.
- **Several containers with random names** (from repeated `docker run`):
  delete them in Docker Desktop and keep only the one started by compose.
- **Backoffice shows `name_available: false`**: the Product API is stopped
  or `PRODUCT_API_URL` points to the wrong port.
