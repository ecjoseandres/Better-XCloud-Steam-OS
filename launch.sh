#!/usr/bin/env bash
# Run from either the checkout or the installed copy. Never use normal Chrome data.
set -euo pipefail
umask 077

mode=${1:-}
case "$mode" in
    ''|--setup) ;;
    -h|--help)
        echo 'Usage: bash launch.sh [--setup]'
        echo 'Default: fullscreen kiosk. --setup: normal browser controls in the same dedicated profile.'
        exit 0 ;;
    *) echo "Unknown option: $mode" >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo 'Too many arguments.' >&2; exit 2; }
[[ $EUID -ne 0 ]] || { echo 'Run as your desktop user, without sudo.' >&2; exit 1; }
for tool in flatpak flock; do
    command -v "$tool" >/dev/null || { echo "Missing dependency: $tool" >&2; exit 1; }
done
flatpak info com.google.Chrome >/dev/null 2>&1 || {
    echo 'Chrome Flatpak is missing. Run bash install.sh first.' >&2; exit 1;
}
data="$HOME/.local/share/better-xcloud-steamos"
profile="$HOME/.var/app/com.google.Chrome/config/better-xcloud-steamos"
mkdir -p "$data" "$profile"
chmod 700 "$profile"
exec 8>"$data/operation.lock"
flock -n 8 || { echo 'Installation or removal is in progress.' >&2; exit 1; }
exec 9>"$data/session.lock"
flock -n 9 || {
    echo 'Better xCloud is already open. Close its windows before switching modes.' >&2; exit 1;
}
# Keep the session lock, but let install/uninstall acquire the operation lock.
flock -u 8
exec 8>&-

args=(--user-data-dir="$profile" --no-first-run --no-default-browser-check
      --disable-background-mode --ozone-platform=x11 '--window-size=1920,1200')
if [[ $mode == --setup ]]; then
    args+=(--new-window 'https://better-xcloud.github.io/chromium/'
           'https://chromewebstore.google.com/detail/tampermonkey/dhdgffkkebhmkfjojejmpbldmpobfkfo'
           'chrome://extensions/' 'https://www.xbox.com/play/')
else
    args+=(--force-device-scale-factor=1 --kiosk 'https://www.xbox.com/play/')
fi

echo "Opening Better xCloud${mode:+ setup} (dedicated profile: $profile)."
# Permissions last only for this run. No global overrides or sandbox bypasses.
# Chrome Flatpak uses XWayland in Gaming Mode and X11/XWayland on the desktop.
flatpak run --device=all --filesystem=/run/udev:ro com.google.Chrome "${args[@]}" 9>&- &
browser_pid=$!
trap 'kill -TERM "$browser_pid" 2>/dev/null || true; wait "$browser_pid" 2>/dev/null || true' TERM INT HUP
status=0
wait "$browser_pid" || status=$?
exit "$status"
