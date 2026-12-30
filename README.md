# Ledger

Start with `PROMPT.md`, then `CONTRACT.md`.

```
docker compose up --build
```

| Service | URL | What |
|---|---|---|
| web | http://localhost:5173 | React + TypeScript (Vite) |
| ledger_api | http://localhost:8000/api/ping | Django + DRF |
| vendor | http://localhost:8080/v1/transactions | Ledgerly (do not edit) |
| postgresdb | localhost:5433 | Postgres 16, user/password/db `ledger` |
| dynamodb | localhost:8002 | DynamoDB Local for the Agent Database |
| temporal | localhost:7233 | Temporal gRPC |
| temporal UI | http://localhost:8233 | Temporal web UI |
| agent_api | http://localhost:8010/health | FastAPI agent process |
| money_guide_workers | (no port) | Temporal worker for money-guide chat jobs |
| ledgerly_sync_workers | (no port) | Temporal worker that pages Ledgerly into the Postgres ledger cache |
| ledger-sync-scheduler | (no port) | One-shot job that creates or updates the ledgerly-sync Temporal Schedule |

On Windows, ask your AI assistant to adapt any command for PowerShell.

Run Django commands: `docker compose exec ledger_api python ledger_api/manage.py <command>`.

Bazel:

```
bazel test //...
bazel run //:gazelle
bazel run //:gazelle -- -mode=diff
bazel run //:gazelle_python_manifest.update
```

Every PR must pass `bazel test //...` and Gazelle lint / format. `vendor/` stays unmodified.
