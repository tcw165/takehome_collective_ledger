# Agent instructions

This folder is a take-home exercise. The task is in `PROMPT.md`. The vendor API is documented in `CONTRACT.md`.

## Vendor

Do not modify anything in `vendor/`. Ledgerly is a third-party service.

It provides a transaction feed. You can change `category` and `description`. It does not provide account balances, tax fields, business purpose, recurring series, refund links, or pending-to-posted events.

- If the user is on Windows, give commands in PowerShell syntax.
- Run everything with `docker compose up --build` (see `README.md` for ports).
