
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

headers = {
    "Authorization": f"Bearer {os.getenv('TELNYX_API_KEY', '').strip()}"
}

connection_id = os.getenv("TELNYX_CONNECTION_ID", "").strip()

try:
    # Read the connection to obtain its outbound profile ID.
    r = httpx.get(
        f"https://api.telnyx.com/v2/credential_connections/{connection_id}",
        headers=headers,
        timeout=20
    )
    r.raise_for_status()

    profile_id = (
        r.json().get("data", {})
        .get("outbound", {})
        .get("outbound_voice_profile_id")
    )

    if not profile_id:
        print("No outbound voice profile is assigned.")
        raise SystemExit(0)

    # Read the assigned outbound voice profile.
    r = httpx.get(
        f"https://api.telnyx.com/v2/outbound_voice_profiles/{profile_id}",
        headers=headers,
        timeout=20
    )

    print("HTTP Status:", r.status_code)

    if r.status_code == 200:
        p = r.json().get("data", {})

        for field in [
            "name",
            "enabled",
            "service_plan",
            "traffic_type",
            "whitelisted_destinations",
            "max_destination_rate",
            "daily_spend_limit",
            "daily_spend_limit_enabled",
            "concurrent_call_limit"
        ]:
            print(f"{field}: {p.get(field)}")
    else:
        print("Profile lookup failed:", r.text[:500])

except httpx.RequestError as error:
    print("Connection error:", error)
except httpx.HTTPStatusError as error:
    print("API error:", error.response.status_code, error.response.text[:500])
