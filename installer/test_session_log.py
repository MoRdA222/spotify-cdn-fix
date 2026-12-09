import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from session_log import SessionLog, log_directory

class SessionLogTests(unittest.TestCase):
    def test_windows_path(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LOCALAPPDATA": tmp}):
            self.assertEqual(log_directory("Windows"), Path(tmp) / "SpotifyCDNFix" / "logs")

    def test_unique_utf8_sessions_and_escape_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = SessionLog(tmp)
            second = SessionLog(tmp)
            self.assertNotEqual(first.path, second.path)
            first.append("\x1b[32mУстановка завершена\x1b[0m")
            first.append("line 1\nline 2")
            data = first.path.read_text(encoding="utf-8")
            self.assertIn("Установка завершена", data)
            self.assertNotIn("\x1b", data)
            self.assertIn("line 2", data)
            self.assertNotIn("Установка", second.path.read_text(encoding="utf-8"))

    def test_unwritable_directory_reports_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "not-a-directory"
            file.touch()
            with self.assertRaises(OSError):
                SessionLog(file)

if __name__ == "__main__":
    unittest.main()
