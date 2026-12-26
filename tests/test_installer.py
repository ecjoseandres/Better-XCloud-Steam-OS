"""No network, Steam, real browser data or controller is needed for these tests."""
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("steam_shortcuts", ROOT / "steam_shortcuts.py")
steam = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = steam
spec.loader.exec_module(steam)


class ShortcutsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.launcher = self.home / ".local/share/better-xcloud-steamos/launch.sh"
        self.path = self.home / ".local/share/Steam/userdata/123/config/shortcuts.vdf"
        self.backups = self.home / "backups"
        self.other = steam.Node(0, "0", [
            steam.Node(1, "AppName", "Other game 🎮"),
            steam.Node(1, "Exe", '"/games/Other game"'),
            steam.Node(3, "FloatField", struct.pack("<f", 1.25)),
            steam.Node(7, "UnknownUint64", struct.pack("<Q", 2**63 + 12)),
            steam.Node(0, "tags", [steam.Node(1, "0", "Favorite")]),
        ])
        self.original = steam.encode([steam.Node(0, "shortcuts", [self.other])])
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(self.original)

    def test_roundtrip_preserves_unknown_fields(self):
        self.assertEqual(steam.encode(steam.decode(self.original)), self.original)

    @patch.object(steam, "steam_running", return_value=False)
    def test_add_idempotent_remove_backups_preserve_other_entry(self, _):
        steam.edit_file(self.path, self.launcher, "add", self.backups)
        first = self.path.read_bytes()
        entries = steam.decode(first)[0].value
        self.assertEqual(len(entries), 2)
        self.assertEqual(steam.encode(entries[:1]), steam.encode([self.other]))
        self.assertEqual(len(list(self.backups.glob("*/shortcuts.vdf"))), 1)
        self.assertEqual(next(self.backups.glob("*/shortcuts.vdf")).read_bytes(), self.original)
        steam.edit_file(self.path, self.launcher, "add", self.backups)
        self.assertEqual(self.path.read_bytes(), first)
        self.assertEqual(len(list(self.backups.iterdir())), 1)
        steam.edit_file(self.path, self.launcher, "remove", self.backups)
        self.assertEqual(self.path.read_bytes(), self.original)
        self.assertEqual(len(list(self.backups.iterdir())), 2)
        steam.edit_file(self.path, self.launcher, "remove", self.backups)
        self.assertEqual(len(list(self.backups.iterdir())), 2)

    @patch.object(steam, "steam_running", return_value=False)
    def test_no_previous_shortcuts_marker(self, _):
        self.path.unlink()
        steam.edit_file(self.path, self.launcher, "add", self.backups)
        self.assertTrue(list(self.backups.glob("*/NO_PREVIOUS_SHORTCUTS")))
        self.assertEqual(len(steam.decode(self.path.read_bytes())[0].value), 1)

    def test_running_steam_does_not_modify(self):
        with patch.object(steam, "steam_running", return_value=True):
            with self.assertRaisesRegex(ValueError, "Fully exit Steam"):
                steam.edit_file(self.path, self.launcher, "add", self.backups)
        self.assertEqual(self.path.read_bytes(), self.original)
        self.assertFalse(self.backups.exists())

    def test_race_does_not_modify(self):
        with patch.object(steam, "steam_running", side_effect=[False, True]):
            with self.assertRaisesRegex(ValueError, "Steam started"):
                steam.edit_file(self.path, self.launcher, "add", self.backups)
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_malformed_or_unsupported_file_untouched(self):
        for raw in [b"", self.original[:-1], self.original + b"extra",
                    b"\x05bad\x00\x08", b"\x00other\x00\x08\x08"]:
            with self.subTest(raw=raw):
                self.path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    steam.edit_file(self.path, self.launcher, "add", self.backups)
                self.assertEqual(self.path.read_bytes(), raw)

    def test_symlink_refused(self):
        target = self.home / "target"
        self.path.rename(target)
        self.path.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "symlink"):
            steam.edit_file(self.path, self.launcher, "add", self.backups)
        self.assertEqual(target.read_bytes(), self.original)

    def test_user_rename_and_options_preserved(self):
        raw = steam.updated(self.original, self.launcher, "add")
        nodes = steam.decode(raw)
        managed = nodes[0].value[1]
        for item in managed.value:
            if item.key == "AppName":
                item.value = "My cloud games"
            if item.key == "LaunchOptions":
                item.value = "--setup"
        custom = steam.encode(nodes)
        self.assertEqual(steam.updated(custom, self.launcher, "add"), custom)
        self.assertEqual(steam.updated(custom, self.launcher, "remove"), self.original)

    @patch.object(steam, "steam_running", return_value=False)
    def test_legacy_shortcut_migration_backs_up_and_preserves_identity(self, _):
        nodes = steam.decode(steam.updated(self.original, self.launcher, "add"))
        legacy = nodes[0].value[1]
        for item in legacy.value:
            if item.key == "AppName":
                item.value = "Better xCloud"
            elif item.key == "appid":
                item.value = struct.pack("<I", 0x8F123456)
            elif item.key == "LaunchOptions":
                item.value = "--setup"
        before = steam.encode(nodes)
        self.path.write_bytes(before)
        steam.edit_file(self.path, self.launcher, "add", self.backups)
        after = self.path.read_bytes()
        entries = steam.decode(after)[0].value
        self.assertEqual(len(entries), 2)
        self.assertEqual(steam.field(entries[1].value, "AppName"), "Xbox Cloud Gaming")
        self.assertEqual(steam.field(entries[1].value, "appid"), struct.pack("<I", 0x8F123456))
        self.assertEqual(steam.field(entries[1].value, "LaunchOptions"), "--setup")
        self.assertEqual(steam.encode(entries[:1]), steam.encode([self.other]))
        self.assertEqual(next(self.backups.glob("*/shortcuts.vdf")).read_bytes(), before)
        steam.edit_file(self.path, self.launcher, "add", self.backups)
        self.assertEqual(self.path.read_bytes(), after)
        self.assertEqual(len(list(self.backups.iterdir())), 1)

    def test_legacy_rename_deferred_with_steam_open(self):
        nodes = steam.decode(steam.updated(self.original, self.launcher, "add"))
        for item in nodes[0].value[1].value:
            if item.key == "AppName":
                item.value = "Better xCloud"
        before = steam.encode(nodes)
        self.path.write_bytes(before)
        with patch.object(steam, "steam_running", return_value=True):
            with self.assertRaisesRegex(ValueError, "Fully exit Steam"):
                steam.edit_file(self.path, self.launcher, "add", self.backups)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.backups.exists())

    def test_appid_collision_refused(self):
        generated = steam.shortcut(self.launcher)
        self.other.value.append(steam.Node(2, "appid", steam.field(generated.value, "appid")))
        raw = steam.encode([steam.Node(0, "shortcuts", [self.other])])
        with self.assertRaisesRegex(ValueError, "appid collision"):
            steam.updated(raw, self.launcher, "add")

    def test_duplicate_entry_keys_refused(self):
        raw = steam.encode([steam.Node(0, "shortcuts", [self.other, self.other])])
        with self.assertRaisesRegex(ValueError, "Duplicate shortcut"):
            steam.updated(raw, self.launcher, "add")

    def test_external_change_during_backup_is_preserved(self):
        write = steam.atomic_write

        def concurrent_write(path, content):
            write(path, content)
            if path.name == "location.txt":
                self.path.write_bytes(b"external change")

        with patch.object(steam, "steam_running", return_value=False), \
                patch.object(steam, "atomic_write", side_effect=concurrent_write):
            with self.assertRaisesRegex(ValueError, "shortcuts changed"):
                steam.edit_file(self.path, self.launcher, "add", self.backups)
        self.assertEqual(self.path.read_bytes(), b"external change")

    def test_account_detection_deduplicates_symlinks(self):
        (self.home / ".steam").mkdir()
        (self.home / ".steam/steam").symlink_to(self.home / ".local/share/Steam")
        self.assertEqual(steam.steam_accounts(self.home), [self.path.parent.parent])

    def test_multiple_accounts_defers(self):
        (self.home / ".local/share/Steam/userdata/456").mkdir()
        result = subprocess.run([sys.executable, str(ROOT / "steam_shortcuts.py"), "add"],
                                env={**os.environ, "HOME": str(self.home)}, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Multiple Steam accounts", result.stderr)
        self.assertEqual(self.path.read_bytes(), self.original)


@unittest.skipIf(os.geteuid() == 0, "Shell scripts intentionally reject root")
class ShellIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="better xcloud ")
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.data = self.home / ".local/share/better-xcloud-steamos"
        self.profile = self.home / ".var/app/com.google.Chrome/config/xbox-cloud-steamos"
        self.legacy_profile = self.home / ".var/app/com.google.Chrome/config/better-xcloud-steamos"
        self.legacy_profile.mkdir(parents=True)
        self.legacy_profile.joinpath("sentinel").write_text("legacy extensions and login")
        self.normal = self.home / ".var/app/com.google.Chrome/config/google-chrome/Default/Preferences"
        self.normal.parent.mkdir(parents=True)
        self.normal.write_text('{"normal_profile": "keep me"}')
        self.marker = self.home / "chrome-installed"
        self.log = self.home / "flatpak.jsonl"
        self.env = {**os.environ, "HOME": str(self.home), "DISPLAY": "",
                    "PATH": str(self.bin) + os.pathsep + os.environ["PATH"]}
        mock = self.bin / "flatpak"
        mock.write_text(f'''#!{sys.executable}
import json, os, pathlib, sys, time
home = pathlib.Path(os.environ["HOME"])
args = sys.argv[1:]
with (home / "flatpak.jsonl").open("a") as stream:
    stream.write(json.dumps(args) + "\\n")
if args[0] == "info":
    sys.exit(0 if (home / "chrome-installed").exists() else 1)
if args[0] == "install":
    (home / "chrome-installed").touch()
if args[0] == "run":
    time.sleep(float(os.environ.get("MOCK_BROWSER_SECONDS", "0")))
''')
        mock.chmod(0o700)

    def run_script(self, name, *args, success=True, env=None):
        result = subprocess.run(["bash", str(ROOT / name), *args], env=env or self.env,
                                text=True, capture_output=True, timeout=15)
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_install_twice_isolated_reuses_chrome_and_installed_launcher(self):
        self.run_script("install.sh", "--no-setup")
        self.profile.joinpath("sentinel").write_text("keep login")
        self.run_script("install.sh", "--no-setup")
        calls = self.calls()
        self.assertEqual(sum(c[0] == "install" for c in calls), 1)
        self.assertEqual(sum(c[0] == "remote-add" for c in calls), 1)
        self.assertEqual(self.normal.read_text(), '{"normal_profile": "keep me"}')
        self.assertEqual(self.profile.joinpath("sentinel").read_text(), "keep login")
        self.assertEqual(self.profile.stat().st_mode & 0o777, 0o700)
        self.assertTrue(os.access(self.data / "launch.sh", os.X_OK))
        result = subprocess.run([str(self.data / "launch.sh")], env=self.env, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        desktop = self.home / ".local/share/applications/better-xcloud-steamos.desktop"
        self.assertIn(f'Exec="{self.data}/launch.sh"', desktop.read_text())
        self.assertIn("Name=Xbox Cloud Gaming\n", desktop.read_text())
        self.assertEqual(self.legacy_profile.joinpath("sentinel").read_text(), "legacy extensions and login")

    def test_launch_kiosk_and_setup_profile_and_permissions(self):
        self.marker.touch()
        self.run_script("launch.sh")
        self.run_script("launch.sh", "--setup")
        kiosk, setup = [c for c in self.calls() if c[0] == "run"]
        for args in (kiosk, setup):
            self.assertIn(f"--user-data-dir={self.profile}", args)
            self.assertIn("--device=all", args)
            self.assertIn("--filesystem=/run/udev:ro", args)
            self.assertIn("--window-size=1920,1200", args)
            self.assertNotIn("--no-sandbox", args)
            self.assertNotIn("--disable-web-security", args)
        self.assertIn("--kiosk", kiosk)
        self.assertNotIn("--kiosk", setup)
        for args in (kiosk, setup):
            self.assertEqual([arg for arg in args if arg.startswith("https://")],
                             ["https://play.xbox.com/"])
            self.assertNotIn(f"--user-data-dir={self.legacy_profile}", args)
        self.assertNotIn("chrome://extensions/", setup)

    def test_default_install_opens_only_official_login_and_headless_install_opens_nothing(self):
        self.run_script("install.sh", "--skip-steam", env={**self.env, "DISPLAY": ":1"})
        runs = [args for args in self.calls() if args[0] == "run"]
        self.assertEqual(len(runs), 1)
        self.assertNotIn("--kiosk", runs[0])
        self.assertEqual([arg for arg in runs[0] if arg.startswith("https://")],
                         ["https://play.xbox.com/"])
        self.run_script("install.sh", "--no-setup", "--skip-steam",
                        env={**self.env, "DISPLAY": ":1"})
        self.assertEqual(len([args for args in self.calls() if args[0] == "run"]), 1)

    def test_missing_chrome_is_actionable(self):
        result = self.run_script("launch.sh", success=False)
        self.assertIn("Run bash install.sh", result.stderr)

    def test_session_lock_blocks_launch_update_and_removal(self):
        import fcntl
        self.marker.touch()
        self.data.mkdir(parents=True)
        with (self.data / "session.lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIn("already open", self.run_script("launch.sh", success=False).stderr)
            self.run_script("install.sh", "--no-setup", success=False)
            self.run_script("uninstall.sh", "--purge-profile", success=False)

    def test_running_launcher_holds_lock_and_signal_releases_it(self):
        self.marker.touch()
        process = subprocess.Popen(["bash", str(ROOT / "launch.sh")],
                                   env={**self.env, "MOCK_BROWSER_SECONDS": "10"},
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            for _ in range(100):
                if self.log.exists() and any(c[0] == "run" for c in self.calls()):
                    break
                time.sleep(0.02)
            else:
                self.fail("Mock browser did not start")
            result = self.run_script("launch.sh", "--setup", success=False)
            self.assertIn("already open", result.stderr)
            self.run_script("install.sh", "--no-setup", success=False)
        finally:
            process.terminate()
            process.communicate(timeout=5)
        self.run_script("launch.sh", "--setup")

    def test_uninstall_preserves_normal_profile_and_keeps_dedicated_by_default(self):
        self.run_script("install.sh", "--no-setup", "--skip-steam")
        self.profile.joinpath("sentinel").write_text("keep login")
        self.run_script("uninstall.sh")
        self.assertFalse((self.data / "launch.sh").exists())
        self.assertEqual(self.profile.joinpath("sentinel").read_text(), "keep login")
        self.assertTrue(self.marker.exists())
        self.run_script("uninstall.sh", "--purge-profile")
        self.assertFalse(self.profile.exists())
        self.assertTrue(self.normal.exists())
        self.assertEqual(self.legacy_profile.joinpath("sentinel").read_text(), "legacy extensions and login")

    def test_unsafe_shortcuts_stop_uninstall_before_removal(self):
        self.run_script("install.sh", "--no-setup", "--skip-steam")
        shortcut = self.home / ".local/share/Steam/userdata/123/config/shortcuts.vdf"
        shortcut.parent.mkdir(parents=True)
        shortcut.write_bytes(b"broken file")
        self.run_script("uninstall.sh", "--purge-profile", success=False)
        self.assertTrue((self.data / "launch.sh").exists())
        self.assertTrue(self.profile.exists())
        self.assertEqual(shortcut.read_bytes(), b"broken file")

    def test_bad_arguments_fail_before_install(self):
        self.run_script("install.sh", "--steam-user", success=False)
        self.run_script("uninstall.sh", "--unknown", success=False)
        self.run_script("launch.sh", "--unknown", success=False)
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
