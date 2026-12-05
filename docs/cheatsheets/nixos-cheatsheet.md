# NixOS cheatsheet

## Rebuild

```bash
cd /home/ilya/nixos-config
git diff
nh os test /home/ilya/nixos-config
git add -A
git commit -m "Describe the configuration change"
nh os switch /home/ilya/nixos-config
sudo nixos-rebuild test --flake .#thinkpad-nix
sudo nixos-rebuild switch --flake .#thinkpad-nix
```

## Rollback

- После `test` вернитесь в сохранённое рабочее поколение [перезагрузкой или активацией системного профиля](../nixos/rollback.md#после-неудачного-test).
- После `switch` выберите рабочее поколение в GRUB или [откатите системный профиль на одно поколение](../nixos/rollback.md#после-неудачного-switch). Список поколений показывает `nixos-rebuild list-generations`.
- Для одной правки Home Manager [измените нужные строки и пересоберите NixOS](../nixos/rollback.md#rollback-home-manager).

## GC

```bash
duf
dust /nix/store
nh os info
sudo nix-collect-garbage --delete-older-than 14d
sudo nix-collect-garbage -d
```

## Packages

```bash
nix shell nixpkgs#pkg
nix run nixpkgs#pkg
nix search nixpkgs pkg
nvim home/ilya/home.nix
nvim modules/nixos/packages.nix
```

## Home Manager

```bash
systemctl status home-manager-ilya.service
journalctl -b -u home-manager-ilya.service
```

## Flakes

```bash
nix flake show
nix flake update
git diff flake.lock
nix flake check
```
