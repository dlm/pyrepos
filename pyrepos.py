#!/usr/bin/env python3
"""pyrepos: clone, update and check the status of a list of repos.

The repo list lives in a config file, repos.py by default. The config is
Python, run with two functions already defined:

    git(url, path=None)   clone and manage the repo with git
    jj(url, path=None, colocate=True)
                          clone and manage the repo with jj, on a git remote

Each call adds one repo. path is relative to the config file's folder and
defaults to owner/name from the url, lowercased. jj clones are colocated (git
works in them too) unless colocate is False.

This file is the whole tool. It uses only the standard library and runs on
Python 3.9 or later, so it works anywhere git and python3 are installed.
"""

__version__ = "0.2.0"

import argparse
import os
import runpy
import shutil
import subprocess
import sys


def dir_exists(directory):
    return os.path.isdir(directory)


class ToolNotFound(Exception):
    """The program a command runs, git or jj, isn't on the PATH."""

    def __init__(self, tool):
        super(ToolNotFound, self).__init__(tool)
        self.tool = tool


class Runner(object):
    """Runs git and jj. It's the only place pyrepos starts a process, so a test
    can hand a repo a fake one. A missing program is a ToolNotFound for main()
    to report, not a traceback."""

    def call(self, command, cwd=None):
        """Run a command with its output going to the terminal, and return
        its exit code."""
        # The command writes straight to our stdout. When that's a pipe or a
        # file, Python holds our own lines back until exit, so flush them
        # first to keep the output in order.
        sys.stdout.flush()
        return self._guard(subprocess.call, command, cwd=cwd)

    def capture(self, command, cwd=None):
        """Run a command with its output captured, and return the
        CompletedProcess."""
        return self._guard(
            subprocess.run, command, cwd=cwd, capture_output=True, text=True
        )

    def which(self, tool):
        """Whether tool is on the PATH."""
        return shutil.which(tool) is not None

    def _guard(self, run, command, **kwargs):
        try:
            return run(command, **kwargs)
        except FileNotFoundError as e:
            # a missing cwd raises this too, naming the folder instead
            if e.filename != command[0]:
                raise
            raise ToolNotFound(command[0])


class Repo(object):
    def __init__(self, url, path=None, root=".", runner=None):
        self.url = url
        self.local_dir = path if path is not None else self._default_dir()
        self.target_dir = os.path.join(root, self.local_dir)
        self.runner = runner if runner is not None else Runner()

    @property
    def project_name(self):
        proj = self.url.split(":")[1]
        return os.path.splitext(proj)[0]

    def _default_dir(self):
        return self.project_name.lower()

    def clone(self):
        raise NotImplementedError

    def update(self):
        raise NotImplementedError

    def status(self):
        raise NotImplementedError


class Git(Repo):
    def clone(self):
        if dir_exists(self.target_dir):
            print("Skipping %s, already cloned" % self.local_dir)
        else:
            print("Running %s" % self.local_dir)
            self.runner.call(["git", "clone", self.url, self.target_dir])

    def update(self):
        if not dir_exists(self.target_dir):
            print("Repo %s, not found, please clone" % self.local_dir)
        else:
            print("Updating %s" % self.local_dir)
            self.runner.call(["git", "pull"], cwd=self.target_dir)

    def status(self):
        if not dir_exists(self.target_dir):
            print("Repo %s, not found, please clone" % self.local_dir)
        else:
            result = self.runner.capture(
                ["git", "status", "--porcelain"],
                cwd=self.target_dir,
            )
            if bool(result.stdout.strip()):
                print("Dirty: %s" % self.local_dir)

            unpushed = self.runner.capture(
                ["git", "log", "@{u}..HEAD", "--oneline"],
                cwd=self.target_dir,
            )
            if unpushed.returncode != 0:
                print("No upstream: %s" % self.local_dir)
            elif unpushed.stdout.strip():
                print("Unpushed commits: %s" % self.local_dir)

            branch = self.runner.capture(
                ["git", "branch", "--show-current"],
                cwd=self.target_dir,
            )
            if branch.returncode == 0:
                current = branch.stdout.strip()
                if current == "":
                    print("Detached HEAD: %s" % self.local_dir)
                elif current not in ("main", "master"):
                    print("On branch %s: %s" % (current, self.local_dir))

            stash = self.runner.capture(
                ["git", "stash", "list"],
                cwd=self.target_dir,
            )
            if stash.returncode == 0 and stash.stdout.strip():
                print("Has stashes: %s" % self.local_dir)

            if os.path.exists(
                os.path.join(self.target_dir, ".git", "MERGE_HEAD")
            ) or os.path.isdir(os.path.join(self.target_dir, ".git", "rebase-merge")):
                print("Operation in progress: %s" % self.local_dir)


