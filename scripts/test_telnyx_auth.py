
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("TELNYX_API_KEY", "").strip()

if not api_key:
    print("ERROR: TELNYX_API_KEY is missing from .env")
    raise SystemExit(1)

url = "https://api.telnyx.com/v2/phone_numbers"

try:
    response = httpx.get(
        url,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=20
    )

    if response.status_code == 200:
        print("SUCCESS: Telnyx API authentication accepted.")
        print("Phone number list endpoint is accessible.")
    elif response.status_code == 401:
        print("FAILED: Telnyx rejected the API key (401 Unauthorized).")
    elif response.status_code == 403:
        print("AUTHENTICATION MAY BE VALID, BUT ACCESS IS FORBIDDEN (403).")
        print("Check API key permissions.")
    else:
        print("Telnyx response status:", response.status_code)
        print("Response:", response.text[:500])

except httpx.RequestError as error:
    print("Connection error:", str(error))
