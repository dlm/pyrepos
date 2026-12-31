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
