# pyrepos

## The principle

* **Runtime:** `pyrepos.py` is the whole tool. It stays one file, uses only the
  standard library, and runs on Python 3.9 or later. Don't add runtime
  dependencies, split it into modules, or use syntax or stdlib APIs newer than
  3.9. The file is allowed to get long.
* **Development:** dev dependencies are fine. They go in the `dev` group in
  `pyproject.toml`.

## Scope

Clone, update and status, nothing more. No bulk commits, pushes or other
changes to the user's repos.

## Working here

* `nix develop` for the tools, `just pre-pr` before pushing.
* `just test-python 3.9` checks the oldest supported Python.
* Keep `version` in `flake.nix` in step with `__version__` in `pyrepos.py`.
* Ops code (release scripts, CI, recipes) isn't clever. It does the steps,
  and when anything is unexpected it stops and says what, for a person to
  take over. Automate a step once it repeats or has gone wrong, not before.
* Work is tracked in Linear (team DAV), in the pyrepos projects (`pyrepos`,
  `pyrepos: declarative`, ...). Small fixes that no open project covers go in
  Dugnad.

## How changes land

One process for every change, whether Dave writes it, works with an agent, or
hands a card to an agent alone. Only who does the work changes.

1. Each change starts from a card with a checkable `Done when`.
2. Work on a branch named for the card, e.g. `dav-198-jj-backend`.
3. Run `just pre-pr`. When the change touches `pyrepos.py`, also run
   `just test-all-pythons`.
4. Push and open a PR. Its title is a conventional commit, because squash makes
   it the commit title on `main`. The body says what changed and how it was
   checked, and links the card with `Refs DAV-123`. Never use `Fixes` or
   `Closes`.
5. CI is green and Dave merges by squash. Agents never merge.

GitHub enforces this. `main` is protected: a PR is required, the On Commit
checks must pass on a branch that's up to date with `main`, and the rules
apply to admins too, so nobody pushes to `main` directly. The required checks
are listed by name (`check`, `test (ubuntu-latest, 3.9)` and
`test (ubuntu-latest, 3.14)`), so a change to the job names or the matrix in
`on-commit.yml` also means updating the branch protection.

### CI

* **On Commit** (`on-commit.yml`) runs on every push: lint, and tests on Linux
  with the oldest and newest Python. It's fast, and it's what merges wait for.
* **Nightly** (`nightly.yml`) runs the full matrix, every Python on Linux plus
  macOS, on `main` when it has changed since the last green nightly. A failed
  nightly is rerun once (`nightly-retry.yml`). If it fails again, GitHub emails
  Dave, and fixing it is the next card.
* pyrepos is stdlib only, so a break on just macOS or just a middle Python
  version is unlikely. That's why those don't block merges.

### Cards and PRs

* A card does one thing, and it can take several PRs, even in other repos.
  Merging a PR never closes a card.
* A feature or fix is done once it's on `main`, so its `Done when` never
  includes a release. The release is its own card (see Releasing).
* Before closing a card, post a comment on it with one line per `Done when`
  item, each linked to its evidence (a PR, a CI run, a command and its output).
  Then ask Dave. Keep it short on cards Dave worked on himself, since most of
  the evidence is in the PR already.
* For an agent working alone, evidence is something Dave can rerun or click,
  not a claim. Its PR also gets a `/code-review` pass in a fresh session.

### Public vs private

The repo is public and Linear is private. Until DAV-207 settles this, PRs and
commit messages stick to the facts of the change and link to the card. The
fuller context, and anything that names local paths or private repos, goes on
the card.

## Releasing

Users pin pyrepos to a tag (the `curl` line in the README, and `~/repos`), so
nothing reaches them until a release. A release has its own card,
`Release X.Y.Z`, made from the "Release X.Y.Z (pyrepos)" template in Linear.
The template's `Done when` is the full checklist, including the gates that
wait for Dave. A release is a PR like any other change:

1. Pick the version. Before 1.0, anything that's not just a fix is a minor
   bump (0.1.0 to 0.2.0), and so is any breaking change in the sense of the
   README's Stability section. Fixes alone are a patch bump.
2. Run `just release-prep X.Y.Z DAV-123` on a clean, up-to-date `main`,
   with the release card. On `release-X.Y.Z` it:
   * sets `__version__` in `pyrepos.py` and `version` in `flake.nix`
   * renames `Unreleased` in `CHANGELOG.md` to `X.Y.Z - <date>`, with
     breaking changes under **Breaking**
   * moves the `curl` pin in `README.md` to `vX.Y.Z`
   * runs `just pre-pr` and `just test-all-pythons`, and opens the PR
     `chore: release X.Y.Z`
3. After Dave merges it, run `just release-tag` on `main`. It runs the Nightly
   on the release's squash commit and waits, so the full matrix has seen the
   release. Only when that's green does it tag `vX.Y.Z`, push the tag, and
   check the README's `curl` line against it.
4. Move the users onto it. The template lists every one. For `~/repos` that
   means moving the pin in its README, plus any `repos.py` change that needed
   the release (switching a repo to `jj(...)`, say). Each is a separate change
   in that repo, under the release's card.
