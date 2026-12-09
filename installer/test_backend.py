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

if __name__ == "__main__":
    unittest.main()
