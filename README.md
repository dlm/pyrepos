# pyrepos

pyrepos clones, updates and checks the status of a list of repos. The list is
a config file written in Python, so a simple list stays simple and anything
more is plain Python.

    pyrepos clone     # clone the repos that aren't cloned yet
    pyrepos update    # pull (or jj git fetch) every repo
    pyrepos status    # show which repos have something left undone

That's all it does. There are no bulk commits, pushes or other changes to your
repos.

pyrepos is one file, `pyrepos.py`, that uses only the Python standard library
and runs on Python 3.9 or later. Anywhere you have git and python3, you can run
it with nothing to install.

## The config

The config is Python. The DSL is two functions, one call per repo:

```python
# repos.py
git('git@github.com:dlm/env.git')
git('git@github.com:dlm/msu-cave.git', path='dlm/cave')
jj('git@github.com:dlm/nixos.git')
```

* `git(url, path=None)` clones and manages the repo with git.
* `jj(url, path=None, colocate=True)` does the same with
  [jj](https://jj-vcs.github.io/jj/), on a git remote. Clones are colocated, so
  git works in them too. Pass `colocate=False` for a jj-only clone.

`path` is where the repo goes, relative to the config file's folder. It
defaults to the owner and name from the url, lowercased, so
`git@github.com:compTAG/r-tda.git` goes to `comptag/r-tda`.

Because the config is Python, you can use variables, loops and `if` when they
help:

```python
gh = 'git@github.com:'
for name in ['pytest', 'pluggy']:
    git(gh + 'pytest-dev/' + name + '.git')

# or define your own functions on top of git() and jj()
def mine(name, vcs=git):
    vcs('git@github.com:dlm/' + name + '.git')

mine('env')
mine('nixos', vcs=jj)
```

It also means pyrepos runs whatever code the config contains, so only use
configs you trust.

See [`examples/repos.py`](examples/repos.py) for a fuller example.

## Running it

pyrepos reads `repos.py` from the current folder. Pass `-c <file>` before the
command to use another one. With no command, it clones.

**With nothing installed**, pinned to a release:

    curl -fsSL https://raw.githubusercontent.com/dlm/pyrepos/v0.2.0/pyrepos.py | python3 - clone

**With Nix:**

    nix run github:dlm/pyrepos -- status

**From a checkout:**

    ./pyrepos.py status

## Status

`pyrepos status` prints nothing for a repo with nothing left undone. Otherwise
it prints one line for each of these:

* uncommitted changes (`Dirty`)
* commits not pushed to the upstream (`Unpushed commits`)
* no upstream branch (`No upstream`)
* a branch other than `main` or `master` (`On branch ...`), or a detached HEAD
* stashes (`Has stashes`)
* a merge or rebase in progress (`Operation in progress`)

For a jj repo it runs jj's version of these checks instead, and never the git
ones. git sees a detached HEAD in a colocated jj repo almost all the time, so
its checks would be false alarms. jj's checks are:

* the working-copy commit `@` has changes or a description (`Dirty`)
* a bookmark points at a commit that no remote has, because it's ahead or was
  never pushed (`Unpushed commits`)
* `@` is built on commits that aren't in `trunk()` or a local `main` or
  `master` (`Off trunk`). Being behind trunk is fine.
* conflicted commits (`Conflicts`)

jj has no stashes, so there's no check for them. If jj can't read the repo,
status prints `jj failed`.

`update` runs `jj git fetch` for a jj repo. Local bookmarks that track the
remote move with it, but your own work is never rebased.

## Exit codes

* **0:** pyrepos got through every repo.
* **1:** a tool was missing, or the config file is missing or raised an error.
* **2:** the command or a flag is wrong (`pyrepos bogus`).

When git or jj isn't on the PATH, each repo that needs it gets one line, such
as `jj not found: dlm/nixos`, and pyrepos goes on to the next repo. It exits 1
once every repo has had its turn. jj repos need git too, because jj runs git
to clone and fetch.

A git or jj command that fails doesn't change the exit code yet.

## Stability

pyrepos is pre-1.0, so any 0.x minor release (0.1 to 0.2, say) may include
breaking changes. Patch releases (0.1.0 to 0.1.1) only fix things. Breaking
means a change to any of these:

* the DSL: `git()`, `jj()` and their arguments
* command names and flags
* how paths are worked out
* what `status` prints, since you might grep it
* exit codes

Removing repos that are no longer in the config is the next big change on the
way. [CHANGELOG.md](CHANGELOG.md) lists what changed in each release, with
breaking changes called out. If you fetch pyrepos with `curl`, pin it to a tag
as shown above, and move the pin when you're ready.

## Development

The tool has no dependencies, but development uses a few tools: pytest and
ruff, run through uv. `nix develop` gives you all of them, plus just.

    just test               # run the tests
    just test-python 3.9    # run them on one exact Python version
    just check              # lint and format check
    just fix                # format and fix what can be fixed

Every push runs the tests on Linux with the oldest and newest supported Python
(3.9 and 3.14). A nightly run covers the rest: Python 3.9 through 3.14 on
Linux, and 3.9 and 3.14 on macOS.

## Contributing

pyrepos is a personal tool, so it's mostly just me working on it. Every
change, mine included, lands through a pull request that's squash-merged
once CI is green. Nothing is pushed to `main` directly.

## License

MIT
