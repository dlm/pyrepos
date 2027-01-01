"""pyrepos as a command, run in a subprocess."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import pyrepos
from helpers import write

PYREPOS = str(Path(__file__).parent.parent / "pyrepos.py")


def run_pyrepos(cwd, *args, env=None):
    return subprocess.run(
        [sys.executable, PYREPOS, *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        env=env,
    )


def env_with_only(tmp_path, tool):
    """The environment with a PATH that has only tool on it, so the other of
    git and jj is missing."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / tool).symlink_to(shutil.which(tool))
    return dict(os.environ, PATH=str(bin_dir))


def test_reads_repos_py_from_the_current_folder(tmp_path):
    write(tmp_path / "repos.py", "git('a:b/c.git')\n")
    result = run_pyrepos(tmp_path, "status")
    assert result.returncode == 0
    assert result.stdout == "Repo b/c, not found, please clone\n"


def test_c_points_at_another_config(tmp_path):
    write(tmp_path / "sub" / "other.py", "git('a:b/c.git')\n")
    result = run_pyrepos(tmp_path, "-c", "sub/other.py", "status")
    assert result.returncode == 0
    assert result.stdout == "Repo b/c, not found, please clone\n"


def test_missing_config_is_an_error(tmp_path):
    result = run_pyrepos(tmp_path, "status")
    assert result.returncode == 1
    assert result.stderr == "Config file not found: repos.py\n"


def test_jj_repos_run_too(tmp_path):
    write(tmp_path / "repos.py", "jj('git@github.com:dlm/nixos.git')\n")
    result = run_pyrepos(tmp_path, "status")
    assert result.returncode == 0
    assert result.stdout == "Repo dlm/nixos, not found, please clone\n"


def test_version(tmp_path):
    result = run_pyrepos(tmp_path, "--version")
    assert result.stdout == "pyrepos %s\n" % pyrepos.__version__


def test_runs_when_piped_to_python(tmp_path):
    """curl .../pyrepos.py | python3 - status"""
    write(tmp_path / "repos.py", "git('a:b/c.git')\n")
    result = subprocess.run(
        [sys.executable, "-", "status"],
        cwd=tmp_path,
        input=Path(PYREPOS).read_text(),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout == "Repo b/c, not found, please clone\n"


# A missing tool: each repo that needs it gets one line, the others are checked
# as usual, and pyrepos exits 1 at the end.

CONFIG = "jj(%r, 'org/jj')\ngit(%r, 'org/git')\njj(%r, 'org/jj2')\n"


@pytest.fixture
def mixed(world):
    """A config with a jj repo, a git repo and another jj repo, all cloned
    and all dirty, so status has something to print for each."""
    url = str(world.remote)
    write(world.root / "repos.py", CONFIG % (url, url, url))
    for repo in pyrepos.load_config(str(world.root / "repos.py")):
        repo.clone()
        write(Path(repo.target_dir) / "untracked", "x\n")
    return world


def test_status_without_jj(mixed, tmp_path):
    result = run_pyrepos(mixed.root, "status", env=env_with_only(tmp_path, "git"))
    assert result.stdout.splitlines() == [
        "jj not found: org/jj",
        "Dirty: org/git",
        "jj not found: org/jj2",
    ]
    assert result.returncode == 1


def test_status_without_git(mixed, tmp_path):
    result = run_pyrepos(mixed.root, "status", env=env_with_only(tmp_path, "jj"))
    assert result.stdout.splitlines() == [
        "Dirty: org/jj",
        "git not found: org/git",
        "Dirty: org/jj2",
    ]
    assert result.returncode == 1


def test_update_without_jj(mixed, tmp_path):
    env = dict(env_with_only(tmp_path, "git"), LC_ALL="C")
    result = run_pyrepos(mixed.root, "update", env=env)
    assert result.stdout.splitlines() == [
        "Updating org/jj",
        "jj not found: org/jj",
        "Updating org/git",
        "Already up to date.",
        "Updating org/jj2",
        "jj not found: org/jj2",
    ]
    assert result.returncode == 1


def test_output_is_in_order_when_piped(world):
    """pyrepos's lines and git's share stdout, so they have to come out in
    the order they happened even when stdout isn't a terminal."""
    url = str(world.remote)
    write(world.root / "repos.py", "git(%r, 'org/a')\ngit(%r, 'org/b')\n" % (url, url))
    env = dict(os.environ, LC_ALL="C")  # git's messages in English
    run_pyrepos(world.root, "clone", env=env)
    result = run_pyrepos(world.root, "update", env=env)
    assert result.stdout.splitlines() == [
        "Updating org/a",
        "Already up to date.",
        "Updating org/b",
        "Already up to date.",
    ]


def test_clone_without_git(world, tmp_path):
    url = str(world.remote)
    write(world.root / "repos.py", "git(%r, 'org/git')\n" % url)
    result = run_pyrepos(world.root, "clone", env=env_with_only(tmp_path, "jj"))
    assert result.stdout.splitlines() == ["Running org/git", "git not found: org/git"]
    assert result.returncode == 1


def test_jj_update_without_git(mixed, tmp_path):
    """jj runs git to fetch, so a jj repo needs git too."""
    result = run_pyrepos(mixed.root, "update", env=env_with_only(tmp_path, "jj"))
    assert result.stdout.splitlines() == [
        "Updating org/jj",
        "git not found: org/jj",
        "Updating org/git",
        "git not found: org/git",
        "Updating org/jj2",
        "git not found: org/jj2",
    ]
    assert result.returncode == 1


def test_status_with_both_tools_exits_0(mixed):
    result = run_pyrepos(mixed.root, "status")
    assert result.returncode == 0
