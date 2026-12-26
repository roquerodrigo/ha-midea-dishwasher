# Contributing

Bug reports, ideas and pull requests are welcome.

## Reporting a bug

Open an [issue](https://github.com/roquerodrigo/ha-midea-dishwasher/issues/new/choose)
with:

- the Home Assistant version, the integration version and the dishwasher model;
- what you did, what you expected and what happened;
- the diagnostics downloaded from the integration's menu (the address, the
  token, the key and the device ID are redacted) and the relevant debug log
  lines. The log can show the address of the dishwasher, so review it first.

## Development setup

The project uses [uv](https://docs.astral.sh/uv/). A dev container
(`.devcontainer.json`) with everything installed is also provided.

```bash
scripts/setup      # install the dev and lint dependencies into .venv
scripts/develop    # run Home Assistant at http://localhost:8123 with this integration loaded
```

`scripts/develop` uses the configuration in [`config/`](config/), with debug
logging enabled for the integration. A bare `uv sync` does not install
the lint group, so use `scripts/setup`.

## Checks

Run these before opening a pull request. CI runs the same ones, plus the Home
Assistant Marketplace validation. `pre-commit install` runs the first three on
every commit, with the same tool versions.

```bash
uv run ruff format --check .    # format
uv run ruff check .             # lint
uv run mypy                     # type-check
uv run pytest                   # tests, coverage must stay at 90 % or more
```

`scripts/lint` runs all four in that order.

The tests never reach a real dishwasher. `tests/dishwasher.py` answers in its
place, under the real library.

Read [CODE_STYLE.md](CODE_STYLE.md) before adding or restructuring code.

## Updating Home Assistant

The integration always runs on the latest stable Home Assistant. The version is
written three times, and `tests/test_versions.py` keeps the three equal:
`homeassistant` and `pytest-homeassistant` in `pyproject.toml`, and
`homeassistant` in `hacs.json`. Dependabot proposes the first two in one pull
request; push the new minimum in `hacs.json` to its branch.

## Pull requests

1. Fork the repository and branch from `main`.
2. Write commit messages as [Conventional Commits](https://www.conventionalcommits.org/).
   Releases and their notes are generated from them. Mark breaking changes
   with `!` or a `BREAKING CHANGE:` footer.
3. Update `translations/en.json` and `translations/pt-BR.json` together when
   you change user-facing strings. The tests fail when the two files, the
   program list in `services.yaml` and the library's enums disagree.
4. When you bump `midea-dishwasher-api`, change the pin in `pyproject.toml`
   and in `manifest.json` in the same pull request. A test checks that they
   match.
5. Update the README when behaviour, configuration or entities change.
6. Fill in the pull request template.

## License

Contributions are released under the project's [MIT License](LICENSE).
