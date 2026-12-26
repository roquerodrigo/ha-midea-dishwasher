# Code Style Guide

Style conventions for the `ha-midea-dishwasher` project. Before committing,
run `uv run ruff format --check .`, `uv run ruff check .` and
`uv run mypy` — all must exit cleanly.
`uv run pytest` (with the 90 % coverage gate) follows.

**Always read this file before adding or restructuring code.**

## Language

- Code is written in **English**: file names, class names, function names,
  variable names, dictionary keys, identifier strings.
- The conversation language with the user can be Portuguese or anything else;
  what is committed to disk stays English.
- User-facing strings live in `custom_components/midea_dishwasher/translations/{en,pt-BR}.json`
  only — never hardcoded in Python.

## File organization

- **The root of the integration holds only the modules Home Assistant looks up
  by name** (`__init__.py`, `config_flow.py`, `diagnostics.py`), plus `const.py`.
  Everything else lives in a package named after its concept:

  | Package | Holds |
  |---|---|
  | `api/` | `client.py`, `labels.py` (the strings of the library enums), `parsers/` (what the library decodes to model) and `exceptions/` |
  | `coordinators/` | the coordinator, `refused_handshakes.py` (their count) and `command.py`, which every entity and action sends its commands through |
  | `entities/` | the base entity |
  | `flows/` | the options flow and the form schema of the dishwasher |
  | `issues/` | one file per issue shown among the repairs |
  | `models/` | the data types, grouped by subject (`config/`, `diagnostics/`, `dishwasher/`) |
  | `services/` | one handler per action |
  | `binary_sensor/`, `button/`, `number/`, `sensor/`, `switch/` | one entity per file, and `__init__.py` with `PARALLEL_UPDATES` and `async_setup_entry` |

- **One top-level class per file, with no exceptions**: entities, models,
  TypedDicts, enums and exceptions. A platform is a package even with a single
  entity.
- Group by concept, then by kind. Split a package that starts to mix two
  subjects, and do not repeat its name in the files inside it.
- A package re-exports in `__init__.py` what the outside uses.
- A helper function lives in the file of the class that uses it, or in a file
  named after what it does. `type` aliases live next to the model they
  describe; the JSON ones are in `models/json_types.py`.
- **`__init__.py` of the integration package** wires `async_setup` (action
  registration), `async_setup_entry`, `async_unload_entry`,
  `async_remove_entry` and nothing else.

## Models

- A model is a **clean value**: `@dataclass(frozen=True, slots=True)` with
  fields, and at most properties that only read them.
- No conversion inside it (`from_api`, `to_dict`), no I/O and no Home Assistant.
  `api/parsers/status_parser.py` turns what the library decodes into the model
  and raises `MideaDishwasherApiClientError` when there is no status in it. A
  missing value is `None`, never 0, `False` or a default of the library.
- `TypedDict` only for what really is JSON: the entry data, the options and the
  diagnostics.

## Entities: one class per entity

- **One class per entity.** Every entity gets its own dedicated class — never
  share a generic class parameterized by an `EntityDescription` subclass with
  callable fields like `value_fn` or `action_fn`. Encode the entity's behaviour
  directly in its class via `@property` and class-level `_attr_*` constants.
  - Don't write a `MideaDishwasherSensorDescription` subclass with a
    `value_fn` / `action_fn` field.
  - Do write `MideaDishwasher<Name><Platform>` (e.g. `MideaDishwasherStatusSensor`,
    `MideaDishwasherCancelButton`, `MideaDishwasherDoorBinarySensor`).
- The reason: each entity is a discrete contract; mixing them through a
  generic class hides the contract behind indirection and discourages per-entity
  refinement (icons, state attributes, custom logic).
- **Everything that describes an entity is declared in its class**, the icon
  included: `_attr_icon` when it is fixed, an `icon` property when it follows
  the state. Only names and state labels live elsewhere, in `translations/`,
  because each language has its own. `icons.json` holds only the icon of
  the action, which Home Assistant reads from there.

## Enum labels

