#!/usr/bin/env python3
"""Product MCP Server: exposes the Product API to the AI agent as tools."""
import os
from urllib.parse import quote

from dotenv import load_dotenv
from fastmcp import FastMCP

from backoffice_api import get_internal
from product_api import get_json

load_dotenv()

MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")
MCP_PORT = int(os.getenv("MCP_PORT", "8000"))

# mask_error_details hides internal details of unexpected errors
mcp = FastMCP("Product MCP Server", mask_error_details=True)
PUBLIC_FIELDS = ("sku", "name", "description", "category", "brand",
                 "unit_price", "currency", "discontinued", "tags")

MAX_LIST_LIMIT = 20


# دالة مساعدة (بدون @mcp.tool): النموذج ما يشوفها ولا يناديها
def public_product(product):
    """Keep only the product fields a public visitor may see."""
    # dict comprehension: لكل اسم في PUBLIC_FIELDS ناخذ قيمته من المنتج
    # .get ترجع None لو الحقل مو موجود بدل ما تطلع KeyError
    return {key: product.get(key) for key in PUBLIC_FIELDS}


# دالة مساعدة: توحّد شكل الـ SKU (" hb-lap-1001 " تصير "HB-LAP-1001")
def normalize_sku(sku):
    """Return the SKU in the stored form: no spaces, upper case."""
    return sku.strip().upper()


# @mcp.tool يسجل الدالة كأداة: الاسم من اسم الدالة، والوصف من الـ docstring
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
    # quote يحوّل الرموز الخطيرة (زي / في ../) لشكل آمن،
    #  فما نقدر نطلع لرابط ثاني
    status, data = get_json(f"/api/v1/products/{quote(sku, safe='')}")
    # None = ما وصلنا للـ API (طافي أو بطيء)، و get_json جهزت رسالة الخطأ
    if status is None:
        return data
    # 404 = المنتج مو موجود. هذا مو خطأ، فنرجع found: False
    if status == 404:
        return {"found": False}
    # أي رد ثاني غير 200 = الـ API رد بخطأ (مثلاً 503)
    if status != 200:
        return {"error": "product_api_unavailable",
                "message": "The Product API returned an error."}
    # نجاح: نرجع الحقول العامة بس
    return {"found": True, "product": public_product(data)}


@mcp.tool
def search_products(query: str) -> dict:
    """Search the product catalog by name, SKU, description or tag.

    Use this first when the visitor gives a product name or a keyword,
    then use get_product_details with the exact SKU.

    Args:
        query: A short keyword, for example "laptop" or "keyboard".

    Returns:
        {"found": True, "products": [...]} with the matching products,
        {"found": False, "products": []} if nothing matches,
        or {"error": ..., "message": ...} if the Product API is unavailable.
    """
    # نشيل المسافات من الأطراف
    query = query.strip()

    # بحث فاضي: نرجع على طول بدون ما نكلم الـ API
    if not query:
        return {"found": False, "products": []}

    # params يحط ?q=... في الرابط بشكل آمن (httpx يرمّز الرموز الخاصة)
    status, data = get_json("/api/v1/products/search", params={"q": query})
    if status is None:
        return data
    if status != 200:
        return {"error": "product_api_unavailable",
                "message": "The Product API returned an error."}

    # list comprehension: ننظف كل منتج في results بـ public_product
    products = [public_product(product) for product in data["results"]]

    # found = True لو فيه منتج واحد على الأقل
    return {"found": len(products) > 0, "products": products}


@mcp.tool
def list_products(
    limit: int = 20,
    offset: int = 0,
) -> dict:
    """List products from the catalog, one page at a time.

    Use this when the visitor asks what products exist, without a keyword.
    This is the catalog only, not stock. Use a stock tool to check
    availability.

    Args:
        limit: How many products to return (1 to 20).
        offset: How many products to skip, to get the next page.
    """
    # limit و offset يكتبها النموذج، فما نثق فيها ونحدّها في الكود
    # min = سقف (ما يزيد عن 20)، max = أرضية (ما ينزل تحت 1)
    limit = max(1, min(limit, MAX_LIST_LIMIT))
    # ما فيه تخطّي بالسالب
    offset = max(0, offset)

    # "limit" بين علامتين = اسم البارامتر في الـ API،
    # و limit بدون علامات = الرقم اللي حسبناه
    status, data = get_json("/api/v1/products",
                            params={"limit": limit, "offset": offset})

    # ما وصلنا للـ API
    if status is None:
        return data
    # الـ API رد بخطأ. (ما فيه 404 هنا: القائمة ما تقول "ما لقيت")
    if status != 200:
        return {"error": "product_api_unavailable",
                "message": "The Product API returned an error."}

    # ننظف كل منتج: نشيل id والمورد والوزن
    products = [public_product(product) for product in data["results"]]

    # total = count من الـ API = عدد الكتالوج كله (مو بس هالصفحة)
    # نرجع limit و offset بعد التصحيح، عشان النموذج يعرف يطلب الصفحة الجاية
    return {"found": len(products) > 0, "total": data["count"],
            "limit": limit, "offset": offset, "products": products}


