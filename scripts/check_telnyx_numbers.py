
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("TELNYX_API_KEY", "").strip()

response = httpx.get(
    "https://api.telnyx.com/v2/phone_numbers",
    headers={"Authorization": f"Bearer {api_key}"},
    timeout=20
)

print("HTTP Status:", response.status_code)

if response.status_code == 200:
    data = response.json().get("data", [])

    if not data:
        print("No phone numbers found in this account.")
    else:
        print("Phone numbers found:", len(data))

        for item in data:
            print({
                "phone_number": item.get("phone_number"),
                "connection_id": item.get("connection_id"),
                "status": item.get("status")
            })
else:
    print("Request failed:", response.text[:500])