class JJ(Repo):
    """A jj repo with a git remote. Clones are colocated unless colocate is
    False, but either way only jj checks them: in a colocated repo git sees a
    detached HEAD almost all the time, which would be a false alarm."""

    # What status checks, as revsets. Each one is a problem if it matches any
    # commit.
    CHECKS = [
        # the working-copy commit has changes, or a description waiting for them
        ("Dirty", '@ ~ (empty() & description(exact:""))'),
        # a bookmark points at a commit no remote has: ahead, or never pushed
        ("Unpushed commits", "bookmarks() ~ ::remote_bookmarks()"),
        # @ is built on commits that aren't in trunk or a local main/master.
        # Being behind trunk is fine, like a git checkout behind its upstream.
        (
            "Off trunk",
            '::@- ~ ::(trunk() | bookmarks(exact:"main") | bookmarks(exact:"master"))',
        ),
        ("Conflicts", "conflicts()"),
    ]

    def __init__(self, url, path=None, root=".", colocate=True, runner=None):
        super(JJ, self).__init__(url, path, root, runner)
        self.colocate = colocate

    def _run_needing_git(self, command, cwd=None):
        # jj runs git itself to clone and fetch. When git is missing, jj exits
        # 1, the same as for a network or auth failure, so look for git only
        # after a failure. Checking first would get it wrong when jj's
        # git.executable-path points at a git that isn't on the PATH.
        code = self.runner.call(command, cwd=cwd)
        if code != 0 and not self.runner.which("git"):
            raise ToolNotFound("git")

    def clone(self):
        if dir_exists(self.target_dir):
            print("Skipping %s, already cloned" % self.local_dir)
        else:
            print("Running %s" % self.local_dir)
            flag = "--colocate" if self.colocate else "--no-colocate"
            self._run_needing_git(
                ["jj", "git", "clone", flag, self.url, self.target_dir]
            )

    def update(self):
        # jj has no pull. Fetching moves the remote bookmarks, and local
        # bookmarks that track them, but never rebases local work.
        if not dir_exists(self.target_dir):
            print("Repo %s, not found, please clone" % self.local_dir)
        else:
            print("Updating %s" % self.local_dir)
            self._run_needing_git(["jj", "git", "fetch"], cwd=self.target_dir)

    def status(self):
        if not dir_exists(self.target_dir):
            print("Repo %s, not found, please clone" % self.local_dir)
            return
        for label, revset in self.CHECKS:
            result = self.runner.capture(
                ["jj", "log", "--no-graph", "--color=never", "-r", revset]
                + ["-T", 'commit_id ++ "\\n"'],
                cwd=self.target_dir,
            )
            if result.returncode != 0:
                print("jj failed: %s" % self.local_dir)
                return
            if result.stdout.strip():
                print("%s: %s" % (label, self.local_dir))


def load_config(config_path, runner=None):
    """Run the config file and return the repos it lists, in order. The repos
    share runner, a Runner by default."""
    root = os.path.dirname(os.path.abspath(config_path))
    runner = runner if runner is not None else Runner()
    repos = []

    def git(url, path=None):
        repos.append(Git(url, path, root, runner))

    def jj(url, path=None, colocate=True):
        repos.append(JJ(url, path, root, colocate, runner))

    runpy.run_path(
        config_path, init_globals={"git": git, "jj": jj}, run_name="__config__"
    )
    return repos


def parse_args():
    parser = argparse.ArgumentParser(
        prog="pyrepos",
        description="Clone, update and check the status of a list of repos.",
    )
    parser.add_argument("--version", action="version", version="pyrepos " + __version__)
    parser.add_argument(
        "-c",
        "--config",
        default="repos.py",
        help="the config file listing the repos "
        "(default: repos.py in the current folder)",
    )
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("clone", help="clone the repos (the default)")
    subparsers.add_parser("update", help="update the repos")
    subparsers.add_parser("status", help="show status of the repos")
    return parser.parse_args()


def main():
    args = parse_args()
    if not os.path.isfile(args.config):
        sys.exit("Config file not found: %s" % args.config)
    repos = load_config(args.config)
    tool_missing = False
    for repo in repos:
        try:
            if args.command == "update":
                repo.update()
            elif args.command == "status":
                repo.status()
            else:
                repo.clone()
        except ToolNotFound as e:
            print("%s not found: %s" % (e.tool, repo.local_dir))
            tool_missing = True
    if tool_missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