@mcp.tool
def get_product_availability(sku: str) -> dict:
    """Get the stock of one product in every branch.

    Use this when the visitor asks where a product is available.
    Only branches that have the product are listed.

    Args:
        sku: The product SKU, for example "HB-LAP-1001".
    """
    sku = normalize_sku(sku)

    # Step 1: check the product in the catalog (name and official SKU)
    status, data = get_json(f"/api/v1/products/{quote(sku, safe='')}")
    if status is None:
        return data
    if status == 404:
        return {"found": False}
    if status != 200:
        return {"error": "product_api_unavailable",
                "message": "The Product API returned an error."}
    sku = data["sku"]
    name = data["name"]

    # Step 2: read the stock of this SKU in every branch
    path = f"/internal/stock/product/{quote(sku, safe='')}"
    status, stock = get_internal(path)
    if status is None:
        return stock
    if status != 200:
        return {"error": "backoffice_unavailable",
                "message": "The Backoffice returned an error."}

    branches = [{"branch_name": b["branch_name"], "quantity": b["quantity"]}
                for b in stock["branches"]]
    return {"found": True, "sku": sku, "name": name, "branches": branches}


@mcp.tool
def get_branch_stock(branch_name: str) -> dict:
    """Get the products in stock in one branch.

    Use this when the visitor asks what is available in a branch.
    If the branch does not exist, the answer lists the real branch names.

    Args:
        branch_name: The branch name, for example "Hasa".
    """
    wanted = branch_name.strip().lower()

    # Step 1: find the branch id from its name
    status, data = get_internal("/internal/branches")
    if status is None:
        return data
    if status != 200:
        return {"error": "backoffice_unavailable",
                "message": "The Backoffice returned an error."}

    branch = None
    for b in data["branches"]:
        if b["name"].lower() == wanted:
            branch = b
    if branch is None:
        names = [b["name"] for b in data["branches"]]
        return {"found": False, "branches": names}

    # Step 2: read the stock of this branch
    status, stock = get_internal(f"/internal/stock/branch/{branch['id']}")
    if status is None:
        return stock
    if status != 200:
        return {"error": "backoffice_unavailable",
                "message": "The Backoffice returned an error."}

    return {"found": True, "branch": branch["name"], "items": stock["items"]}


@mcp.tool
def find_branches_for_order(items: list[dict]) -> dict:
    """Find which branch or branches can serve a shopping list.

    Use this when the visitor gives several products with quantities.
    It tries one branch for everything first. Otherwise each product
    comes from the first branch that has enough, and products that no
    branch can cover are listed as missing.

    Args:
        items: The shopping list, for example
            [{"sku": "HB-LAP-1001", "quantity": 2}].
    """
    if not items:
        return {"single_branch": None, "plan": [], "missing": []}

    # Step 1: the wanted quantity of every product
    wanted = {}
    for item in items:
        wanted[normalize_sku(item["sku"])] = item["quantity"]

    # Step 2: read the stock of every product, by branch name
    stock = {}
    for sku in wanted:
        path = f"/internal/stock/product/{quote(sku, safe='')}"
        status, data = get_internal(path)
        if status is None:
            return data
        if status != 200:
            return {"error": "backoffice_unavailable",
                    "message": "The Backoffice returned an error."}
        stock[sku] = {b["branch_name"]: b["quantity"]
                      for b in data["branches"]}

    # Step 3: one branch that has enough of every product
    status, data = get_internal("/internal/branches")
    if status is None:
        return data
    for branch in data["branches"]:
        name = branch["name"]
        if all(stock[sku].get(name, 0) >= qty
               for sku, qty in wanted.items()):
            order = [{"sku": s, "quantity": q} for s, q in wanted.items()]
            return {"single_branch": name,
                    "plan": [{"branch": name, "items": order}],
                    "missing": []}

    # Step 4: each product from the first branch that has enough
    plan = {}
    missing = []
    for sku, qty in wanted.items():
        chosen = None
        for name, available in stock[sku].items():
            if available >= qty:
                chosen = name
                break
        if chosen is None:
            best = max(stock[sku].values(), default=0)
            missing.append({"sku": sku, "quantity_missing": qty - best})
        else:
            if chosen not in plan:
                plan[chosen] = []
            plan[chosen].append({"sku": sku, "quantity": qty})

    return {"single_branch": None,
            "plan": [{"branch": b, "items": i} for b, i in plan.items()],
            "missing": missing}


# يشتغل بس لو شغّلنا الملف مباشرة (python3 server.py)، مو لو سوينا import
if __name__ == "__main__":
    # http = Streamable HTTP: السيرفر يشتغل لحاله على http://HOST:PORT/mcp
    mcp.run(transport="http", host=MCP_HOST, port=MCP_PORT)
