"""The git backend, against real git with a local bare repo as the remote."""

import pytest

import pyrepos
from helpers import git, write


@pytest.fixture
def repo(world):
    return pyrepos.Git(str(world.remote), "org/repo", str(world.root))


def run(action, capsys):
    """Run a repo action and return the lines pyrepos printed. Output from the
    git commands it runs is captured by pytest separately, so it isn't here."""
    capsys.readouterr()
    action()
    return capsys.readouterr().out.splitlines()


def test_clone_creates_the_repo_at_its_path(world, repo, capsys):
    assert run(repo.clone, capsys) == ["Running org/repo"]
    assert (world.work / ".git").is_dir()


def test_clone_skips_a_repo_already_cloned(repo, capsys):
    repo.clone()
    assert run(repo.clone, capsys) == ["Skipping org/repo, already cloned"]


def test_update_pulls_new_commits(world, repo, capsys):
    repo.clone()
    world.commit(world.seed, "g", "new\n")
    git("push", cwd=world.seed)
    assert run(repo.update, capsys) == ["Updating org/repo"]
    assert (world.work / "g").exists()


def test_update_and_status_report_a_missing_repo(repo, capsys):
    expected = ["Repo org/repo, not found, please clone"]
    assert run(repo.update, capsys) == expected
    assert run(repo.status, capsys) == expected


# Each case: how to put the clone in a state, then what status should print.


def clean(world):
    pass


def dirty(world):
    write(world.work / "untracked", "x\n")


def unpushed(world):
    world.commit(world.work, "g", "local\n")


def branch_with_no_upstream(world):
    git("checkout", "-b", "feature", cwd=world.work)


def detached_head(world):
    git("checkout", "--detach", cwd=world.work)


def stash(world):
    write(world.work / "f", "changed\n")
    git("stash", cwd=world.work)


def merge_in_progress(world):
    git("checkout", "-b", "other", cwd=world.work)
    world.commit(world.work, "f", "theirs\n")
    git("checkout", "main", cwd=world.work)
    world.commit(world.work, "f", "ours\n")
    merge = git("merge", "other", cwd=world.work, check=False)
    assert merge.returncode != 0, "expected a merge conflict"


@pytest.mark.parametrize(
    "setup, expected",
    [
        (clean, []),
        (dirty, ["Dirty: org/repo"]),
        (unpushed, ["Unpushed commits: org/repo"]),
        (
            branch_with_no_upstream,
            ["No upstream: org/repo", "On branch feature: org/repo"],
        ),
        (detached_head, ["No upstream: org/repo", "Detached HEAD: org/repo"]),
        (stash, ["Has stashes: org/repo"]),
        (
            merge_in_progress,
            [
                "Dirty: org/repo",
                "Unpushed commits: org/repo",
                "Operation in progress: org/repo",
            ],
        ),
    ],
    ids=lambda case: case.__name__ if callable(case) else None,
)
def test_status(world, repo, capsys, setup, expected):
    repo.clone()
    setup(world)
    assert run(repo.status, capsys) == expected
