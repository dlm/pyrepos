# An example pyrepos config. It's Python, run by pyrepos with two functions
# already defined:
#
#   git(url, path=None)   clone and manage the repo with git
#   jj(url, path=None)    clone and manage the repo with jj (not implemented yet)
#
# path is relative to this file's folder. It defaults to owner/name from the
# url, lowercased: git@github.com:compTAG/r-tda.git -> comptag/r-tda

# one call per repo
git("git@github.com:dlm/pyrepos.git")
git("git@github.com:pypa/sampleproject.git", path="pypa/sample")

# plain Python works when it helps
gh = "git@github.com:"
for name in ["pytest", "pluggy"]:
    git(gh + "pytest-dev/" + name + ".git")


# or define your own functions on top of git() and jj()
def mine(name, vcs=git):
    vcs("git@github.com:dlm/" + name + ".git")


mine("env")
mine("abi")
# TODO(DAV-198): uncomment once pyrepos supports jj
# mine("nixos", vcs=jj)
