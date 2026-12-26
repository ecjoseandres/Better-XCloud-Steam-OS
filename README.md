# Xbox Cloud Gaming for SteamOS

An automated Chrome Flatpak installer and fullscreen Xbox web launcher for the
**Lenovo Legion Go S, 1920 × 1200 (16:10)**. It opens Microsoft's current
**https://play.xbox.com/** directly, without Better xCloud or Tampermonkey.

Better xCloud is sidelined while its author works on support for the new Xbox
website. See the [upstream compatibility notice](https://github.com/redphx/better-xcloud).
This repository keeps its existing name and installed runtime paths so upgrades
can reuse existing Steam shortcuts. It is independent of Microsoft, Google,
Lenovo, Valve and Better xCloud.

## Install or update

Switch to **SteamOS Desktop Mode**, open Konsole, and run:

```bash
git clone https://github.com/ecjoseandres/Better-XCloud-Steam-OS.git
cd Better-XCloud-Steam-OS
bash install.sh
```

If you already have the checkout, close all Xbox / Better xCloud windows and
fully exit Steam, then run inside that checkout:

```bash
git pull --ff-only
bash install.sh
```

Run as your normal desktop user, without `sudo`. Bash, Flatpak, Python 3 and
`flock` (util-linux) must be available; SteamOS normally supplies them. The
installer reports missing tools instead of modifying the SteamOS system image.

Chrome Flatpak is reused if installed for your user or system. Otherwise the
installer adds Flathub for your user and installs `com.google.Chrome` there.
The Flathub package is community maintained and downloads Google's Chrome binary.
Normal Chrome data, your default browser and persistent Flatpak permissions are
unchanged. All installed files live in your home directory.

Installation opens **Xbox Cloud Gaming Setup** with normal Chrome controls.
Sign into Microsoft/Xbox, finish any consent prompts, then close every setup
window. No extensions, script installation or preview opt-out are required.
An internet connection, a supported region, an account and any subscription
required by your chosen game are still needed.

For an unattended installation that opens no browser:

```bash
bash install.sh --no-setup
```

This is a headless **installation**, not a headless gaming browser. Sign-in and
gaming need a visible display. Other optional flags:

```bash
bash install.sh --skip-steam             # Do not edit Steam shortcuts
bash install.sh --steam-user 12345678    # Select a Steam userdata directory
```

## PWA installation versus fullscreen launching

**Yes, you can install the Xbox website as a web app in Chrome.** In Desktop
Mode, open the dedicated profile with:

```bash
bash launch.sh --setup
```

On the Xbox tab, use **Chrome menu → Cast, save, and share → Install page as
app…**, or the address-bar install icon if offered, and confirm. Google documents
this in [Use web apps](https://support.google.com/chrome/answer/9658361?hl=en).
The install dialog may be branded with the site's current app name. Installed
apps can be managed or removed through `chrome://apps` in that same profile.

The script does **not** silently register a Chrome PWA. It installs its own
desktop and Steam launchers and opens the official site using `--kiosk`.
This supplies fullscreen with **no address bar, tabs, browser toolbar or title
bar**, while allowing unattended setup without app IDs or machine-wide browser
policies. An installed PWA is optional and is not needed to play. Installing a
PWA does not make cloud streaming work offline.

Keep the project's **Xbox Cloud Gaming** Steam entry as your Gaming Mode launch
target even if you install the PWA: that launcher supplies the controller
permissions and fullscreen flags. A Chrome-generated PWA shortcut may use
different launch options and permissions. A standalone app window may also show
window/app controls; kiosk is the mode used here for the original fullscreen
requirement. This installer does not scrape app IDs or alter Chrome internals to
force a PWA installation.

To launch from the checkout:

```bash
bash launch.sh          # Fullscreen official Xbox website
bash launch.sh --setup  # Normal controls for login, PWA install or troubleshooting
```

Only one dedicated setup/kiosk session may run at a time. Close all of its
windows before switching modes. Background mode is disabled for this launcher
so closing its windows ends the session. Normal Chrome can run independently.

## Steam registration and controller setup

Registration is attempted on each install. **Steam must be fully closed**, and
one Steam account/installation must be identifiable. The installer does not
terminate Steam. If registration is deferred, choose **Steam → Exit** in Desktop
Mode, wait for it to finish, then run:

```bash
bash install.sh --no-setup
```

If several accounts exist, use `--steam-user ID`. ID is the numeric folder under
`~/.local/share/Steam/userdata/`, not your SteamID64. Native Steam and standard
Steam Flatpak userdata locations are searched; duplicate symlinks are
deduplicated. If the same ID occurs in multiple installations, add the entry
manually instead.

Before every shortcut change, the original `shortcuts.vdf` is backed up under
`~/.local/share/better-xcloud-steamos/backups/ACCOUNT-UTC_TIMESTAMP/`, together
with `location.txt`. If no file existed, a marker records that. Existing entries
and their fields are preserved, and writes use atomic replacement. Repeat
installation does not duplicate the managed entry. The old default **Better
xCloud** label is migrated to **Xbox Cloud Gaming**, keeping its existing appid
and all other fields. Custom shortcut names/options are preserved.

Malformed/unsupported files, appid collisions, ambiguous accounts and concurrent
changes are refused. Steam's shortcut format is not a stable public API. Keep
Steam closed until installation finishes: no external writer can coordinate
with a Steam client starting during the final file replacement.

**Manual fallback:** Steam → **Games → Add a Non-Steam Game**, then select **Xbox
Cloud Gaming** (not Setup). If absent, browse to the executable
`~/.local/share/better-xcloud-steamos/launch.sh`, name it **Xbox Cloud Gaming**,
and set Start In to that directory. Leave launch options empty and do not force
Proton compatibility. Do not add a duplicate if automatic registration worked.

In the Steam entry:

1. **Properties → Controller → Enable Steam Input**.
2. Start with **Controller Layout → Templates → Gamepad with Mouse Trackpad**.
   Keep sticks/buttons as gamepad inputs. Map the Legion Go S touchpad, or a
   spare button/stick mode, to pointer movement and left click when necessary.
   A keyboard/mouse-only layout prevents games receiving gamepad input.
3. Set **Game Resolution → 1920 × 1200** if Steam offers it.
4. Return to Gaming Mode, launch **Xbox Cloud Gaming**, focus the page and press
   a gamepad button so Chrome exposes the controller to the website.

Xbox now handles its own catalog and game navigation; no Better xCloud
controller-friendly-UI setting is involved. Touch/mouse and Steam's on-screen
keyboard may still be needed for sign-in, consent or some site dialogs. Steam
Input layouts remain manual rather than rewriting undocumented controller
configuration files. Exit kiosk through the Steam menu → **Exit game**, or
`Alt+F4` on the desktop. Xbox's in-page controls and the Steam overlay are
separate from Chrome's hidden browser controls.

## Upgrade from the Better xCloud installer

The dedicated profile is now:

```text
~/.var/app/com.google.Chrome/config/xbox-cloud-steamos/
```

This is a **fresh profile** so previously installed Tampermonkey / Better xCloud
cannot inject into the new site. Expect to sign in again once. The previous
`~/.var/app/com.google.Chrome/config/better-xcloud-steamos/` profile is left
untouched and unused. Normal Chrome's profile remains separate too. Keep browser
sync off in the new profile if you want to avoid importing extensions/settings.

Runtime files, lock files and desktop IDs retain `better-xcloud-steamos` in
their paths for compatibility. Installed launchers and their visible names are
updated in place. A managed old Steam entry is reused; its label can stay old
until you exit Steam and rerun installation. The updated launcher already opens
the official site regardless of that label. Older installer versions remain
available in Git history; this version has no Better xCloud mode.

## Legion Go S display and performance

- Use **1920 × 1200** for the fullscreen surface. The launcher requests that
  window size with scale factor 1; Gaming Mode also controls the output surface.
- Start with a **1080p** stream if Xbox offers a quality choice for your account;
  reduce quality on an unstable connection. Available stream quality and frame
  rates are controlled by Microsoft's current service and subscription.
- Preserve the stream's aspect ratio. A 1920 × 1080 (16:9) stream on this 16:10
  panel has **60 pixels of letterboxing above and below**. These are image bars,
  not browser controls. There is no promise of a 1920 × 1200 cloud stream.
- Keep Chrome graphics acceleration enabled and use strong 5/6 GHz Wi-Fi or
  Ethernet. Try a stable 60 Hz display mode if you notice uneven 60 fps playback;
  a higher panel refresh rate does not increase the stream's frame rate.
- No Better xCloud bitrate, server-selection, sharpening, stretching or other
  userscript settings are applied. Use settings the official website exposes.

## Files, permissions and updates

| Location | Purpose |
| --- | --- |
| `~/.local/share/better-xcloud-steamos/` | Installed runtime, README, locks and shortcut backups |
| `~/.var/app/com.google.Chrome/config/xbox-cloud-steamos/` | Persistent isolated Xbox Chrome data and login |
| `~/.local/share/applications/better-xcloud-steamos.desktop` | Xbox Cloud Gaming launcher |
| `~/.local/share/applications/better-xcloud-steamos-setup.desktop` | Xbox Cloud Gaming Setup launcher |

Every launch supplies an explicit `--user-data-dir`. Controller access uses
**per-launch** Flatpak options `--device=all` and `--filesystem=/run/udev:ro`.
These expose gamepad devices and read-only controller metadata, including Steam
Input's virtual controller. The Chrome Flatpak currently already grants device
access. No persistent overrides are modified or reset.

Chrome uses X11/XWayland (`--ozone-platform=x11`) for Gaming Mode compatibility;
Desktop Mode also needs an X11/XWayland display. No browser sandbox/security
bypass, certificate bypass, remote debugging, root command or SteamOS read-only
mode change is used. Profiles are isolated data directories, not separate
security boundaries between processes owned by the same Unix user.

Installed runtime files are independent of the checkout and should survive
SteamOS updates that preserve home. Update this project with `git pull --ff-only`
and rerun `bash install.sh --no-setup` with Xbox and Steam closed. Update Chrome
through Discover or `flatpak update com.google.Chrome`. Future SteamOS, Flatpak,
Chrome or Xbox changes may still require adjustments.

## Troubleshooting

- **Browser controls visible:** close all setup windows and launch without
  `--setup`. Ensure Steam targets this project's launcher, not a generic Chrome
  or PWA shortcut, and leave Steam launch options empty.
- **Already open:** close its windows or exit the game. If a leftover process
  persists, reboot. Do not delete Chrome singleton files while Chrome is running.
- **Controller absent/duplicated:** launch through Steam, enable Steam Input,
  select a gamepad template, focus the page and press A. Close other streaming
  apps and check the device is in gamepad mode. The launcher already supplies
  controller permissions; do not reset global Chrome Flatpak permissions.
- **Sign-in fails or a dialog is hidden:** use `bash launch.sh --setup`, complete
  sign-in/consent and close setup before relaunching. Avoid guest/incognito mode
  if you want persistent login.
- **Old Better xCloud still appears:** rerun the updated installer. Check the
  target path and ensure you are not opening a separate manually created legacy
  shortcut. The active profile path printed by this launcher ends in
  `config/xbox-cloud-steamos`.
- **Black window / slow decoding:** try setup from Konsole, update Chrome and
  SteamOS, then reboot. Confirm an XWayland display is available. In setup use
  `chrome://gpu` and `chrome://media-internals` to inspect graphics/decoding.
  Hardware decoding depends on your graphics drivers; no experimental GPU or
  security-disabling flags are added.
- **Steam entry missing:** fully exit Steam and rerun install, or use the manual
  fallback above.
- **Restore shortcuts:** fully exit Steam, read a backup's `location.txt` and copy
  its `shortcuts.vdf` to that location. This restores the entire snapshot, losing
  later shortcut changes. A `NO_PREVIOUS_SHORTCUTS` marker has no file to restore;
  remove the entry through Steam's UI instead.

## Safe removal

Close Xbox and fully exit Steam. If you installed the optional Chrome PWA, remove
it first through `chrome://apps` in setup mode so Chrome can clean its generated
shortcuts. Then run from the checkout:

```bash
bash uninstall.sh
```

This removes only the project's desktop launchers, runtime files and Steam
entries targeting its installed launcher. Chrome, normal Chrome data, the
current dedicated profile, legacy Better xCloud profile, locks and shortcut
backups remain. To also erase the **current Xbox-only profile and its login**:

```bash
bash uninstall.sh --purge-profile
```

The legacy Better xCloud profile is retained even with this flag. Nothing in it
is migrated, loaded or deleted. Chrome-generated PWA shortcuts and manually
created Steam entries targeting other paths are outside this remover's scope.
The Flathub remote is kept because other apps may use it. Removal stops before
deleting launchers if Steam integration is unsafe to modify. Repeating removal
from the checkout is safe. Without the checkout, the installed remover also works:

```bash
bash "$HOME/.local/share/better-xcloud-steamos/uninstall.sh"
```

## Validation and official references

```bash
bash -n install.sh launch.sh uninstall.sh
shellcheck install.sh launch.sh uninstall.sh
python3 -m unittest discover -s tests -v
```

Tests use temporary home directories, fixture shortcuts and a mock Flatpak. They
cover profile separation, extension-free setup URLs, kiosk arguments, repeat
installation, locks, backups, legacy shortcut migration, safe removal and
concurrent/malformed shortcut refusal. CI runs them on Linux. Actual Flatpak
downloads, Chrome/PWA UI installation, Xbox sign-in, controller navigation,
streaming, graphics and the Legion Go S display still need on-device testing.

- [Official Xbox web app](https://play.xbox.com/)
- [Google Chrome web-app installation and removal](https://support.google.com/chrome/answer/9658361?hl=en)
- [Microsoft's Steam Deck cloud-gaming guide: kiosk, udev, Steam Input](https://support.microsoft.com/en-gb/edge/xbox-cloud-gaming-in-microsoft-edge-with-steam-deck)
- [Chrome Flatpak manifest](https://github.com/flathub/com.google.Chrome)
- [Better xCloud compatibility notice](https://github.com/redphx/better-xcloud)
