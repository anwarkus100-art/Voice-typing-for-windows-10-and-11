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


def test_every_library_has_one_exact_version():
    # T1.31: a library that changes by itself between two builds could break the app untested.
    root = Path(__file__).resolve().parent.parent
    for name in ("requirements.txt", "requirements-dev.txt"):
        for line in (root / name).read_text(encoding="utf-8").splitlines():
            line = line.split("#")[0].strip()
            if line and not line.startswith("-r "):
                assert re.fullmatch(r"[A-Za-z0-9_.-]+==[0-9][0-9A-Za-z.]*", line), f"{name}: {line}"
