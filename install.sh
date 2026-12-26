#!/usr/bin/env bash
set -euo pipefail
umask 077

setup=1
skip_steam=0
steam_user=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --no-setup) setup=0; shift ;;
        --skip-steam) skip_steam=1; shift ;;
        --steam-user)
            [[ ${2:-} =~ ^[0-9]+$ ]] || { echo '--steam-user requires a userdata account ID.' >&2; exit 2; }
            steam_user=(--steam-user "$2"); shift 2 ;;
        -h|--help)
            echo 'Usage: bash install.sh [--no-setup] [--skip-steam] [--steam-user NUMERIC_ID]'
            exit 0 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done
[[ $EUID -ne 0 ]] || { echo 'Run as your desktop user, without sudo.' >&2; exit 1; }
for tool in flatpak python3 flock install; do
    command -v "$tool" >/dev/null || { echo "Missing dependency: $tool. Use SteamOS Desktop Mode." >&2; exit 1; }
done
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
data="$HOME/.local/share/better-xcloud-steamos"
mkdir -p "$data"
exec 8>"$data/operation.lock"
flock -n 8 || { echo 'Another install or uninstall is running.' >&2; exit 1; }
exec 9>"$data/session.lock"
flock -n 9 || { echo 'Close Xbox Cloud Gaming / Better xCloud (including setup windows) and try again.' >&2; exit 1; }

if ! flatpak info com.google.Chrome >/dev/null 2>&1; then
    echo 'Installing Chrome from Flathub in your user account...'
    flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
    flatpak install --user --noninteractive -y flathub com.google.Chrome
fi

# Copy runtime files so moving/deleting the checkout does not break Steam.
for file in launch.sh uninstall.sh steam_shortcuts.py README.md; do
    if [[ "$source_dir/$file" != "$data/$file" ]]; then
        install -m 700 "$source_dir/$file" "$data/.$file.new"
        mv -f -- "$data/.$file.new" "$data/$file"
    fi
done
profile="$HOME/.var/app/com.google.Chrome/config/xbox-cloud-steamos"
mkdir -p "$profile"
chmod 700 "$profile"
python3 "$data/steam_shortcuts.py" desktop
if [[ $skip_steam == 0 ]]; then
    # Optional integration must never make browser installation unusable.
    if ! python3 "$data/steam_shortcuts.py" add "${steam_user[@]}"; then
        echo 'Steam registration deferred. See README: Steam registration.' >&2
    fi
fi
echo "Installed. Gaming launcher: $data/launch.sh"
echo 'Steam: select Gamepad with Mouse Trackpad and enable Steam Input for Xbox Cloud Gaming.'
echo 'First setup: sign in to Xbox. No extensions or userscripts are required.'
echo 'Optional PWA: in setup mode use Chrome menu > Cast, save, and share > Install page as app.'
flock -u 9
exec 9>&-
flock -u 8
exec 8>&-
if [[ $setup == 1 ]]; then
    if [[ -n ${DISPLAY:-} ]]; then
        bash "$data/launch.sh" --setup
    else
        echo "No X11/XWayland display found. In Desktop Mode run: bash \"$data/launch.sh\" --setup"
    fi
fi