Every string the integration exposes for a library enum (sensor options, the
`start_cycle` programs, the values in the status) is derived in `api/labels.py`
from the enums of `midea_dishwasher_api`. Entities and the action schema read
those constants; nothing re-types the option list. The translation files and
`services.yaml` are the only other places where these strings appear, and
`tests/api/test_labels.py` fails when they drift apart.

## Naming

- Public classes are prefixed with `MideaDishwasher`.
- Concrete platform entities end with the entity type:
  `MideaDishwasherStatusSensor`, `MideaDishwasherDoorBinarySensor`,
  `MideaDishwasherPowerSwitch`.
- Exception classes end with `Error`: `MideaDishwasherApiClientError`,
  `…CommunicationError`, `…AuthenticationError`.
- Private attributes / functions are prefixed with `_`.

## Typing

**Strict typing. No generics, no `Any`.** Mypy (`uv run mypy`) enforces this.

Banned: `typing.Any`, `object` as a value type, bare `dict` / `list` / `tuple` /
`set`, `dict[str, Any]`, `Mapping[str, Any]`.

Required:

- Frozen dataclasses for the models and `TypedDict` for persisted JSON (see
  "Models").
- Named `type` aliases for recursive / shared shapes — `JsonPrimitive`,
  `JsonValue`, `JsonObject` in `models/json_types.py`.
- `frozenset[str]` / `tuple[str, ...]` for fixed string collections.
- `cast("TypedDictName", value)` at HA framework boundaries that hand us a
  permissive type (e.g. `entry.data` is `MappingProxyType[str, Any]`).

When narrowing an HA-provided callback signature (e.g. `async_step_user`),
mypy reports `[override]` (Liskov violation). Add `# type: ignore[override]`
with a one-line comment explaining the deliberate narrowing — see
`config_flow.py` for the canonical example.

## Properties and `__init__`

- **A fixed value is an `_attr_*` constant of the class; a value that can change
  is a `@property`.** `translation_key`, `icon`, `device_class`, units and `options` are
  constants. `unique_id`, `device_info`, `available` and the state are
  properties. `sensor/status_sensor.py` is the example.
- **Never assign `_attr_*` in `__init__` or in a method.** State the entity owns
  itself is a private field read by a property.
- When the body of `__init__` would only call `super().__init__(...)`, omit
  `__init__` entirely and let Python inherit the parent.

## Imports

- No `from __future__ import annotations`. Python 3.14 evaluates annotations
  only when they are read, so a name imported under `TYPE_CHECKING` needs no
  quotes. Quotes remain in `cast("Name", value)` and in the brackets of a base
  class.
- Relative imports (`from .module import …`, `from ..models import …`) are the
  convention, and `TID252` is ignored for the whole project.
- Move type-only imports into a `TYPE_CHECKING` block (Ruff `TC001`/`TC003`).
- `noqa` comments are reserved for unavoidable framework constraints (e.g.
  `# noqa: ARG001` for HA-framework callback parameters that must exist but go
  unused). Document the reason inline if non-obvious. Never silence to "make
  ruff happy" — fix the underlying code.

## Docstrings

- Every public class, function, method (including `@property`) and `__init__`
  has a docstring. Ruff enforces this via `D102`/`D107`.
- A single sentence is usually enough. Describe the *contract* or the *why*,
  not the obvious implementation.
- Module-level docstring at the top of every `.py` file.
- Avoid restating the type — the signature already does that.

## Comments

- Default to **no comments**. Add one only when the *why* is not obvious from
  the code: a hidden constraint, a workaround, a subtle invariant, or a
  deliberate type-system override.
- Never describe *what* the code does — well-named identifiers handle that.
- **No section dividers** like `# --- API payloads ---` to group related
  declarations. If a file has so many sections that you feel the need for
  visual separators, split it into multiple files instead.

## Logging

- Each module uses the package-level `LOGGER` from `const.py`
  (`LOGGER: Logger = getLogger(__package__)`); never call `logging.getLogger(...)`
  ad-hoc.
- Use **lazy `%`-formatting**, never f-strings — they force string interpolation
  even when the level is filtered:

  ```python
  LOGGER.warning("Refresh failed: %s", exception)   # ✓
  LOGGER.warning(f"Refresh failed: {exception}")    # ✗
  ```

