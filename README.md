# Better xCloud for SteamOS

A user-space installer for the **Lenovo Legion Go S, 1920 × 1200 (16:10)**.
It installs Chrome Flatpak if needed, creates an isolated persistent browser
profile, and launches Xbox Cloud Gaming in Chrome's **fullscreen kiosk mode**:
no address bar, tabs, title bar, or browser toolbar. Setup mode has normal browser
controls and uses the same dedicated profile.

This project is an independent installer, not affiliated with Better xCloud,
Microsoft, Google, Lenovo, or Valve. An internet connection, Microsoft account,
supported region and any subscription required by your chosen games are needed.

## Install

Switch to **SteamOS Desktop Mode**, open Konsole, and run:

```bash
git clone https://github.com/ecjoseandres/Better-XCloud-Steam-OS.git
cd Better-XCloud-Steam-OS
bash install.sh
```

Run as your normal desktop user, without `sudo`. SteamOS supplies the expected
tools: Bash, Flatpak, Python 3 and `flock` (util-linux). The installer reports a
missing dependency rather than modifying the SteamOS system image.

If Chrome Flatpak is installed (user or system), it is reused. Otherwise Chrome
is installed from Flathub **for your user only**. The Flathub Chrome package is
community maintained and downloads Google's Chrome binary. The installer does
not change your default browser, normal Chrome profile, extensions or preferences.

The installer opens setup mode and stays attached until its browser closes.
No display available? Run setup later in Desktop Mode. Optional flags:

```bash
bash install.sh --no-setup                # Install/register without opening Chrome
bash install.sh --skip-steam              # Install without editing Steam shortcuts
bash install.sh --steam-user 12345678     # Select a specific Steam userdata folder
```

## First launch: a few required clicks

Setup opens the official guide, official Tampermonkey store listing, extensions
page and Xbox website in the **dedicated profile**. Use touch, a mouse or keyboard.

1. On the Tampermonkey store tab, choose **Add to Chrome → Add extension**.
2. Open `chrome://extensions`, select Tampermonkey **Details** and enable
   **Allow User Scripts** where available. On older Chrome versions, enable
   **Developer mode** on the extensions page, following Tampermonkey's instructions.
