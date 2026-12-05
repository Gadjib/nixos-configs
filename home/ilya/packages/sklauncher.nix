{
  lib,
  fetchurl,
  writeShellApplication,
  makeDesktopItem,
  symlinkJoin,
  coreutils,
  steam-run,
  jdk21,
}:

let
  version = "3.2.18";
  jar = fetchurl {
    url = "https://skmedix.pl/binaries/skl/${version}/SKlauncher-${version}.jar";
    hash = "sha256-Jac+N3Ch2NFLzlPokg4uiTqsw8cV0Psi+HjvIJDQOGM=";
  };
  launcher = writeShellApplication {
    name = "sklauncher";
    runtimeInputs = [ coreutils ];
    text = ''
      # The launcher updates its JAR in place, so keep a writable runtime copy.
      runtime_dir="''${XDG_DATA_HOME:-$HOME/.local/share}/sklauncher"
      mkdir -p "$runtime_dir"
      if [ ! -f "$runtime_dir/SKlauncher.jar" ]; then
        install -m600 ${jar} "$runtime_dir/SKlauncher.jar"
      fi

      # Downloaded Java/JavaFX and Minecraft libraries need an FHS environment.
      exec ${steam-run}/bin/steam-run ${jdk21}/bin/java \
        -Dfile.encoding=UTF-8 -jar "$runtime_dir/SKlauncher.jar" "$@"
    '';
  };
  desktop = makeDesktopItem {
    name = "sklauncher";
    desktopName = "SKlauncher";
    genericName = "Minecraft launcher";
    exec = "sklauncher";
    icon = "applications-games";
    terminal = false;
    startupWMClass = "SKlauncher";
    categories = [ "Game" ];
    keywords = [ "Minecraft" "Launcher" "Game" ];
  };
in
symlinkJoin {
  name = "sklauncher-${version}";
  paths = [ launcher desktop ];
  meta = {
    description = "SKlauncher Minecraft launcher";
    homepage = "https://skmedix.pl/";
    license = lib.licenses.unfree;
    platforms = [ "x86_64-linux" ];
    mainProgram = "sklauncher";
  };
}
