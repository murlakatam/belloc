{
  lib,
  python3,
  writeShellScriptBin,
}: let
  py = python3.withPackages (ps:
    with ps; [
      (buildPythonPackage {
        pname = "belloc";
        version = "0.1.0";
        pyproject = true;
        src = lib.fileset.toSource {
          root = ../.;
          fileset = lib.fileset.unions [../pyproject.toml ../LICENSE ../core];
        };
        build-system = [setuptools];
        dependencies = [pycryptodome];
      })
      pyside6
      # glacier imports these at module top level; without them the selftest reports it broken
      numpy
      lz4
    ]);
in
  writeShellScriptBin "belloc" ''
    exec ${py}/bin/python ${../launcher}/app.py "$@"
  ''
