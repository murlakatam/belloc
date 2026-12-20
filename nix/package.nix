{
  lib,
  python3,
  writeShellScriptBin,
  makeDesktopItem,
  runCommand,
  imagemagick,
  symlinkJoin,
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
  app = "${../launcher}/app.py";
  # Without a desktop file name Qt sets the Wayland app_id to "python3", so the window
  # would not match belloc.desktop (no icon, wrong name in the dock).
  bin = writeShellScriptBin "belloc" ''
    exec ${py}/bin/python -c '
    import runpy, sys
    from PySide6.QtGui import QGuiApplication
    QGuiApplication.setDesktopFileName("belloc")
    sys.argv[0] = "${app}"
    sys.path.insert(0, "${../launcher}")
    runpy.run_path("${app}", run_name="__main__")
    ' "$@"
  '';
  icon = runCommand "belloc-icon" {nativeBuildInputs = [imagemagick];} ''
    mkdir -p $out/share/icons/hicolor/256x256/apps
    magick '${../launcher/icon.ico}[8]' $out/share/icons/hicolor/256x256/apps/belloc.png
  '';
  desktop = makeDesktopItem {
    name = "belloc";
    desktopName = "belloc";
    comment = "Беларускія пераклады гульняў";
    exec = "belloc";
    icon = "belloc";
    categories = ["Game"];
  };
in
  symlinkJoin {
    name = "belloc";
    paths = [bin icon desktop];
  }
