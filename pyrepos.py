#!/usr/bin/env python3
"""pyrepos: clone, update and check the status of a list of repos.

The repo list lives in a config file, repos.py by default. The config is
Python, run with two functions already defined:

    git(url, path=None)   clone and manage the repo with git
    jj(url, path=None)    clone and manage the repo with jj (not implemented yet)

Each call adds one repo. path is relative to the config file's folder and
defaults to owner/name from the url, lowercased.

This file is the whole tool. It uses only the standard library and runs on
Python 3.9 or later, so it works anywhere git and python3 are installed.
"""

__version__ = "0.1.0"

import argparse
import os
import runpy
import subprocess
import sys


def dir_exists(directory):
    return os.path.isdir(directory)


class Repo(object):
    def __init__(self, url, path=None, root="."):
        self.url = url
        self.local_dir = path if path is not None else self._default_dir()
        self.target_dir = os.path.join(root, self.local_dir)

    @property
    def project_name(self):
        proj = self.url.split(":")[1]
        return os.path.splitext(proj)[0]

    def _default_dir(self):
        return self.project_name.lower()

    def _run(self, command, cwd=None):
        subprocess.call(command, cwd=cwd)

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
            self._run(["git", "clone", self.url, self.target_dir])

    def update(self):
        if not dir_exists(self.target_dir):
            print("Repo %s, not found, please clone" % self.local_dir)
        else:
            print("Updating %s" % self.local_dir)
            self._run(["git", "pull"], cwd=self.target_dir)

    def status(self):
        if not dir_exists(self.target_dir):
            print("Repo %s, not found, please clone" % self.local_dir)
        else:
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=self.target_dir,
                capture_output=True,
                text=True,
            )
            if bool(result.stdout.strip()):
                print("Dirty: %s" % self.local_dir)

            unpushed = subprocess.run(
                ["git", "log", "@{u}..HEAD", "--oneline"],
                cwd=self.target_dir,
                capture_output=True,
                text=True,
            )
            if unpushed.returncode != 0:
                print("No upstream: %s" % self.local_dir)
            elif unpushed.stdout.strip():
                print("Unpushed commits: %s" % self.local_dir)

            branch = subprocess.run(
                ["git", "branch", "--show-current"],
                cwd=self.target_dir,
                capture_output=True,
                text=True,
            )
            if branch.returncode == 0:
                current = branch.stdout.strip()
                if current == "":
                    print("Detached HEAD: %s" % self.local_dir)
                elif current not in ("main", "master"):
                    print("On branch %s: %s" % (current, self.local_dir))

            stash = subprocess.run(
                ["git", "stash", "list"],
                cwd=self.target_dir,
                capture_output=True,
                text=True,
            )
            if stash.returncode == 0 and stash.stdout.strip():
                print("Has stashes: %s" % self.local_dir)

            if os.path.exists(
                os.path.join(self.target_dir, ".git", "MERGE_HEAD")
            ) or os.path.isdir(os.path.join(self.target_dir, ".git", "rebase-merge")):
                print("Operation in progress: %s" % self.local_dir)


class JJ(Repo):
    def _not_yet(self):
        raise NotImplementedError("jj repos are not supported yet: %s" % self.local_dir)

    def clone(self):
        self._not_yet()

    def update(self):
        self._not_yet()

    def status(self):
        self._not_yet()


def load_config(config_path):
    """Run the config file and return the repos it lists, in order."""
    root = os.path.dirname(os.path.abspath(config_path))
    repos = []

    def git(url, path=None):
        repos.append(Git(url, path, root))

    def jj(url, path=None):
        repos.append(JJ(url, path, root))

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
    try:
        for repo in repos:
            if args.command == "update":
                repo.update()
            elif args.command == "status":
                repo.status()
            else:
                repo.clone()
    except NotImplementedError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
