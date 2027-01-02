# this is the default so that when you run `just` you get a nice interface
# for selecting a command
chose-a-command:
	just --choose

# run before every push: everything that must be green
pre-pr: check test

# --- test: is the code correct? offline, run constantly ---

test:
    uv run pytest

# just test-one tests/test_git.py::test_status
test-one TEST:
    uv run pytest "{{TEST}}" -v

# the tool promises Python 3.9+, so test on an exact version (CI runs each)
test-python VERSION:
    uv run --isolated --python {{VERSION}} pytest

test-all-pythons:
    for v in 3.9 3.10 3.11 3.12 3.13 3.14; do just test-python $v || exit 1; done

# --- release: see Releasing in CLAUDE.md ---

# open the release PR: just release-prep 0.2.2 DAV-123
release-prep VERSION CARD:
    python3 scripts/release.py prep {{VERSION}} {{CARD}}

# after the release PR is merged: Nightly, tag, and check the curl line
release-tag:
    python3 scripts/release.py tag

# --- check: is the code clean? ---

check:
    ruff check .
    ruff format --check .

# --- fix: make it clean ---

fix:
    ruff format .
    ruff check --fix .