- Levels:
  - `debug` — successful fetch summaries, every-poll diagnostics.
  - `info` — one-shot lifecycle (setup complete, reauth flow started).
  - `warning` — recoverable failures (transient API error, falling back).
  - `error` / `exception` — unrecoverable in current cycle; pair `exception`
    with caught exceptions inside `except` blocks for full tracebacks.
- Never log the token or the key, nor what `TO_REDACT` hides: the address and the
  device id. Users attach both the log and the diagnostics to a report.

## Error messages

- Format: `"Failed to <verb> <object>: <cause>"` where `<cause>` is the
  exception or a short reason. Keep them short and grep-able.
- Pre-validate inputs before the network call so user-facing errors point at
  the bad input, not a downstream traceback. `config_flow._async_validate`
  rejects a malformed token or key before it connects.
- Custom exceptions follow one hierarchy: `MideaDishwasherApiClientError` (base)
  → `…CommunicationError` and `…AuthenticationError`. What each one covers is in
  `CLAUDE.md`. Wrap raw upstream errors at the API client boundary, parsing
  included; everything above only catches the custom hierarchy.

## Coordinator and runtime data

- All state flows through `entry.runtime_data: MideaDishwasherData`
  (`models/runtime_data.py`), which holds only what the entities, the action and
  the diagnostics read. Never store integration state in `hass.data`, except for
  the count of refused handshakes, which has to outlive a setup that failed.
- The coordinator is typed as `DataUpdateCoordinator["MideaDishwasherStatus"]`
  and receives its client. `_async_update_data` returns the model.
- Use `await coordinator.async_config_entry_first_refresh()` during
  `async_setup_entry` (not `async_refresh()`): a failed first refresh raises
  `ConfigEntryNotReady` and Home Assistant retries on its own. Entities exist
  only after it, so they read `coordinator.data` without a guard.
- Pass `always_update=False` to the coordinator: a frozen dataclass compares by
  value, so HA skips listener callbacks and state writes when the data
  hasn't changed.
- Error mapping inside `_async_update_data`, always with a `translation_key`:
  - `MideaDishwasherApiClientAuthenticationError` → `UpdateFailed`, never
    `ConfigEntryAuthFailed`. After `REFUSED_HANDSHAKES_BEFORE_REAUTH` in a row it
    also starts the `SOURCE_REAUTH` flow.
  - `MideaDishwasherApiClientCommunicationError` → `UpdateFailedUnreachable`,
    with no grace period.
  - Any other `MideaDishwasherApiClientError` → `UpdateFailed`.
- Every command goes through `async_run_command`.
- Platforms declare `PARALLEL_UPDATES`: `0` when they only read and `1` when they
  send commands. The lock of the client is what keeps connections from
  overlapping.

## Config / options / issues / diagnostics

- `config_flow.py` carries `user`, `reauth`, `reauth_confirm` and `reconfigure`
  steps, all sharing one `_async_validate` helper, one `_normalize` helper and
  the schema builder in `flows/credentials_schema.py`.
- `flows/options_flow.py` holds the single `MideaDishwasherOptionsFlow` class, an
  `OptionsFlowWithReload`. New options keys go into the
  `MideaDishwasherOptionsData` TypedDict in `models/config/options_data.py`.
- `issues/` holds one file per issue. The id of an issue contains the entry id,
  and the issue goes away with the entry. `is_fixable=True` is only for an issue
  whose flow fixes something, and needs a `repairs.py`.
- `diagnostics.py` returns `MideaDishwasherDiagnosticsPayload`. Sensitive
  keys go into the `TO_REDACT: frozenset[str]` constant. The entry title is
  left out, because it holds the address.

## Translations

- Two locales: `en.json` and `pt-BR.json`. `tests/test_translations.py`
  parametrizes over every locale and fails if their nested key sets diverge.
- Issue strings live under `issues.<issue_id>`; options strings under
  `options.step.init.data`; flow strings under `config.step.<step_id>`;
  entity names under `entity.<platform>.<key>.name`; errors shown to the user
  under `exceptions.<key>.message`. Every form field has a `data_description`.

## HACS publishing requirements

