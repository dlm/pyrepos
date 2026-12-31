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
