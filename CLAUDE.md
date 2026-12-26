# CLAUDE.md

Guidance for Claude Code (claude.ai/code) agents working in this repository.

## Always read `CODE_STYLE.md` first

Before creating, renaming or restructuring any file/class/function, **read [`CODE_STYLE.md`](./CODE_STYLE.md)**. It is the single source of truth for conventions: language, file organisation, naming, typing, properties vs `__init__`, imports, docstrings, comments, coordinator pattern, issues/diagnostics layout, translations, lint workflow.

For user-facing topics (entities, options, the `start_cycle` action, how to obtain `token`/`key`), see [`README.md`](./README.md). Development setup and commands live in [`CONTRIBUTING.md`](./CONTRIBUTING.md).

This file deliberately avoids restating those rules — it only adds:

1. The verification workflow agents must run after every change.
2. The architectural reasoning that is not obvious from `CODE_STYLE.md` alone.

## Verification workflow

**After every code change, always run lint then tests, in that order, before declaring the task done.** Run `scripts/lint`, a thin wrapper that only chains the four commands, or run them directly:

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
```

- Lint runs `ruff format`, `ruff check` and `mypy` — all configured in `pyproject.toml`. Fix any failure and re-run before moving on.
- `pytest` enforces a **90 % coverage gate** (`--cov-fail-under` in `pyproject.toml`).

Both gates mirror CI (`.github/workflows/ci.yml`). Skip this only when the change literally cannot affect lint or tests (e.g., README-only edits).

**Never test against a real dishwasher without being asked to.** The commands start real wash cycles.

## Home Assistant version

The repository always runs on the **latest stable** Home Assistant. Check PyPI and bump before any other change. The version is written in three places that must be equal, and `tests/test_versions.py` fails when they are not:

1. `pyproject.toml` `[dependency-groups] dev`: `homeassistant==<X.Y.Z>`.
2. The same group: `pytest-homeassistant[bluetooth]==<X.Y.Z>`. Home Assistant publishes the harness with its own version number. The `bluetooth` extra pins `habluetooth`, which the harness patches: without it, a new lock resolves an incompatible release and every test fails.
3. `hacs.json`: `"homeassistant": "<X.Y.Z>"`, the minimum HACS enforces.

`pytest` and `pytest-asyncio` are not pinned directly, because the harness pins them; `pytest-cov` is, because it does not.

## The `midea-dishwasher-api` library

[`midea-dishwasher-api`](https://pypi.org/project/midea-dishwasher-api/) owns the protocol: the TCP socket, the handshake, the encryption and the decoding. Read its source before changing `api/`.

- The pin is in **two places**: the `dev` group of `pyproject.toml` (what the tests run) and `requirements` of `manifest.json` (what Home Assistant installs). On Dependabot's pull requests `.github/workflows/manifest-requirements.yml` pushes a commit that carries the new pin into `manifest.json`. Any other bump updates both by hand; `tests/test_manifest.py` fails when they drift.
- It is **synchronous**, so every operation runs in the executor. Import only what its top-level package exports.
- It raises `V3Error` for everything about the session, from a refused connection to a damaged answer. Only the network failures have an `OSError` as `__cause__`. Never look at the message to tell the others apart.
- It fills with a default what an answer leaves out (`door_closed=False`, `error_code=NONE`), and an acknowledgement decodes as an empty status.
- It drops the answer to a command without decoding it, so a command that ends without an error was delivered, not necessarily obeyed.

## Architecture

The integration follows the HA `DataUpdateCoordinator` pattern; the packages are listed in `CODE_STYLE.md`. `models/` never imports `api/` or `coordinators/` at runtime, only under `TYPE_CHECKING`, which is what keeps the packages free of import cycles.

### One connection at a time

The dishwasher accepts a single connection. `MideaDishwasherApiClient` opens one per operation, closes it whatever happens, and holds an `asyncio.Lock` meanwhile. `PARALLEL_UPDATES` does not replace the lock: it is per platform, and covers neither the polls nor the action.

- **The lock is released by the job, not by the caller.** Cancelling a call that runs in the executor does not stop its thread, which still holds the connection.
- **A cancelled operation sends nothing it has not sent yet.** The job may still be waiting for a free thread, so it checks a flag before it connects and again before it sends. Without it, a cancelled `start_cycle` would start a cycle later. Cancelling the future instead would release the lock while the thread runs.
- `async_close` refuses new operations and waits for the one in flight. `async_unload_entry` awaits it, which Home Assistant does not limit, so a reload never overlaps the previous client. The socket gives up after 10 s without data at each step, so against a dishwasher that goes quiet the wait is about a minute at most.
- `entry.async_on_unload` also closes the client, for a setup that fails: that entry is never unloaded. What it returns is awaited for 10 s only, so it cannot replace the call above.
- The form that changes a loaded entry uses its own client, inside `async_paused` of the client of the entry.
- `connect()` of the library leaves the socket open when the handshake fails, so the client calls `connect()` and `close()` itself instead of using the transport as a context manager.

### What counts as rejected credentials

The coordinator **never raises `ConfigEntryAuthFailed`**. It would stop the polling, or the retries of the setup, until somebody enters a new token and key, and nothing the dishwasher answers proves that they are wrong.

- **After the handshake nothing is about the credentials**, since the handshake proves them. A `V3Error` there is a `MideaDishwasherApiClientCommunicationError`.
- **A handshake that fails without a network error is ambiguous**: a wrong token or key ends like this, and so does a dishwasher that hung up because it was busy or starting. It raises `MideaDishwasherApiClientAuthenticationError`, which is an ordinary `UpdateFailed` for the poll.
- **After `REFUSED_HANDSHAKES_BEFORE_REAUTH` in a row the coordinator also calls `async_start_reauth`.** The polls go on, and the first good one closes the request, so an entry whose credentials were right recovers without anybody. A poll that ends any other way starts the count again.
- **The count is in `hass.data`**, by entry (`coordinators/refused_handshakes.py`). Each retry of a failed setup builds a new coordinator, whose own count would never get past one. A good poll and the removal of the entry forget it.
- **In a form the first refusal is an error**, because a person is there to read it and try again.
- A malformed frame or a status without content is the plain `MideaDishwasherApiClientError`.

The messages of the client leave out the address, which the library writes in its own.

### What the dishwasher leaves out

`parse_status` raises when the answer has no status, and returns `None` for the fields with a default of the library when the answer is too short to hold the temperature, which comes after all of them. Entities show `None` as unknown. Never turn it into `False`: a missing flag reads as an open door.

### Commands

Every command surface (the buttons, the switch, the number and the action) goes through `async_run_command`, which raises a translated `HomeAssistantError` and reads the status again. After a failure or a cancellation it reads in the background: the command may have reached the dishwasher, and the person should not wait for one that does not answer.

It receives a coroutine that already exists, so anything that can refuse the call has to run before the coroutine is created, as the check of the entry in `services/start_cycle.py` does.

### Derived cycle progress

The protocol carries no elapsed time or percentage: `left_time` (minutes remaining, only while `cycle_state` is `work`) is the only progress figure the device sends. `MideaDishwasherCycleProgressSensor` therefore records the longest `left_time` seen since the cycle started as the cycle duration and reports how much of it has elapsed. The duration is published as the `cycle_total_minutes` state attribute and restored via `RestoreEntity`, so a restart mid-cycle keeps the baseline. It is dropped as soon as the device reports a state other than `work`, and kept while the state is unknown.

### Action

`async_setup` registers `start_cycle` once per Home Assistant start, config entry or not, and `MideaDishwasherStartCycleService` resolves the targeted entry per call. It raises a translated `ServiceValidationError` when the entry is unknown or not loaded.

### Flows

- The unique id is the device id. It is checked before the form connects, so an entry can never be repointed at another dishwasher and a configured one is not disturbed.
- There is no update listener. `MideaDishwasherOptionsFlow` extends `OptionsFlowWithReload`, and reauth and reconfigure reload through `async_update_reload_and_abort`; a listener next to them reloads the entry twice.
- `MideaDishwasherConfigData` is indexed with **string literals**, not the `CONF_*` constants: mypy rejects a non-literal TypedDict key.

### Unreachable notice

After `UNREACHABLE_POLLS_BEFORE_ISSUE` polls that found nobody, the coordinator creates an issue for its entry, and deletes it on the next good poll. The issue has no fix flow, since Home Assistant has nothing to fix. It is not created while the entry unloads, or a poll in flight would leave it behind.

### Tests

`tests/dishwasher.py` is a dishwasher that speaks the protocol under the real library: only `socket.create_connection` is replaced. Make it fail with the bytes a real one could send. `tests/test_compatibility.py` holds what existing installations have stored and may only change together with a migration.

## Gotchas

- This repo has no `tool.uv.default-groups`, so a bare `uv sync` won't pull in `lint`. Use `scripts/setup` (which runs `uv sync --group dev --group lint`) to bootstrap a clone or the devcontainer.
