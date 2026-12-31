import pytest

from helpers import git, write

# Keep the user's git config (signing, hooks, pull.rebase, ...) out of the
# tests, and give commits an identity.
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
    # the same for jj
    "JJ_CONFIG": "/dev/null",
    "JJ_USER": "Test",
    "JJ_EMAIL": "test@example.com",
}


@pytest.fixture
def git_env(monkeypatch):
    for key, value in GIT_ENV.items():
        monkeypatch.setenv(key, value)


class World:
    """A bare repo as the remote, a seed checkout that pushes to it, and an
    empty work folder for pyrepos to clone into as org/repo."""

    def __init__(self, tmp_path):
        self.remote = tmp_path / "remote.git"
        self.seed = tmp_path / "seed"
        self.root = tmp_path / "work"
        self.work = self.root / "org" / "repo"
        self.seed.mkdir()
        git("init", "--bare", "-b", "main", str(self.remote), cwd=tmp_path)
        git("init", "-b", "main", cwd=self.seed)
        self.commit(self.seed, "f", "one\n")
        git("remote", "add", "origin", str(self.remote), cwd=self.seed)
        git("push", "-u", "origin", "main", cwd=self.seed)

    def commit(self, cwd, name, text):
        write(cwd / name, text)
        git("add", name, cwd=cwd)
        git("commit", "-m", "change " + name, cwd=cwd)


@pytest.fixture
def world(tmp_path, git_env):
    return World(tmp_path)
