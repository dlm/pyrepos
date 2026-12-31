"""The jj backend, against real jj with a local bare git repo as the remote."""

import pytest

import pyrepos
from helpers import git, jj, write


@pytest.fixture
def repo(world):
    return pyrepos.JJ(str(world.remote), "org/repo", str(world.root))


def run(action, capsys):
    """Run a repo action and return the lines pyrepos printed. Output from the
    jj commands it runs is captured by pytest separately, so it isn't here."""
    capsys.readouterr()
    action()
    return capsys.readouterr().out.splitlines()


def log(cwd, revset, template):
    return jj("log", "--no-graph", "-r", revset, "-T", template, cwd=cwd).stdout


def test_clone_is_colocated_by_default(world, repo, capsys):
    assert run(repo.clone, capsys) == ["Running org/repo"]
    assert (world.work / ".jj").is_dir()
    assert (world.work / ".git").exists()


def test_clone_can_skip_colocating(world, capsys):
    repo = pyrepos.JJ(str(world.remote), "org/repo", str(world.root), colocate=False)
    repo.clone()
    assert (world.work / ".jj").is_dir()
    assert not (world.work / ".git").exists()


def test_clone_skips_a_repo_already_cloned(repo, capsys):
    repo.clone()
    assert run(repo.clone, capsys) == ["Skipping org/repo, already cloned"]


def test_update_fetches_without_moving_local_work(world, repo, capsys):
    repo.clone()
    jj("describe", "-m", "local work", cwd=world.work)
    world.commit(world.seed, "g", "new\n")
    git("push", cwd=world.seed)
    assert run(repo.update, capsys) == ["Updating org/repo"]
    assert log(world.work, "main@origin", "description") == "change g\n"
    assert log(world.work, "@-", "description") == "change f\n"


def test_update_and_status_report_a_missing_repo(repo, capsys):
    expected = ["Repo org/repo, not found, please clone"]
    assert run(repo.update, capsys) == expected
    assert run(repo.status, capsys) == expected


def test_status_reports_a_folder_jj_cannot_read(world, repo, capsys):
    world.work.mkdir(parents=True)
    assert run(repo.status, capsys) == ["jj failed: org/repo"]


# Each case: how to put the clone in a state, then what status should print.


def clean(world):
    pass


def behind_trunk(world):
    world.commit(world.seed, "g", "new\n")
    git("push", cwd=world.seed)
    jj("git", "fetch", cwd=world.work)


def changed_file(world):
    write(world.work / "untracked", "x\n")


def described(world):
    jj("describe", "-m", "wip", cwd=world.work)


def main_ahead(world):
    write(world.work / "g", "local\n")
    jj("commit", "-m", "local", cwd=world.work)
    jj("bookmark", "move", "main", "--to", "@-", cwd=world.work)


def commit_with_no_bookmark(world):
    write(world.work / "g", "local\n")
    jj("commit", "-m", "local", cwd=world.work)


def new_bookmark(world):
    write(world.work / "g", "local\n")
    jj("commit", "-m", "local", cwd=world.work)
    jj("bookmark", "create", "feature", "-r", "@-", cwd=world.work)


def conflict(world):
    write(world.work / "f", "ours\n")
    jj("commit", "-m", "ours", cwd=world.work)
    jj("new", "main", cwd=world.work)
    write(world.work / "f", "theirs\n")
    jj("commit", "-m", "theirs", cwd=world.work)
    jj("new", 'description(exact:"ours\n")', "@-", cwd=world.work)


@pytest.mark.parametrize(
    "setup, expected",
    [
        (clean, []),
        (behind_trunk, []),
        (changed_file, ["Dirty: org/repo"]),
        (described, ["Dirty: org/repo"]),
        (main_ahead, ["Unpushed commits: org/repo"]),
        (commit_with_no_bookmark, ["Off trunk: org/repo"]),
        (new_bookmark, ["Unpushed commits: org/repo", "Off trunk: org/repo"]),
        (conflict, ["Off trunk: org/repo", "Conflicts: org/repo"]),
    ],
    ids=lambda case: case.__name__ if callable(case) else None,
)
@pytest.mark.parametrize("colocate", [True, False], ids=["colocated", "jj-only"])
def test_status(world, capsys, colocate, setup, expected):
    repo = pyrepos.JJ(str(world.remote), "org/repo", str(world.root), colocate)
    repo.clone()
    setup(world)
    assert run(repo.status, capsys) == expected
