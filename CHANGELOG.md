# Changelog

pyrepos follows [Semantic Versioning](https://semver.org/). Before 1.0, any
minor release may include breaking changes, listed under **Breaking**.

## 0.2.0 - 2026-12-31

* `jj(url, path=None, colocate=True)` works now. It clones with `jj git clone`,
  colocated unless `colocate=False`, updates with `jj git fetch`, and has its
  own status checks: `Dirty`, `Unpushed commits`, `Off trunk` and `Conflicts`.

## 0.1.0 - 2026-12-31

The first release. pyrepos is `vcs.py` from my `~/repos` bootstrap repo, as a
project of its own.

* `pyrepos clone`, `update` and `status` for a list of repos.
* The config is Python, with a DSL of two functions, `git(url, path=None)` and
  `jj(url, path=None)`. `jj` isn't implemented yet and stops with an error.
* `-c <file>` picks the config (default: `repos.py` in the current folder).
  Paths are relative to the config's folder.
* One file, standard library only, Python 3.9 or later. Runs from `curl`,
  `nix run` or a checkout.
