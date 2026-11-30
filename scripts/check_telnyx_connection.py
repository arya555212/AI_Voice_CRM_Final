
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("TELNYX_API_KEY", "").strip()
connection_id = os.getenv("TELNYX_CONNECTION_ID", "").strip()

url = f"https://api.telnyx.com/v2/credential_connections/{connection_id}"

response = httpx.get(
    url,
    headers={"Authorization": f"Bearer {api_key}"},
    timeout=20
)

print("HTTP Status:", response.status_code)

if response.status_code == 200:
    data = response.json().get("data", {})

    print("\n--- TELNYX CONNECTION CONFIGURATION ---")

    fields = [
        "id",
        "connection_name",
        "record_type",
        "active",
        "webhook_event_url",
        "webhook_event_failover_url",
        "webhook_api_version",
        "inbound",
        "outbound",
        "created_at",
        "updated_at"
    ]

    for field in fields:
        if field in data:
            print(f"{field}: {data[field]}")
else:
    print("Request failed:", response.text[:500])
