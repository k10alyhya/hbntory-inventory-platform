#!/usr/bin/env python3
"""HTTP helper that talks to the external Product API."""
import os

import httpx
from dotenv import load_dotenv

# Part 1: read the settings from .env
load_dotenv()

PRODUCT_API_URL = os.getenv("PRODUCT_API_URL", "http://localhost:5001")
# os.getenv always returns a string, so convert the timeout to a number
TIMEOUT_SECONDS = float(os.getenv("PRODUCT_API_TIMEOUT", "3"))


# Part 2: send a GET request without ever crashing the server
def get_json(path, params=None):
    """Send GET to the Product API and return (status_code, data).
    Never raises: on a network problem or answer that is not JSON
    it returns (None, error_dict).
    """
    url = f"{PRODUCT_API_URL}{path}"

    try:
        response = httpx.get(url, params=params, timeout=TIMEOUT_SECONDS)
    # Specific error first: the API is too slow
    except httpx.TimeoutException:
        return None, {"error": "timeout",
                      "message": "The Product API did not answer in time."}
    # General error second: the API is down or any other network problem.
    except httpx.RequestError:
        return None, {"error": "product_api_unavailable",
                      "message": "The Product API is not reachable."}
    # Part 3: the API answered (200, 400, 503 ...), but
    # may not be JSON (for example an html error page from a proxy)
    try:
        data = response.json()
    except ValueError:
        return None, {
            "error": "product_api_unavailable",
            "message": "The Product API sent an invalid answer ."
        }

    return response.status_code, data
