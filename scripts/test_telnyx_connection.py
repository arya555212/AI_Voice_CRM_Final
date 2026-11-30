"""Safely test Telnyx API v2 authentication from the CRM project root."""
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

# Load the .env file located in the project root, regardless of launch folder.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("TELNYX_API_KEY", "").strip()
base_url = os.getenv("TELNYX_API_BASE_URL", "https://api.telnyx.com/v2").rstrip("/")

if not api_key or api_key == "replace_with_your_telnyx_api_v2_key":
    print("NOT CONFIGURED: Add your Telnyx API v2 key to the project-root .env file.")
    sys.exit(2)

try:
    response = httpx.get(
        f"{base_url}/phone_numbers",
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        params={"page[size]": 1},
        timeout=20.0,
    )
except httpx.RequestError as exc:
    print(f"CONNECTION ERROR: Could not reach Telnyx: {type(exc).__name__}")
    sys.exit(3)

if response.status_code == 200:
    try:
        payload = response.json()
        count = len(payload.get("data", []))
    except (ValueError, TypeError):
        count = 0
    print("SUCCESS: Telnyx API authentication worked.")
    print(f"Phone numbers returned in this small test: {count}")
    print("Note: zero numbers is normal if you have not purchased/assigned one.")
    sys.exit(0)

if response.status_code == 401:
    print("AUTHENTICATION FAILED (401): Check that this is an active Telnyx API v2 key.")
elif response.status_code == 403:
    print("PERMISSION DENIED (403): The key/account cannot access this endpoint. Check portal permissions.")
else:
    print(f"TELNYX RETURNED HTTP {response.status_code}.")
    try:
        errors = response.json().get("errors", [])
        for err in errors[:3]:
            print(f"- {err.get('title', 'API error')}: {err.get('detail', 'No detail provided')}")
    except (ValueError, AttributeError):
        print("Telnyx did not return a readable JSON error.")
sys.exit(1)
