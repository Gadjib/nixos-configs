{ pkgs, ... }:

let
  appearance = import ../appearance.nix { inherit pkgs; };
  batteryNotifications = pkgs.writeShellApplication {
    name = "battery-notifications";
    runtimeInputs = with pkgs; [
      coreutils
      gawk
      libnotify
      upower
      zenity
    ];
    text = ''
      display_device=/org/freedesktop/UPower/devices/DisplayDevice
      notified=none
      dialog_pid=

      while true; do
        if reading=$(LC_ALL=C upower -i "$display_device") &&
          level=$(awk '
            $1 == "present:" { present = $2 }
            $1 == "state:" { state = $2 }
            $1 == "percentage:" && $2 ~ /^[0-9]+([.][0-9]+)?%$/ { percentage = $2 + 0 }
            END {
              if (present == "no" || (state != "" && state != "discharging")) {
                print "normal"
              } else if (present == "yes" && state == "discharging" && percentage != "") {
                if (percentage <= 5) print "critical"
                else if (percentage <= 15) print "low"
                else print "normal"
              }
            }
          ' <<< "$reading"); then
          case "$level" in
            critical)
              if [[ $notified != critical ]]; then
                if [[ -z $dialog_pid ]] || ! kill -0 "$dialog_pid" 2>/dev/null; then
                  zenity --warning --title="Критический заряд батареи" \
                    --text="Заряд батареи — 5% или меньше. Подключите зарядное устройство." \
                    --ok-label="Закрыть" &
                  dialog_pid=$!
                fi
                notified=critical
              fi
              ;;
            low)
              if [[ $notified == none ]] && notify-send --app-name="Батарея" \
                --icon=battery-low "Низкий заряд батареи" "Заряд батареи — 15% или меньше."; then
                notified=low
              fi
              ;;
            normal)
              notified=none
              ;;
          esac
        fi
        sleep 10
      done
    '';
  };
in

{
  services.mako = {
    enable = true;
    settings = {
      font = "${appearance.fonts.general.name} ${toString appearance.fonts.general.size}";
      background-color = "#24273acc";
      text-color = "#cad3f5ff";
      border-color = "#8aadf4ff";
      progress-color = "over #8aadf4ff";
      border-size = 2;
      border-radius = 8;
      padding = "10";
      margin = "8";
      default-timeout = 5000;
    };
  };

  systemd.user.services.battery-notifications = {
    Unit = {
      Description = "Low and critical battery notifications";
      PartOf = [ "hyprland-session.target" ];
      After = [ "hyprland-session.target" ];
    };
    Service = {
      ExecStart = "${batteryNotifications}/bin/battery-notifications";
      Restart = "on-failure";
      RestartSec = 5;
    };
    Install.WantedBy = [ "hyprland-session.target" ];
  };
}
