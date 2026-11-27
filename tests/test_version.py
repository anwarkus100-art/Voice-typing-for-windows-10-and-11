import re
from pathlib import Path

from bangla_voice import __version__


def test_version_is_semver_and_matches_pyproject():
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    assert f'version = "{__version__}"' in pyproject.read_text(encoding="utf-8")


def test_changelog_mentions_current_version():
    changelog = Path(__file__).resolve().parent.parent / "CHANGELOG.md"
    assert f"## {__version__}" in changelog.read_text(encoding="utf-8")