3. Return to the [official Better xCloud installation guide](https://better-xcloud.github.io/chromium/)
   and click **Install Better xCloud**. This links to the script in the author's
   [GitHub releases](https://github.com/redphx/better-xcloud/releases/latest/download/better-xcloud.user.js).
   Confirm **Install** in Tampermonkey. If script text appears, check Tampermonkey's
   permissions, then click the installation link again.
4. Sign in at `https://www.xbox.com/play/`, reload it, and confirm the Better xCloud
   server/settings button appears beside your account picture. Enable
   **Controller-friendly UI** in Better xCloud settings. Reload for global settings
   to take effect. Keep Chrome browser sync off if you want this profile fully isolated.
5. Close **all** Better xCloud setup windows before launching kiosk mode.

These clicks are intentional. Chrome's documented Linux external-extension
installation directories are system/app-wide locations; this project has no
supported, profile-only unattended installation route for the Flatpak package
under the no-sudo and profile-isolation requirements. It therefore uses the
guided setup rather than writing Chrome policy, modifying protected preferences,
sideloading extensions or disabling security. Tampermonkey and Chrome handle
their own extension updates; the script retains the author's update metadata.

To reopen setup/troubleshooting at any time:

```bash
bash launch.sh --setup
# Also available in the Desktop application menu as "Better xCloud Setup".
```

To launch kiosk mode from the checkout:

```bash
bash launch.sh
```

Only one setup/kiosk session may run at a time. A second launch reports that the
profile is in use rather than forwarding a kiosk request into a windowed session.
Background mode is disabled for this launcher so closing its windows ends the
session. Normal Chrome can continue running independently.

## Steam registration and Gaming Mode

Automatic registration is attempted on each install. It is deliberately
conservative: **Steam must be fully closed**, and one Steam account/installation
must be identifiable. It never terminates Steam for you. If registration was
deferred, choose **Steam → Exit** in Desktop Mode, wait for Steam to finish
exiting, then run:

```bash
bash install.sh --no-setup
```

If several accounts exist, use `--steam-user ID`, where ID is the numeric folder
under `~/.local/share/Steam/userdata/` (not your SteamID64). Native Steam and the
standard Steam Flatpak userdata locations are searched; duplicate symlink paths
are deduplicated. Ambiguous installations, malformed/unsupported shortcut files
and concurrent changes are refused. With multiple installations sharing an ID,
use the manual method below.

Before **every change** the original `shortcuts.vdf` is backed up under
`~/.local/share/better-xcloud-steamos/backups/ACCOUNT-UTC_TIMESTAMP/`.
The backup includes `location.txt`; if no shortcut file existed, it records that
instead. Writes use an atomic replacement. Existing shortcuts and their fields
are retained, and repeating installation does not duplicate the managed entry.
User edits to an existing managed shortcut, including its name, are preserved.
Steam's shortcuts format is not a stable public API; new unrecognized formats
fall back to manual registration. No Steam configuration writer can coordinate
with a Steam client started during the final write, so keep Steam closed until
installation finishes.

**Manual fallback:** open Steam in Desktop Mode → **Games → Add a Non-Steam Game**.
Choose **Better xCloud** from the application list (not Better xCloud Setup).
If absent, Browse to the installed `~/.local/share/better-xcloud-steamos/launch.sh`
and select it; set the name to **Better xCloud** and Start In to that directory.
The installer makes it executable. Do not add both an automatic and a manual
entry. Leave launch options empty and do not force Proton compatibility.

Then configure the **Better xCloud** Steam entry:

1. **Properties → Controller → Enable Steam Input**.
2. **Controller Layout → Templates → Gamepad with Mouse Trackpad** as a starting
   point. Keep the sticks/buttons as gamepad inputs. On the Legion Go S, map its
   touchpad (or a spare button/stick mode) to mouse movement and left click if the
   template does not expose a usable pointer. A keyboard/mouse-only layout will
   prevent games from receiving gamepad input.
3. Set **Game Resolution → 1920 × 1200** in Properties if Steam offers the option.
   Gaming Mode supplies the fullscreen surface; the launcher also requests a
   1920 × 1200 Chrome window with scale factor 1.
4. Return to Gaming Mode and launch **Better xCloud**. Press a gamepad button after
   the page loads so Chrome exposes the gamepad to the page. The Better xCloud
   controller-friendly UI helps navigate the catalog and settings.

Steam Input layout/override selection remains manual: this installer does not
rewrite undocumented controller configurations. Touch or a mouse may still be
needed for Microsoft sign-in, consent prompts, extension setup and web dialogs.
The Steam overlay/menu and Xbox/Better xCloud in-page controls are independent
of Chrome's hidden browser controls. Use the Steam menu → **Exit game** to leave
kiosk mode; on the desktop, `Alt+F4` closes it. Use Steam's on-screen keyboard
shortcut when text entry is necessary.

## Recommended Legion Go S settings

Start with these settings, then adjust using stream statistics. They are
recommendations, not silently injected into the userscript's private storage.
Available choices depend on Better xCloud, your subscription, region and server.

| Setting | Starting point |
| --- | --- |
| Display / Steam game resolution | **1920 × 1200**, native panel resolution |
| Better xCloud target stream resolution | **1080p**, if available; try 720p on a poor connection |
| Stream aspect ratio | **16:9 / original / contain** to preserve geometry |
| Controller-friendly UI | **On**, then reload the page |
| Region | Default/automatic first; compare latency before forcing another region |
| Visual quality | Default first; raise only if stats stay stable |
| Maximum video bitrate | Leave at default/unlimited; limit only to address network contention |
| Renderer / clarity boost | Default renderer, clarity boost off initially; try mild sharpening later |
| Frame rate / refresh | Prefer a stable 60 fps stream; a 120 Hz panel does not make a 60 fps stream 120 fps |
| Touch overlay | Off/automatic when using the physical controller |
| Vibration | Enable if desired; support depends on the browser/controller path |

A 1920 × 1080 (16:9) stream inside a 1920 × 1200 fullscreen window has **60 pixels
of letterboxing at the top and bottom**. Those bars preserve the game's shape;
they are not browser chrome. Better xCloud can stretch to 16:10 if you prefer
filling the panel, but it distorts the image. There is no promise of a native
1920 × 1200 cloud stream. Higher offered stream resolutions may improve detail
but cost bandwidth and decoding work; 1080p is the baseline for this display.

Keep Chrome graphics acceleration enabled. Check `chrome://gpu` and
`chrome://media-internals` in setup mode if decoding seems slow; actual hardware
decoding depends on your SteamOS/Flatpak graphics drivers. Use strong 5/6 GHz Wi-Fi
or Ethernet and watch stream packet loss, jitter and decode latency. Lower
resolution before adding experimental GPU flags. This installer uses none.

## What is installed and why normal Chrome stays separate

| Location | Purpose |
| --- | --- |
| `~/.local/share/better-xcloud-steamos/` | Installed launcher, removal/helper scripts, README, locks and backups |
| `~/.var/app/com.google.Chrome/config/better-xcloud-steamos/` | Dedicated persistent Chrome user-data directory, including Xbox login and Tampermonkey |
| `~/.local/share/applications/better-xcloud-steamos.desktop` | Gaming launcher |
| `~/.local/share/applications/better-xcloud-steamos-setup.desktop` | Windowed setup launcher |

Every launch supplies an explicit `--user-data-dir` under Chrome Flatpak's private
app directory. It never copies, edits or deletes normal Chrome data. Controller
access uses **per-launch** Flatpak options `--device=all` and
`--filesystem=/run/udev:ro`. The current Chrome Flatpak already grants device
access; explicitly supplying it supports local device restrictions. Read-only
udev access supplies controller metadata, including Steam Input's virtual
controller. No persistent Flatpak override is changed, so uninstall has no global
permissions to reset. Existing Chrome permissions and profiles remain intact.

The launcher selects X11/XWayland (`--ozone-platform=x11`) for SteamOS Gaming
Mode compatibility. It needs an X11/XWayland display in Desktop Mode too. No
`--no-sandbox`, `--disable-web-security`, certificate bypass, remote debugging
port, root command or OS read-only-mode change is used. Chrome's Flatpak sandbox
remains active. The profile is private to your Unix account, not a separate
security boundary from normal Chrome processes running as that same account.

Installed runtime files are independent of the Git checkout. They live in your
home directory and should survive SteamOS updates that preserve home. Reinstall
if Flatpak or Steam's interfaces change; no compatibility guarantee is possible
for future versions. Repeat installation preserves the dedicated profile and
reuses the shortcut. To update:

```bash
git pull --ff-only
bash install.sh --no-setup
```

Close Better xCloud before updating. Flatpak Chrome itself can be updated through
Discover or `flatpak update com.google.Chrome`.

## Troubleshooting

- **Browser controls are visible:** close every dedicated-profile window and run
  `bash launch.sh` without `--setup`. Check that Steam points to the installed
  launcher, not a generic Chrome shortcut. Do not add a second Chrome URL command
  to Steam launch options. The launcher uses `--kiosk`, rather than app-window mode.
- **Profile already in use:** close its setup/kiosk windows or exit the game from
  Steam. The launcher holds a session lock for the Flatpak process lifetime. If
  Chrome left background processes behind, reboot, then try again. Do not delete
  Chrome's singleton files while it is running.
- **No gamepad / duplicate controls:** launch from Steam in Gaming Mode, enable
  Steam Input, and use a gamepad template. Press A once after the page loads.
  Close any second streaming app. Verify the page has focus and that the controller
  is in gamepad mode. The launcher supplies udev/device permissions automatically;
  no global `flatpak override --reset` is needed.
- **Better xCloud button missing:** open setup, confirm Tampermonkey is enabled,
  has Xbox site access and user-script permission, and the official script is
  enabled in its dashboard. Reload Xbox. Follow the
  [official troubleshooting guide](https://better-xcloud.github.io/troubleshooting/)
  if injection still fails.
- **Login fails / consent screen obscured:** use setup mode, finish sign-in with
  normal browser controls, then close setup and relaunch from Steam. Avoid Chrome
  guest/incognito mode, which would lose persistent setup.
- **Black window / failure to launch:** run `bash launch.sh --setup` from Konsole
  and read the error. Confirm Chrome starts from Discover and that an XWayland
  display exists. Update Chrome/SteamOS, reboot, then retest. Keep sandbox/security
  features enabled. This cloud development environment cannot validate your GPU.
- **Steam entry missing:** see Steam registration above. The installer reports a
  deferral when Steam is running or account detection is ambiguous.
- **Restore Steam shortcuts:** fully exit Steam. Read a backup's `location.txt`,
  copy that backup's `shortcuts.vdf` to the recorded location, then restart Steam.
  Restoration replaces the whole shortcuts list with that snapshot, so later
  additions would be lost. A `NO_PREVIOUS_SHORTCUTS` marker means no file existed
  at that time; use Steam's UI to remove the entry rather than restoring a file.

## Remove safely

Close Better xCloud and **fully exit Steam**, then run from the checkout:

```bash
bash uninstall.sh
```

This removes the two desktop launchers, installed runtime files and only Steam
entries targeting this project's installed launcher. It keeps Chrome, normal
Chrome data, the dedicated profile (including login), locks and shortcut backups.
For a manual Steam shortcut targeting a different path, remove it through Steam.
Without a checkout, the installed removal script also works:

```bash
bash "$HOME/.local/share/better-xcloud-steamos/uninstall.sh"
```

To also erase **only the dedicated Better xCloud profile**, including its Xbox
login and extensions, use:

```bash
bash uninstall.sh --purge-profile
```

If Steam is open or its shortcut file is unsafe to modify, removal stops before
deleting launchers; close Steam or resolve the reported issue and retry. Repeated
removal from the checkout is safe. The Flathub remote is retained because other
applications may use it. No Flatpak permission reset or Chrome uninstall occurs.
Once satisfied, you may delete the Git checkout and the retained backup directory.

## Validation and limits

```bash
bash -n install.sh launch.sh uninstall.sh
shellcheck install.sh launch.sh uninstall.sh
python3 -m unittest discover -s tests -v
```

Tests use temporary home directories, fixture shortcut files and a mock Flatpak.
They check profile isolation, kiosk/setup arguments, idempotency, lock contention,
safe removal, backup creation, unrelated shortcut preservation, malformed file
refusal and Steam-running deferral. CI runs these checks on Linux. They do not
exercise real Steam, Flatpak downloads, Microsoft sign-in, extension installation,
controller input, the Legion Go S display/GPU or live cloud streaming. Those need
verification on your handheld after the guided setup.

## Official references

- [Better xCloud browser installation](https://better-xcloud.github.io/chromium/)
- [Better xCloud global settings](https://better-xcloud.github.io/features/)
- [Better xCloud stream settings](https://better-xcloud.github.io/ingame-features/)
- [Tampermonkey user-script permission FAQ](https://www.tampermonkey.net/faq.php?locale=en&q=Q209)
- [Chrome supported external extension installation](https://developer.chrome.com/docs/extensions/how-to/distribute/install-extensions)
- [Microsoft's Steam Deck cloud-gaming guide (udev and Steam Input)](https://support.microsoft.com/en-gb/edge/xbox-cloud-gaming-in-microsoft-edge-with-steam-deck)
- [Chrome Flatpak manifest and permissions](https://github.com/flathub/com.google.Chrome)
