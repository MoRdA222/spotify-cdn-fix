"""Per-session UTF-8 local log. No network upload, no deletion of previous logs."""
import os
import platform
import re
from datetime import datetime
from pathlib import Path

def log_directory(system=None):
    system = system or platform.system()
    if system == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local"))
        return base / "SpotifyCDNFix" / "logs"
    if system == "Darwin":
        return Path.home() / "Library" / "Logs" / "SpotifyCDNFix"
    return Path.home() / ".local" / "state" / "SpotifyCDNFix" / "logs"

class SessionLog:
    def __init__(self, directory=None):
        directory = Path(directory) if directory is not None else log_directory()
        directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        self.path = directory / f"installer-{stamp}-{os.getpid()}.log"
        with self.path.open("x", encoding="utf-8") as handle:
            handle.write("Spotify CDN Fix\n")

    def append(self, line):
        clean = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", str(line))
        stamp = datetime.now().astimezone().isoformat(timespec="seconds")
        with self.path.open("a", encoding="utf-8") as handle:
            for part in clean.splitlines() or [""]:
                handle.write(f"[{stamp}] {part}\n")
