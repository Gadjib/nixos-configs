{ pkgs, ... }:

{
  home.packages = with pkgs; [
    # Packages added by the interactive `nix-install <pkgname>` helper.
    bitwarden-cli
    discord
    fastfetch
    ffmpeg
    glow
    (mpv.override {
      # Reuse the system's Node.js for YouTube extraction.
      yt-dlp = (yt-dlp.override { jsRuntime = nodejs; }).overrideAttrs (old: {
        makeWrapperArgs = (old.makeWrapperArgs or [ ]) ++ [
          "--add-flags"
          "--no-js-runtimes"
          "--add-flags"
          "--js-runtimes=node"
        ];
      });
    })
    vlc
    stress-ng
    texliveFull
    (callPackage ./sklauncher.nix { })
    (callPackage ./tlauncher.nix { })
    (callPackage ./artcraft-launcher.nix { })
    qbittorrent
    zip
    (callPackage ./spotify.nix { })
    obsidian
    libreoffice-qt6
    openmw
    openttd
    zed-editor
    reaper
  ];
}
