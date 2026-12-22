#!/usr/bin/env python3
"""HTTP helper that talks to the Backoffice internal API (stock)."""
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

BACKOFFICE_URL = os.getenv("BACKOFFICE_INTERNAL_URL", "http://localhost:5000")
INTERNAL_API_TOKEN = os.getenv("INTERNAL_API_TOKEN", "")
TIMEOUT_SECONDS = 3


def get_internal(path):
    """Send GET to the Backoffice internal API and return (status, data).

    Never raises: on a network problem or a refused token
    it returns (None, error_dict).
    """
    url = f"{BACKOFFICE_URL}{path}"
    headers = {"Authorization": f"Bearer {INTERNAL_API_TOKEN}"}

    try:
        response = httpx.get(url, headers=headers, timeout=TIMEOUT_SECONDS)
    except httpx.TimeoutException:
        return None, {"error": "timeout",
                      "message": "The Backoffice did not answer in time."}
    except httpx.RequestError:
        return None, {"error": "backoffice_unavailable",
                      "message": "The Backoffice is not reachable."}

    if response.status_code == 401:
        return None, {"error": "backoffice_unavailable",
                      "message": "The stock service refused the request."}

    return response.status_code, response.json()
