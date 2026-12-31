"""Loading a config: what git() and jj() calls turn into."""

from pathlib import Path

import pytest

import pyrepos
from helpers import write

EXAMPLE = Path(__file__).parent.parent / "examples" / "repos.py"


@pytest.fixture
def load(tmp_path):
    config = tmp_path / "repos.py"

    def load(text):
        write(config, text)
        return pyrepos.load_config(str(config))

    load.config = config
    return load


def test_calls_register_repos_in_order(load):
    repos = load(
        "git('git@github.com:dlm/a.git')\n"
        "jj('git@github.com:dlm/b.git')\n"
        "git('git@github.com:dlm/c.git')\n"
    )
    assert [type(r) for r in repos] == [pyrepos.Git, pyrepos.JJ, pyrepos.Git]
    assert [r.local_dir for r in repos] == ["dlm/a", "dlm/b", "dlm/c"]


@pytest.mark.parametrize(
    "url, expected",
    [
        ("git@github.com:compTAG/r-tda.git", "comptag/r-tda"),
        ("git@github.com:dlm/muut2RSS", "dlm/muut2rss"),
        (
            "git@github.com:compTAG/comptag.github.io.git",
            "comptag/comptag.github.io",
        ),
    ],
)
def test_default_path_is_owner_and_name_lowercased(load, url, expected):
    [repo] = load("git(%r)\n" % url)
    assert repo.local_dir == expected


def test_jj_colocates_unless_told_not_to(load):
    repos = load(
        "jj('git@github.com:dlm/a.git')\n"
        "jj('git@github.com:dlm/b.git', colocate=False)\n"
    )
    assert [r.colocate for r in repos] == [True, False]


def test_path_overrides_default(load):
    [repo] = load("git('git@github.com:dlm/msu-cave.git', path='dlm/cave')\n")
    assert repo.local_dir == "dlm/cave"


def test_paths_are_relative_to_the_config_folder(load, tmp_path):
    [repo] = load("git('git@github.com:dlm/env.git')\n")
    assert repo.target_dir == str(tmp_path / "dlm" / "env")


def test_config_can_use_plain_python(load):
    repos = load(
        "gh = 'git@github.com:'\n"
        "for name in ['a', 'b']:\n"
        "    git(gh + 'dlm/' + name + '.git')\n"
    )
    assert [r.url for r in repos] == [
        "git@github.com:dlm/a.git",
        "git@github.com:dlm/b.git",
    ]


def test_config_functions_can_call_git_and_jj(load):
    repos = load(
        "def mine(name, vcs=git):\n"
        "    vcs('git@github.com:dlm/' + name + '.git')\n"
        "mine('env')\n"
        "mine('nixos', vcs=jj)\n"
    )
    assert [(type(r), r.local_dir) for r in repos] == [
        (pyrepos.Git, "dlm/env"),
        (pyrepos.JJ, "dlm/nixos"),
    ]


def test_config_sees_its_name_and_file(load):
    repos = load("git('a:b/c', path=__name__)\ngit('a:b/c', path=__file__)\n")
    assert repos[0].local_dir == "__config__"
    assert repos[1].local_dir == str(load.config)


def test_each_load_starts_fresh(load):
    load("git('git@github.com:dlm/a.git')\n")
    assert len(pyrepos.load_config(str(load.config))) == 1


def test_syntax_error_reaches_the_caller(load):
    with pytest.raises(SyntaxError) as excinfo:
        load("git('git@github.com:dlm/a.git'\n")
    assert excinfo.value.filename == str(load.config)


def test_example_config_loads_with_unique_paths():
    repos = pyrepos.load_config(str(EXAMPLE))
    paths = [r.local_dir for r in repos]
    assert paths
    assert len(paths) == len(set(paths))
