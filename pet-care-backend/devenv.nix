{
  pkgs,
  lib,
  config,
  ...
}: {
  # devenv.sh/languages/
  languages = {
    javascript = {
      enable = true;
      package = pkgs.nodejs;
    };
  };

  # See full reference at https://devenv.sh/reference/options/
}