[Home Assistant Autopilot](https://github.com/marketplace/actions/home-assistant-autopilot)
validates the repository shape on every push: `hassfest`, the catalog checks of
the [Home Assistant Marketplace](https://contributors.home-assistant.io/marketplace/),
`hacs.json` and the versions it declares. Every check must stay green:

- **One integration per repository**, located in `custom_components/<domain>/`.
- `manifest.json` must declare `domain`, `name`, `version`, `documentation`,
  `issue_tracker`, `codeowners`. The `version` key is **mandatory for custom
  integrations** (omit it in core integrations only) and must parse as
  `AwesomeVersion` — CalVer or SemVer.
- `manifest.json` declares `integration_type: device`, because an entry is one
  dishwasher, and pins the library with `==`: Home Assistant does not use it.
- `hacs.json` at the repo root pins the minimum HA core via the
  `homeassistant` key, always the latest release (see `CLAUDE.md`).
- Brand assets live under `custom_components/<domain>/brand/` — `icon.png`,
  `logo.png` (+ `@2x` variants). Home Assistant serves this directory directly,
  so there is nothing to submit to `home-assistant/brands`.
- A `README.md` at the repo root is required; HACS and the Marketplace show it
  on the integration's page.

[Release Autopilot](https://github.com/marketplace/actions/release-autopilot) tags a release each time the
release pull request merges into `main`; HACS surfaces the five most recent
GitHub releases to users, so keep the changelog grep-able.

## Quality scale

`quality_scale.yaml` records which rules of the
[integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
the integration meets. Every claim in it must be honest: `done` only when the
rule is implemented, `exempt` only when it cannot apply, `todo` otherwise. Update
it in the change that makes a claim true or false.

## Pre-commit hooks

`pre-commit` is a dev dependency (`pyproject.toml`) and `.pre-commit-config.yaml`
runs ruff format, ruff check and mypy as **local hooks through `uv run`**, so
every commit uses the exact tool versions pinned in `pyproject.toml`/`uv.lock` —
the same ones CI resolves. Never switch these to mirrored hooks
(`ruff-pre-commit`, `mirrors-mypy`): a mirrored hook carries its own version
pin that silently drifts from the project's. Install once per clone:

```bash
pre-commit install
```

The hook runs the same lint gates as CI on every commit. Skip it only on
emergency `git commit --no-verify` and immediately re-run `scripts/lint` (or
the equivalent direct commands).

## Conventional commits

All commits follow [Conventional Commits](https://www.conventionalcommits.org/),
which Release Autopilot parses to bump the version and write the release notes
and `CHANGELOG.md`:

| Type | Meaning | Bump |
|---|---|---|
| `feat` | New feature | minor |
| `fix` | Bug fix | patch |
| `perf` | Performance improvement | patch |
| `deps` | Dependency bump | patch |
| `docs` | Documentation only | none |
| `refactor` | Refactor without behavior change | none |
| `test` | Test-only change | none |
| `ci` | CI / tooling change | none |
| `chore` | Anything else (rarely) | none |

- Subject line: imperative mood, lowercase, no trailing period.
- Use scopes when useful: `fix(sensor): keep the length of a cycle`.
- A `BREAKING CHANGE:` footer (or `!` after type) bumps the major version.

## Linting and verification

- Ruff configuration lives in `pyproject.toml` (`[tool.ruff]`) with `select = ["ALL"]`.
- Mypy configuration lives in `pyproject.toml` (`[tool.mypy]`). Run both with
  `uv run ruff check .` and `uv run mypy`.
- After every change run `uv run ruff format --check .`, `uv run ruff check .`,
  `uv run mypy` and `uv run pytest`.
  Both gates mirror CI. `scripts/lint` is a thin wrapper that only chains
  these four commands — running it or running the commands directly is
  equivalent; the wrapper exists so CI, docs and local habits share one
  source of truth.
- Tests live in `tests/`, mirroring the production layout. The 90 % coverage
  gate (`pyproject.toml`, `[tool.pytest.ini_options]`) prevents untested code
  from sneaking in. When a test
  exercises a state that is impossible under the new types, update or remove
  it — never weaken the type to satisfy the test.
