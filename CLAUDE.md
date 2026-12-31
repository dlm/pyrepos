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
* Work is tracked in Linear (team DAV, project Dugnad).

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

GitHub enforces this. `main` is protected: a PR is required, every CI job must
pass on a branch that's up to date with `main`, and the rules apply to admins
too, so nobody pushes to `main` directly. The required checks are listed by
name, so a change to the CI job names or the matrix in `.github/workflows`
also means updating the branch protection.

### Cards and PRs

* A card does one thing, and it can take several PRs, even in other repos.
  Merging a PR never closes a card.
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
