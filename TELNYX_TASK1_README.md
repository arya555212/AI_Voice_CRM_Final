# Task 1 — Telnyx API configuration and authentication test

This is a safe first integration step. It does not place calls, buy numbers, or spend calling credit.

## 1. Create your local environment file

1. Copy `.env.example` to a new file named `.env` in this project root (same folder as `requirements.txt`).
2. Open `.env` and replace `TELNYX_API_KEY` with your Telnyx **API v2** key.
3. Do not paste the key into chat, HTML/JavaScript, GitHub, screenshots, or this README. `.env` is already ignored by Git.

## 2. Install dependencies

Activate your existing virtual environment, then run:

```powershell
pip install -r requirements.txt
```

## 3. Test the connection

From the project root, run:

```powershell
python scripts/test_telnyx_connection.py
```

A successful result says `SUCCESS: Telnyx API authentication worked.` The script only makes a read-only request for at most one phone-number record. An empty result is normal when no number is assigned. It does not create or modify resources.

## 4. Interpret common errors

- `401`: the key is wrong, inactive, expired, or not an API v2 key.
- `403`: the account/key is not permitted to read this resource; check the Telnyx portal and share only the error text.
- `CONNECTION ERROR`: check internet access, DNS, firewall, or proxy settings.

## Security

Keep the real key only in `.env`. If it is ever exposed, revoke/rotate it in the Telnyx portal. Never send the key to anyone, including in screenshots.
