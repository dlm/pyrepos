"""pyrepos as a command, run in a subprocess."""

import subprocess
import sys
from pathlib import Path

import pyrepos
from helpers import write

PYREPOS = str(Path(__file__).parent.parent / "pyrepos.py")


def run_pyrepos(cwd, *args):
    return subprocess.run(
        [sys.executable, PYREPOS, *args], cwd=cwd, capture_output=True, text=True
    )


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


def test_jj_repo_stops_with_an_error(tmp_path):
    write(tmp_path / "repos.py", "jj('git@github.com:dlm/nixos.git')\n")
    result = run_pyrepos(tmp_path, "status")
    assert result.returncode == 1
    assert result.stderr == "jj repos are not supported yet: dlm/nixos\n"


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
