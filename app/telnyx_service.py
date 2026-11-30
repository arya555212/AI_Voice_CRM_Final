
"""Telnyx configuration helpers for the AI Voice CRM."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Locate the .env file in the main CRM project folder.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)


def get_telnyx_config_status():
    """Return configuration status without exposing credentials."""

    api_key = os.getenv("TELNYX_API_KEY", "").strip()
    connection_id = os.getenv("TELNYX_CONNECTION_ID", "").strip()
    phone_number = os.getenv("TELNYX_PHONE_NUMBER", "").strip()
    public_key = os.getenv("TELNYX_PUBLIC_KEY", "").strip()

    return {
        "api_key_configured": bool(api_key),
        "connection_id_configured": bool(connection_id)
        and connection_id != "your_actual_connection_id",
        "phone_number_configured": bool(phone_number),
        "webhook_public_key_configured": bool(public_key),
        "webhook_verification_enabled": False,
        "calling_enabled": False,
        "message": "Configuration check only. Calling and webhook processing are disabled."
    }
