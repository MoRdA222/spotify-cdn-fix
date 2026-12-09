import unittest
from unittest.mock import patch
import subprocess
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
    @patch("backend.subprocess.run")
    def test_windows_state_json(self, run, _):
        run.return_value = subprocess.CompletedProcess([], 0, '{"store": true, "desktop": null}', "")
        self.assertTrue(backend.windows_state()["store"])
        self.assertTrue(run.call_args.args[0][-1].endswith("windows-status.ps1"))
        run.return_value = subprocess.CompletedProcess([], 1, "", "preflight failed")
        with self.assertRaises(RuntimeError):
            backend.windows_state()

    @patch("backend.platform.system", return_value="Windows")
    @patch("backend.dependency_status", return_value="Spicetify: OK")
    @patch("backend.windows_state", return_value={"store": True, "desktop": None, "running": False})
    def test_store_status(self, *_):
        self.assertIn("Microsoft Store", backend.status_lines())

    def test_friendly_preflight_errors(self):
        self.assertIn("Microsoft Store", backend.action_error(1, "Microsoft Store Spotify is installed"))
        self.assertIn("Настройки Spotify", backend.action_error(1, "Spotify preferences not found"))
        self.assertIn("кодом 5", backend.action_error(5, "unknown"))

if __name__ == "__main__":
    unittest.main()
