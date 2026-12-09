import unittest
from unittest.mock import patch
import subprocess
import tempfile
from pathlib import Path
import plistlib
import backend

class BackendTests(unittest.TestCase):
    def test_payload(self):
        self.assertTrue(backend.payload_ok())

    def test_commands(self):
        self.assertEqual(backend.action_command("install", "Darwin")[0], "/bin/bash")
        self.assertTrue(backend.action_command("uninstall", "Windows")[-1].endswith("uninstall-windows.ps1"))
        with self.assertRaises(ValueError):
            backend.action_command("other", "Darwin")
        with self.assertRaises(RuntimeError):
            backend.action_command("install", "Linux")

    @patch("backend.shutil.which", return_value="curl")
    @patch("backend.subprocess.run")
    def test_probe_requires_successful_image(self, run, _):
        for code, output, expected in [(0, "200 image/jpeg 15475", True),
                                        (0, "200 text/html 15475", False),
                                        (0, "403 image/jpeg 100", False),
                                        (0, "200 image/jpeg 0", False),
                                        (28, "000  0", False)]:
            run.return_value = subprocess.CompletedProcess([], code, output, "")
            ok, _ = backend.probe(backend.HOSTS[0])
            self.assertEqual(ok, expected)
        with self.assertRaises(ValueError):
            backend.probe("example.com")

    def test_close_flag_only_windows_and_opt_in(self):
        self.assertNotIn("-CloseSpotify", backend.action_command("install", "Windows"))
        self.assertEqual(backend.action_command("uninstall", "Windows", close_spotify=True)[-1], "-CloseSpotify")
        self.assertNotIn("-CloseSpotify", backend.action_command("install", "Darwin", close_spotify=True))

    @patch("backend.platform.system", return_value="Windows")
    @patch("backend.child_env", return_value={"PATH": ""})
    @patch("backend.subprocess.run")
    def test_windows_state_json(self, run, _env, _system):
        run.return_value = subprocess.CompletedProcess([], 0, '{"store": true, "desktop": null}', "")
        self.assertTrue(backend.windows_state()["store"])
        self.assertTrue(run.call_args.args[0][-1].endswith("windows-status.ps1"))
        run.return_value = subprocess.CompletedProcess([], 1, "", "preflight failed")
        with self.assertRaises(RuntimeError):
            backend.windows_state()

    @patch("backend.is_elevated", return_value=False)
    @patch("backend.platform.system", return_value="Windows")
    @patch("backend.dependency_status", return_value="Spicetify: OK")
    @patch("backend.windows_state", return_value={"store": True, "desktop": None, "running": False})
    def test_store_status(self, *_):
        self.assertIn("Microsoft Store", backend.status_lines())

    def test_friendly_preflight_errors(self):
        self.assertIn("Microsoft Store", backend.action_error(1, "Microsoft Store Spotify is installed"))
        self.assertIn("Настройки Spotify", backend.action_error(1, "Spotify preferences not found"))
        self.assertIn("кодом 5", backend.action_error(5, "unknown"))
        for output in ("Quit Spotify (Cmd+Q) first.", "Quit Spotify (Cmd+Q), then rerun this script."):
            self.assertIn("Cmd+Q", backend.action_error(1, output))
            self.assertIn("Полностью закройте Spotify", backend.action_error(1, output))

    @patch("backend.is_elevated", return_value=True)
    @patch("backend.subprocess.Popen")
    def test_elevated_patch_blocked_before_subprocess(self, popen, _):
        with self.assertRaisesRegex(RuntimeError, "администратора"):
            backend.run_action("install", lambda _: None)
        with self.assertRaises(RuntimeError):
            backend.open_spotify()
        popen.assert_not_called()

    @patch("backend.is_elevated", return_value=False)
    def test_standard_user_allowed(self, _):
        backend.assert_standard_user()

    @patch("backend.shutil.which", return_value=None)
    @patch("backend.subprocess.run")
    def test_mac_state_reads_plist_and_configuration(self, run, _):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            resources = home / "Spotify.app/Contents/Resources"
            (resources / "Apps").mkdir(parents=True)
            with (resources.parent / "Info.plist").open("wb") as handle:
                plistlib.dump({"CFBundleShortVersionString": "1.3.13"}, handle)
            prefs = home / "Library/Application Support/Spotify/prefs"
            prefs.parent.mkdir(parents=True)
            prefs.touch()
            cfg = home / ".config/spicetify"
            (cfg / "Extensions").mkdir(parents=True)
            (cfg / "config-xpui.ini").write_text("extensions = other.js|spotify-cdn-fix.js\n", encoding="utf-8")
            (cfg / "Extensions/spotify-cdn-fix.js").write_text('const VERSION = "0.2.1";', encoding="utf-8")
            run.return_value = subprocess.CompletedProcess([], 0)
            with patch("backend.Path.home", return_value=home), patch("backend.child_env", return_value={"PATH": "", "SPOTIFY_RESOURCES": str(resources)}):
                state = backend.mac_state()
            self.assertEqual(state["version"], "1.3.13")
            self.assertTrue(state["registered"])
            self.assertTrue(state["running"])
            self.assertTrue(state["prefs"])
            self.assertEqual(state["extensionVersion"], "0.2.1")

if __name__ == "__main__":
    unittest.main()
