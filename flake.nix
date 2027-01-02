{
  description = "pyrepos - clone, update and check the status of a list of repos";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs?ref=nixos-26.05";
    flake-utils.url = "github:numtide/flake-utils";
    # Only for Python 3.9 and 3.10, which newer nixpkgs no longer has. pyrepos
    # promises 3.9+, so the dev shell carries every version it supports.
    nixpkgs-old.url = "github:nixos/nixpkgs?ref=nixos-24.11";
  };

  outputs =
    {
      self,
      nixpkgs,
      nixpkgs-old,
      flake-utils,
      ...
    }:
    flake-utils.lib.eachDefaultSystem (
      system:
      let
        pkgs = nixpkgs.legacyPackages.${system};
        old = nixpkgs-old.legacyPackages.${system};
      in
      {
        # The tool is one file with no dependencies, so the package is that
        # file installed as bin/pyrepos, with its shebang pointed at python3.
        packages.default = pkgs.stdenvNoCC.mkDerivation {
          pname = "pyrepos";
          version = "0.2.1";
          src = ./.;
          buildInputs = [ pkgs.python3 ];
          dontBuild = true;
          installPhase = ''
            install -Dm755 pyrepos.py $out/bin/pyrepos
          '';
          meta.mainProgram = "pyrepos";
        };

        devShells.default = pkgs.mkShell {
          packages = with pkgs; [
            git
            gh # the release recipes
            jujutsu
            just
            uv
            ruff

            # Every Python pyrepos supports. The first is the default.
            python313
            old.python39
            old.python310
            python311
            python312
            python314
          ];

          # uv uses the Pythons above, never its own downloads. Those are
          # generic Linux builds that NixOS can't run, and this way local runs
          # and CI test the same interpreters.
          UV_PYTHON_DOWNLOADS = "never";
          UV_PYTHON_PREFERENCE = "only-system";
        };
      }
    );
}
