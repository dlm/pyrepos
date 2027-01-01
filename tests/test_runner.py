"""Runner, and what the backends do with the results it gives them."""

import pytest

import pyrepos
from helpers import FakeRunner


def test_a_missing_program_is_tool_not_found(tmp_path):
    with pytest.raises(pyrepos.ToolNotFound) as e:
        pyrepos.Runner().call(["pyrepos-no-such-tool"], cwd=str(tmp_path))
    assert e.value.tool == "pyrepos-no-such-tool"


def test_a_missing_folder_is_not_tool_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        pyrepos.Runner().capture(["git", "status"], cwd=str(tmp_path / "nope"))


def test_which(tmp_path):
    assert pyrepos.Runner().which("git")
    assert not pyrepos.Runner().which("pyrepos-no-such-tool")


# jj runs git to clone and fetch, and exits 1 when git is missing, the same as
# for any other failure.


def jj_repo(tmp_path, runner):
    """A jj repo, cloned (the folder exists) so update runs."""
    (tmp_path / "org" / "repo").mkdir(parents=True)
    return pyrepos.JJ("a:org/repo.git", root=str(tmp_path), runner=runner)


def not_cloned(tmp_path, runner):
    return pyrepos.JJ("a:org/repo.git", root=str(tmp_path), runner=runner)


@pytest.mark.parametrize(
    "make, action",
    [(not_cloned, "clone"), (jj_repo, "update")],
    ids=["clone", "update"],
)
def test_jj_failing_without_git_is_git_not_found(tmp_path, capsys, make, action):
    repo = make(tmp_path, FakeRunner(code=1, tools=("jj",)))
    with pytest.raises(pyrepos.ToolNotFound) as e:
        getattr(repo, action)()
    assert e.value.tool == "git"


@pytest.mark.parametrize(
    "make, action",
    [(not_cloned, "clone"), (jj_repo, "update")],
    ids=["clone", "update"],
)
@pytest.mark.parametrize(
    "code, tools",
    [
        # some other failure (network, auth, ...), left to jj to report
        (1, ("git", "jj")),
        # jj worked, with a git that isn't on the PATH (git.executable-path)
        (0, ("jj",)),
    ],
    ids=["other-failure", "works-without-git-on-path"],
)
def test_jj_is_not_git_not_found_otherwise(tmp_path, capsys, make, action, code, tools):
    runner = FakeRunner(code, tools)
    repo = make(tmp_path, runner)
    getattr(repo, action)()
    assert runner.calls[0][:2] == ["jj", "git"]
