#!/usr/bin/env python3
"""The pyrepos side of a release, for `just release-prep` and
`just release-tag`. See Releasing in CLAUDE.md.

It does the steps and nothing clever. When something isn't as expected, it
stops and says what, and a person takes it from there.
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_URL = "https://raw.githubusercontent.com/dlm/pyrepos/v%s/pyrepos.py"


class Stop(Exception):
    pass


# --- no side effects, tested in tests/test_release.py ---


def unreleased_section(changelog):
    """The text under ## Unreleased, or "" if there's none."""
    m = re.search(r"^## Unreleased\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    return m.group(1).strip() if m else ""


def replace_once(text, pattern, new, what):
    result, count = re.subn(pattern, new, text, count=1, flags=re.M)
    if count != 1:
        raise Stop("couldn't find %s" % what)
    return result


def bump_files(files, version, date):
    """files maps a file name to its text. Returns them with the release
    edits made."""
    return {
        "pyrepos.py": replace_once(
            files["pyrepos.py"],
            r'^__version__ = "[^"]*"$',
            '__version__ = "%s"' % version,
            "__version__ in pyrepos.py",
        ),
        "flake.nix": replace_once(
            files["flake.nix"],
            r'^(\s*)version = "[^"]*";$',
            r'\g<1>version = "%s";' % version,
            "version in flake.nix",
        ),
        "CHANGELOG.md": replace_once(
            files["CHANGELOG.md"],
            r"^## Unreleased$",
            "## %s - %s" % (version, date),
            "## Unreleased in CHANGELOG.md",
        ),
        "README.md": replace_once(
            files["README.md"],
            r"(/dlm/pyrepos/)v\d+\.\d+\.\d+/",
            r"\g<1>v%s/" % version,
            "the curl pin in README.md",
        ),
    }


def release_version_of(subject):
    """The version a release's squash commit releases, or None."""
    m = re.match(r"^chore: release (\d+\.\d+\.\d+) \(#\d+\)$", subject)
    return m.group(1) if m else None


def nightly_problem(run, sha):
    """What's wrong with this Nightly run as proof that sha is good, or
    None. A run that skipped its tests proves nothing."""
    if run["headSha"] != sha:
        return "the Nightly ran on %s, not %s" % (run["headSha"][:7], sha[:7])
    not_green = [j["name"] for j in run["jobs"] if j["conclusion"] != "success"]
    if run["conclusion"] != "success" or not_green or not run["jobs"]:
        return "the Nightly isn't all green (%s)" % ", ".join(not_green)
    return None


# --- doing things ---


def sh(*command):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise Stop(
            "%s failed:\n%s"
            % (" ".join(command[:3]), (result.stderr or result.stdout).strip())
        )
    return result.stdout.strip()


def step(message):
    print("- " + message, flush=True)


def check_clean_main(version):
    if sh("git", "branch", "--show-current") != "main":
        raise Stop("not on main")
    if sh("git", "status", "--porcelain"):
        raise Stop("the working tree has changes")
    sh("git", "fetch", "--quiet", "origin", "main")
    if sh("git", "rev-parse", "HEAD") != sh("git", "rev-parse", "origin/main"):
        raise Stop("main isn't the same as origin/main")
    if sh("git", "ls-remote", "--tags", "origin", "v" + version):
        raise Stop("v%s already exists" % version)


def prep(version, card):
    if not re.match(r"^\d+\.\d+\.\d+$", version):
        raise Stop("not a version (X.Y.Z): %s" % version)
    check_clean_main(version)
    names = ["pyrepos.py", "flake.nix", "CHANGELOG.md", "README.md"]
    files = {name: (ROOT / name).read_text() for name in names}
    changes = unreleased_section(files["CHANGELOG.md"])
    if not changes:
        raise Stop("CHANGELOG.md has nothing under Unreleased")
    today = datetime.date.today().isoformat()
    bumped = bump_files(files, version, today)

    branch = "release-" + version
    sh("git", "switch", "--quiet", "-c", branch)
    for name in names:
        (ROOT / name).write_text(bumped[name])
    step("bumped to %s on %s" % (version, branch))
    for recipe in ("pre-pr", "test-all-pythons"):
        step("just " + recipe)
        if subprocess.run(["just", recipe], cwd=ROOT).returncode != 0:
            raise Stop("just %s failed, on %s, uncommitted" % (recipe, branch))

    title = "chore: release " + version
    sh("git", "commit", "--quiet", "-am", "%s\n\nRefs %s" % (title, card))
    sh("git", "push", "--quiet", "-u", "origin", branch)
    body = (
        "## What changed\n\n%s\n\n## How it was checked\n\n"
        "`just release-prep`: version bumped in `pyrepos.py` and `flake.nix`, "
        "CHANGELOG dated, README pin moved, `just pre-pr` and "
        "`just test-all-pythons` green.\n\nRefs %s\n" % (changes, card)
    )
    url = sh("gh", "pr", "create", "--base", "main", "--title", title, "--body", body)
    step("opened " + url)


def tag():
    subject = sh("git", "log", "-1", "--format=%s")
    version = release_version_of(subject)
    if version is None:
        raise Stop("HEAD isn't a release's squash commit: %s" % subject)
    check_clean_main(version)
    sha = sh("git", "rev-parse", "HEAD")

    # gh prints the new run's URL, which ends in its id
    url = sh("gh", "workflow", "run", "nightly.yml", "--ref", "main").split()[-1]
    step("Nightly: " + url)
    run_id = url.rstrip("/").split("/")[-1]
    subprocess.run(["gh", "run", "watch", run_id], cwd=ROOT, capture_output=True)
    run = json.loads(
        sh("gh", "run", "view", run_id, "--json", "conclusion,headSha,jobs")
    )
    problem = nightly_problem(run, sha)
    if problem:
        raise Stop(problem + ". Nothing was tagged.")
    step("Nightly green on %s" % sha[:7])

    sh("git", "tag", "v" + version, sha)
    sh("git", "push", "--quiet", "origin", "v" + version)
    step("tagged and pushed v" + version)

    # the README's curl line
    got = subprocess.run(
        "curl -fsSL %s | %s - --version" % (RAW_URL % version, sys.executable),
        shell=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if got != "pyrepos " + version:
        raise Stop("the curl line printed %r" % got)
    step("the curl line prints " + got)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prep")
    p.add_argument("version")
    p.add_argument("card")
    sub.add_parser("tag")
    args = parser.parse_args()
    try:
        if args.command == "prep":
            prep(args.version, args.card)
        elif args.command == "tag":
            tag()
    except Stop as e:
        sys.exit("stopped: %s" % e)


if __name__ == "__main__":
    main()
