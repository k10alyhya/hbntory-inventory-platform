#!/usr/bin/env python3
"""Product MCP Server: exposes the Product API to the AI agent as tools."""
import os
from urllib.parse import quote

from dotenv import load_dotenv
from fastmcp import FastMCP


from product_api import get_json

load_dotenv()

MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")
MCP_PORT = int(os.getenv("MCP_PORT", "8000"))

# mask_error_details hides internal details of unexpected errors
mcp = FastMCP("Product MCP Server", mask_error_details=True)
PUBLIC_FIELDS = ("sku", "name", "description", "category", "brand",
                 "unit_price", "currency", "discontinued", "tags")


def public_product(product):
    """Keep only the product fields a public visitor may see."""
    return {key: product.get(key) for key in PUBLIC_FIELDS}


def normalize_sku(sku):
    """Return the SKU in the stored form: no spaces, upper case."""
    return sku.strip().upper()


@mcp.tool
def get_product_details(sku: str) -> dict:
    """Get the full catalog details of one product by its SKU.

    Args:
        sku: The exact product SKU, for example "HB-LAP-1001".

    Returns:
        {"found": True, "product": {...}} if the product exists,
        {"found": False} if no product has this SKU,
        or {"error": ..., "message": ...} if the Product API is unavailable.
    """
    sku = normalize_sku(sku)
    status, data = get_json(f"/api/v1/products/{quote(sku, safe='')}")
    if status is None:
        return data
    if status == 404:
        return {"found": False}
    if status != 200:
        return {"error": "product_api_unavailable",
                "message": "The Product API returned an error."}
    return {"found": True, "product": public_product(data)}


@mcp.tool
def search_products(query: str) -> dict:
    """
    Search the product catalog by name, SKU, description or tag.

    Use this first when the visitor gives a product name or a keyword,
    then use get_product_details with the exact SKU.

    Args:
        query: A short keyword, for example "laptop" or "keyboard".

    Returns:
        {"found": True, "products": [...]} with the matching products,
        {"found": False, "products": []} if nothing matches,
        or {"error": ..., "message": ...} if the Product API is unavailable.
    """
    query = query.strip()

    if not query:
        return {"found": False, "products": []}

    status, data = get_json("/api/v1/products/search", params={"q": query})
    if status is None:
        return data
    if status != 200:
        return {"error": "product_api_unavailable",
                "message": "The Product API returned an error."}

    products = [public_product(product) for product in data["results"]]

    return {"found": len(products) > 0, "products": products}


if __name__ == "__main__":
    mcp.run(transport="http", host=MCP_HOST, port=MCP_PORT)
