#!/usr/bin/env bash
set -euo pipefail
umask 077
purge=0
steam_user=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --purge-profile) purge=1; shift ;;
        --steam-user)
            [[ ${2:-} =~ ^[0-9]+$ ]] || { echo '--steam-user requires a userdata account ID.' >&2; exit 2; }
            steam_user=(--steam-user "$2"); shift 2 ;;
        -h|--help)
            echo 'Usage: bash uninstall.sh [--purge-profile] [--steam-user NUMERIC_ID]'
            echo 'Keeps Chrome, normal Chrome data, dedicated login data (unless purged), and shortcut backups.'
            exit 0 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
done
[[ $EUID -ne 0 ]] || { echo 'Run as your desktop user, without sudo.' >&2; exit 1; }
for tool in python3 flock; do
    command -v "$tool" >/dev/null || { echo "Missing dependency: $tool" >&2; exit 1; }
done
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
data="$HOME/.local/share/better-xcloud-steamos"
mkdir -p "$data"
exec 8>"$data/operation.lock"
flock -n 8 || { echo 'Another install or uninstall is running.' >&2; exit 1; }
exec 9>"$data/session.lock"
flock -n 9 || { echo 'Close Xbox Cloud Gaming / Better xCloud (including setup windows) and try again.' >&2; exit 1; }
# Stop on unsafe/ambiguous Steam state; leave a functioning launcher for retry.
python3 "$source_dir/steam_shortcuts.py" remove "${steam_user[@]}"
rm -f -- "$HOME/.local/share/applications/better-xcloud-steamos.desktop" \
          "$HOME/.local/share/applications/better-xcloud-steamos-setup.desktop"
if [[ $purge == 1 ]]; then
    rm -rf -- "$HOME/.var/app/com.google.Chrome/config/xbox-cloud-steamos"
fi
for file in launch.sh uninstall.sh steam_shortcuts.py README.md; do
    rm -f -- "$data/$file"
done
echo 'Removed Xbox Cloud Gaming launchers and managed Steam shortcuts. Chrome and normal Chrome data are untouched.'
echo "Shortcut backups, if any, remain in $data/backups. Dedicated profile kept unless --purge-profile was used."
echo 'Any legacy Better xCloud profile is retained separately and was not modified.'
