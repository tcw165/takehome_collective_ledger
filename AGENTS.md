# Agent instructions

This folder is a take-home exercise. The task is in `PROMPT.md`. The vendor API is documented in `CONTRACT.md`.

## Vendor

Do not modify anything in `vendor/`. Ledgerly is a third-party service.

It provides a transaction feed. You can change `category` and `description`. It does not provide account balances, tax fields, business purpose, recurring series, refund links, or pending-to-posted events.

- If the user is on Windows, give commands in PowerShell syntax.
- Run everything with `docker compose up --build` (see `README.md` for ports).

## User rules

Copy of the owner's standing rules. Follow them on every change in this repo.

### Web verification

When implementing or fixing anything in a web application (UI, layout, styling, routing, client state, or rendered data), verify the work in the browser before declaring the task complete.

- Open the app and exercise the changed feature end to end the way a real user would: click, type, submit, navigate.
- A single render screenshot of the changed screen is not verification. Confirm behavior, not just appearance.
- Check every page and route that shares the state, data, or components that changed. Application state must stay consistent across pages.
- Hunt for regressions in surrounding flows.
- Verify the paths and edge states the change touches (empty states, error states, route and flag variants), not only the main path.
- When layout or styling changed, consider desktop and mobile viewports.
- If verification finds a problem, fix it and re-verify.

If no browser tools are available, verify through the closest substitute (tests, curl against the dev server, rendering scripts) and say what could not be verified.

### Communication

- State points directly in affirmative language. Avoid unnecessary contrastive negation such as "X, not Y," especially clarifications about alternatives the user did not mention.
- Always share Graphite links with the user.

### Docs and notes

- When using headers in Notion, default to toggle headers.
- The default doc or note option is Notion.

### Plans

- Always have the shape of PRs in a stack for the plan.
- Always include "before" and "after" code snippets in the PR plan.
- Always specify using `/graphite` for PR CRUD and updating PR descriptions in the plan as the last reminder.
- Recommend model / schema changes before code changes.

### Graphite and PR CRUD

- Always stack PRs with Graphite, not just in GitHub.
- Auto-split PRs and push the PR stack.
- After pushing, always use `/graphite` to update PR descriptions and publish PRs.
- Always follow the `/graphite` skill for commands and PR description.
- Never add changes to branches named `dev/wt*`. Always build the first PR on top of stable. `dev/wt*` branches are the worktree pool's default branch placeholder.
- Always `gt sync` before creating the first PR.
- Share Graphite PR links after submit.
- Write every PR description with this boilerplate:

```
# Why
...

# Before
...

# After
...

# Test
...
```

Graphite commands for this repo:

```
gt sync
gt create <branch> -m "<commit message>"
gt submit --stack --publish
```

If `/graphite` skill files are missing, use the Graphite CLI (`gt`) with the commands above.

### General engineering

- Models, contracts, and other pure data or protocol should be their own module.
- Separate interface / protocol and implementation in different modules.
- Dependency orientation is child -> parent.
- Variable naming follows snake-style regardless of the language and its convention.

### Dependency injection

Any executable, process, or binary needs its own `di/container.py` module. That module defines the process container and `prepare_app()`. A server, worker, cron job, daemon, lab runner, or other binary must not import another process's container.

The process container shares the lifespan of the host process. It may hold sub-containers, and those sub-containers may hold their own. Wire dependencies through the container. Do not construct clients inside a service that the container already provides.

**Always declare a variable for container getters.**

When code needs a service from a process container, assign the getter result to a local variable named after the getter, then call methods on that variable. Do not chain `container.foo().bar()`.

before:
```
def run_once(*, container: LedgerlySyncWorkerContainer) -> int:
    """Ping Postgres, sync the seeded user, then link detected money fields."""
    container.ledger_db().ping()
    user = container.user_store().get_seeded_user()
    synced_count = container.ledgerly_sync().sync_user(user_id=user.user_id)
    container.money_query().link_detected_fields(user_id=user.user_id)
    return synced_count
```

after:
```
def run_once(*, container: LedgerlySyncWorkerContainer) -> int:
    """Ping Postgres, sync the seeded user, then link detected money fields."""
    ledger_db = container.ledger_db()
    ledger_db.ping()

    user_store = container.user_store()
    ledgerly_sync = container.ledgerly_sync()
    money_query = container.money_query()

    user = user_store.get_seeded_user()
    synced_count = ledgerly_sync.sync_user(user_id=user.user_id)

    money_query.link_detected_fields(user_id=user.user_id)

    return synced_count
```

### Unit tests

- Tests are Decoy-based. Use Decoy for test doubles in unit tests.
- Do not use `MagicMock`, `unittest.mock.Mock`, or `monkeypatch` in unit tests. Keep `monkeypatch` only where a Decoy cannot stand in.

This take-home ships as Docker Compose + Django + React. Keep `docker compose up --build` working.

### PR checks

Every PR must pass:

```
bazel test //...
```

Every PR must also pass Gazelle lint and format. Run Gazelle until BUILD files and sources are clean, then re-run `bazel test //...`. A PR is not ready while either check fails.
