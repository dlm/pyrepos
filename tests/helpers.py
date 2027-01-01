import subprocess


def write(path, text):
    """Write text to path (a pathlib.Path), creating folders as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def git(*args, cwd, check=True):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=check, capture_output=True, text=True
    )


def jj(*args, cwd, check=True):
    return subprocess.run(
        ["jj", "--color=never", *args],
        cwd=cwd,
        check=check,
        capture_output=True,
        text=True,
    )


class FakeRunner:
    """Stands in for pyrepos.Runner. Every call exits with code, and which()
    finds only the tools given. The commands run are kept in calls."""

    def __init__(self, code=0, tools=("git", "jj")):
        self.code = code
        self.tools = tools
        self.calls = []

    def call(self, command, cwd=None):
        self.calls.append(command)
        return self.code

    def which(self, tool):
        return tool in self.tools
