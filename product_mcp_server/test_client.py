#!/usr/bin/env python3
"""Manually test the Product MCP Server tools through an MCP client."""
import asyncio
import os

from dotenv import load_dotenv
from fastmcp import Client

load_dotenv()

HOST = os.getenv("MCP_HOST", "127.0.0.1")
PORT = os.getenv("MCP_PORT", "8000")
MCP_URL = f"http://{HOST}:{PORT}/mcp"

# Shopping lists for find_branches_for_order (training stock):
# Hasa: HB-LAP-1001=10, HB-HDS-5301=25 | Damam: HB-LAP-1001=4, HB-ACC-1212=40
ORDER_ONE_BRANCH_HASA = [
    {"sku": "HB-LAP-1001", "quantity": 5},
    {"sku": "HB-HDS-5301", "quantity": 3},
]
ORDER_ONE_BRANCH_DAMAM = [
    {"sku": "hb-lap-1001", "quantity": 2},
    {"sku": "HB-ACC-1212", "quantity": 10},
]
ORDER_TWO_BRANCHES = [
    {"sku": "HB-HDS-5301", "quantity": 3},
    {"sku": "HB-ACC-1212", "quantity": 10},
]
ORDER_MISSING = [
    {"sku": "HB-LAP-1001", "quantity": 20},
]

CASES = [
    ("search_products", {"query": "laptop"}),
    ("search_products", {"query": "zzz"}),
    ("search_products", {"query": "  "}),
    ("get_product_details", {"sku": "HB-LAP-1001"}),
    ("get_product_details", {"sku": "HB-FAKE-0000"}),
    ("get_product_details", {"sku": "hb-lap-1001"}),
    ("get_product_details", {"sku": "../../../health"}),
    ("list_products", {}),
    ("list_products", {"limit": 3, "offset": 3}),
    ("list_products", {"limit": 1000}),
    ("list_products", {"limit": -5, "offset": -10}),
    ("get_product_availability", {"sku": "HB-LAP-1001"}),
    ("get_product_availability", {"sku": "hb-lap-1001"}),
    ("get_product_availability", {"sku": "HB-MON-2102"}),
    ("get_product_availability", {"sku": "HB-FAKE-0000"}),
    ("get_branch_stock", {"branch_name": "Hasa"}),
    ("get_branch_stock", {"branch_name": "  damam "}),
    ("get_branch_stock", {"branch_name": "Riyadh"}),
    ("find_branches_for_order", {"items": ORDER_ONE_BRANCH_HASA}),
    ("find_branches_for_order", {"items": ORDER_ONE_BRANCH_DAMAM}),
    ("find_branches_for_order", {"items": ORDER_TWO_BRANCHES}),
    ("find_branches_for_order", {"items": ORDER_MISSING}),
    ("find_branches_for_order", {"items": []}),
]


def short(data):
    """Return a one-line view of a tool result (max 150 characters)."""
    text = str(data)
    return text if len(text) <= 150 else text[:150] + "..."


async def main():
    """Connect to the server, list the tools, and run every case."""
    async with Client(MCP_URL) as client:
        print("Server:", client.server_info.name)
        tools = await client.list_tools()
        print("Tools:", [tool.name for tool in tools])

        for name, args in CASES:
            result = await client.call_tool(name, args)
            print(f"\n{name}({args})")
            print("  ->", short(result.data))


if __name__ == "__main__":
    asyncio.run(main())
