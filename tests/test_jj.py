"""The jj backend. Not implemented yet (DAV-198 replaces these)."""

import pytest

import pyrepos


@pytest.mark.parametrize("action", ["clone", "update", "status"])
def test_not_implemented_yet(action):
    repo = pyrepos.JJ("git@github.com:dlm/nixos.git")
    with pytest.raises(NotImplementedError):
        getattr(repo, action)()
