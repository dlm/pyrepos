"""scripts/release.py: the parts that decide things, without git or gh."""

import re
from pathlib import Path

import pytest

import release

ROOT = Path(__file__).parent.parent


def test_unreleased_section():
    text = "# Changelog\n\n## Unreleased\n\n* a fix\n\n## 0.2.1 - 2027-01-01\n\n* old\n"
    assert release.unreleased_section(text) == "* a fix"
    assert (
        release.unreleased_section("# Changelog\n\n## Unreleased\n\n## 0.1.0\n") == ""
    )
    assert release.unreleased_section("# Changelog\n\n## 0.1.0\n") == ""


def real_files():
    names = ["pyrepos.py", "flake.nix", "CHANGELOG.md", "README.md"]
    files = {name: (ROOT / name).read_text() for name in names}
    # the real changelog may have no Unreleased heading between releases
    if "## Unreleased" not in files["CHANGELOG.md"]:
        files["CHANGELOG.md"] = files["CHANGELOG.md"].replace(
            "\n## ", "\n## Unreleased\n\n* a fix\n\n## ", 1
        )
    return files


def test_bump_files_edits_the_real_files():
    """Against the real files, so a change to their layout breaks this and
    not a release."""
    files = real_files()
    bumped = release.bump_files(files, "9.8.7", "2030-01-02")
    assert '__version__ = "9.8.7"' in bumped["pyrepos.py"]
    assert 'version = "9.8.7";' in bumped["flake.nix"]
    assert "## 9.8.7 - 2030-01-02\n" in bumped["CHANGELOG.md"]
    assert "## Unreleased" not in bumped["CHANGELOG.md"]
    assert "/dlm/pyrepos/v9.8.7/pyrepos.py" in bumped["README.md"]
    # nothing else changed: one line in each
    for name, text in files.items():
        old, new = text.splitlines(), bumped[name].splitlines()
        assert len(old) == len(new)
        assert sum(a != b for a, b in zip(old, new)) == 1, name


def test_bump_files_stops_when_something_is_missing():
    files = real_files()
    files["flake.nix"] = "no version here\n"
    with pytest.raises(release.Stop, match="flake.nix"):
        release.bump_files(files, "9.8.7", "2030-01-02")


@pytest.mark.parametrize(
    "subject, expected",
    [
        ("chore: release 0.2.1 (#7)", "0.2.1"),
        ("chore: release 0.2.1", None),  # not a squash commit
        ("docs: start a release from the Linear template (#9)", None),
        ("chore: release notes (#3)", None),
    ],
)
def test_release_version_of(subject, expected):
    assert release.release_version_of(subject) == expected


SHA = "c30986da2533d65af9d5755b0c7de418e43b371e"


def job(name, conclusion="success"):
    return {"name": name, "conclusion": conclusion}


@pytest.mark.parametrize(
    "run, problem",
    [
        (
            {
                "headSha": SHA,
                "conclusion": "success",
                "jobs": [job("check"), job("test")],
            },
            None,
        ),
        (
            {"headSha": "0" * 40, "conclusion": "success", "jobs": [job("check")]},
            "ran on",
        ),
        (
            {
                "headSha": SHA,
                "conclusion": "failure",
                "jobs": [job("check"), job("test (macos)", "failure")],
            },
            "test \\(macos\\)",
        ),
        (
            {
                "headSha": SHA,
                "conclusion": "success",
                "jobs": [job("changed"), job("check", "skipped")],
            },
            "isn't all green",
        ),
    ],
    ids=["green", "other-commit", "failed", "skipped-tests"],
)
def test_nightly_problem(run, problem):
    result = release.nightly_problem(run, SHA)
    if problem is None:
        assert result is None
    else:
        assert result is not None
        assert re.search(problem, result)
