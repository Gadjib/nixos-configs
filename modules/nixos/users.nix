{ pkgs, ... }:

{
  programs.fish.enable = true;
  programs.fish.generateCompletions = true;

  users.users.ilya = {
    isNormalUser = true;
    description = "ilya";
    extraGroups = [ "networkmanager" "wheel" "docker" ];
    shell = pkgs.fish;
  };
}
