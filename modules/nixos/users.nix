{ pkgs, ... }:

{
  programs.fish.enable = true;
  # Use Fish's bundled and package-provided completions. Parsing every
  # installed man page creates hundreds of local derivations on switches.
  programs.fish.generateCompletions = false;

  users.users.ilya = {
    isNormalUser = true;
    description = "ilya";
    extraGroups = [ "networkmanager" "wheel" "docker" ];
    shell = pkgs.fish;
  };
}
