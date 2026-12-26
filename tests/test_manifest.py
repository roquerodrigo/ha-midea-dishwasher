import json
import tomllib
from pathlib import Path

import homeassistant
import midea_dishwasher_api

REPO_ROOT = Path(__file__).parent.parent
MANIFEST_PATH = REPO_ROOT / "custom_components" / "midea_dishwasher" / "manifest.json"
PYPROJECT_PATH = REPO_ROOT / "pyproject.toml"

SDK_NAME = "midea-dishwasher-api"


def _manifest_sdk_requirement() -> str:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return next(
        requirement
        for requirement in manifest["requirements"]
        if requirement.startswith(SDK_NAME)
    )


def _dev_group_sdk_requirement() -> str:
    pyproject = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))
    return next(
        requirement
        for requirement in pyproject["dependency-groups"]["dev"]
        if requirement.startswith(SDK_NAME)
    )


def test_manifest_installs_the_sdk_version_the_tests_run_against():
    assert _manifest_sdk_requirement() == _dev_group_sdk_requirement()


def test_manifest_pins_the_sdk_exactly():
    assert f"{SDK_NAME}==" in _manifest_sdk_requirement()


def test_the_debug_log_includes_the_sdk():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest["loggers"] == [midea_dishwasher_api.__name__]


def test_home_assistant_does_not_use_the_sdk():
    """An exact pin of a library of Home Assistant is refused by hassfest."""
    components = Path(homeassistant.__file__).parent / "components"
    assert not [
        path
        for path in components.glob("*/manifest.json")
        if SDK_NAME in path.read_text(encoding="utf-8")
    ]
