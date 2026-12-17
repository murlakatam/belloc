{
  config,
  lib,
  pkgs,
  ...
}: let
  cfg = config.programs.belloc;
in {
  options.programs.belloc = {
    enable = lib.mkEnableOption "belloc, the launcher for Belarusian game translations";
    package = lib.mkOption {
      type = lib.types.package;
      # built with the system's nixpkgs, so it shares Qt and Python with the rest of the system
      default = pkgs.callPackage ./package.nix {};
      defaultText = lib.literalMD "belloc from this flake, built with the system's nixpkgs";
      description = "The belloc package to install.";
    };
  };

  config = lib.mkIf cfg.enable {
    environment.systemPackages = [cfg.package];
    warnings = lib.optional (!config.programs.steam.enable)
      "programs.belloc: programs.steam is not enabled; belloc only finds games in Steam libraries (or folders you pick by hand).";
  };
}
