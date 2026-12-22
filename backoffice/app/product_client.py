"""Client for the external Product API (the catalog)."""
from urllib.parse import quote

import requests
from flask import current_app


class CatalogUnavailable(Exception):
    """The Product API is down, too slow or sent an unexpected answer."""


def fetch_product(sku):
    """Return the product dict, or None if the SKU is unknown.

    Raises CatalogUnavailable if the catalog is down or answers badly.
    """
    base = current_app.config["PRODUCT_API_URL"].rstrip("/")
    timeout = current_app.config["PRODUCT_API_TIMEOUT"]
    url = f"{base}/api/v1/products/{quote(sku, safe='')}"

    # الاتصال ممكن يفشل (الخدمة واقفة أو بطيئة)
    try:
        response = requests.get(url, timeout=timeout)
    except requests.RequestException:
        raise CatalogUnavailable()

    if response.status_code == 404:
        return None  # المنتج غير موجود (مو عطل)
    if response.status_code != 200:
        raise CatalogUnavailable()  # مثل 503: الكتالوج معطل

    # الرد لازم يكون JSON
    try:
        product = response.json()
    except ValueError:
        raise CatalogUnavailable()

    # ونتأكد من شكله قبل ما نعتمد عليه
    if (
        not isinstance(product, dict)
        or not isinstance(product.get("sku"), str)
        or not isinstance(product.get("name"), str)
    ):
        raise CatalogUnavailable()
    return product
