"""Local installer helpers. No persistent service, no network reconfiguration."""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "0.3.0-preview.1"
CORE_VERSION = "0.2.1"
ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
HOSTS = ("i.scdn.co", "image-cdn-ak.spotifycdn.com", "image-cdn-fa.spotifycdn.com")
ARTWORK = "ab67616d00001e02ff9ca10b55ce82ae553c8228"

def child_env(system=None):
    system = system or platform.system()
    env = os.environ.copy()
    home = Path.home()
    if system == "Darwin":
        extra = ["/opt/homebrew/bin", "/opt/homebrew/sbin", "/usr/local/bin",
                 "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
    elif system == "Windows":
        local = Path(env.get("LOCALAPPDATA", str(home / "AppData/Local")))
        extra = [str(local / "Microsoft/WinGet/Links"), str(local / "Microsoft/WindowsApps"),
                 str(local / "spicetify")]
        # Finder/Explorer may inherit a stale PATH after installing dependencies.
        try:
            import winreg
            for hive, key in [(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                              (winreg.HKEY_CURRENT_USER, "Environment")]:
                with winreg.OpenKey(hive, key) as handle:
                    extra.extend(os.path.expandvars(winreg.QueryValueEx(handle, "Path")[0]).split(os.pathsep))
        except OSError:
            pass
    else:
        extra = []
    env["PATH"] = os.pathsep.join(dict.fromkeys([p for p in env.get("PATH", "").split(os.pathsep) + extra if p]))
    env["NO_COLOR"] = "1"
    return env

def payload_ok():
    expected = ("src/spotify-cdn-fix.js", "scripts/install-macos.sh",
                "scripts/uninstall-macos.sh", "scripts/install-windows.ps1",
                "scripts/uninstall-windows.ps1")
    return all((ROOT / p).is_file() for p in expected) and (
        'const VERSION = "' + CORE_VERSION + '";'
    ) in (ROOT / expected[0]).read_text(encoding="utf-8")

def action_command(action, system=None):
    system = system or platform.system()
    if action not in ("install", "uninstall"):
        raise ValueError("Unknown action")
    if system == "Darwin":
        return ["/bin/bash", str(ROOT / "scripts" / (action + "-macos.sh"))]
    if system == "Windows":
        powershell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        return [str(powershell), "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
                "Bypass", "-File", str(ROOT / "scripts" / (action + "-windows.ps1"))]
    raise RuntimeError("Supported systems: macOS and Windows")

def startup_flags():
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0

def run_action(action, emit):
    if not payload_ok():
        raise RuntimeError("Installer payload missing or version mismatch.")
    with subprocess.Popen(action_command(action), env=child_env(), cwd=str(ROOT),
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                          errors="replace", creationflags=startup_flags()) as process:
        for line in process.stdout:
            emit(line.rstrip())
        result = process.wait()
    if result:
        raise RuntimeError(f"Команда завершилась с кодом {result}. См. журнал.")

def probe(host):
    if host not in HOSTS:
        raise ValueError("Unknown CDN")
    env = child_env()
    curl = shutil.which("curl.exe" if os.name == "nt" else "curl", path=env["PATH"])
    if not curl:
        return False, "curl не найден"
    command = [curl, "-q", "-sS", "-4", "--connect-timeout", "5", "--max-time", "10",
               "-o", os.devnull, "-w", "%{http_code} %{content_type} %{size_download}",
               f"https://{host}/image/{ARTWORK}"]
    try:
        result = subprocess.run(command, env=env, capture_output=True, text=True,
                                timeout=13, creationflags=startup_flags())
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    output = result.stdout.strip()
    fields = output.split()
    ok = (result.returncode == 0 and len(fields) >= 3 and fields[0] == "200"
          and fields[1].startswith("image/") and fields[-1].isdigit() and int(fields[-1]) > 0)
    return ok, output + ((" | " + result.stderr.strip()) if result.stderr.strip() else "")

def dependency_status():
    env = child_env()
    found = shutil.which("spicetify", path=env["PATH"])
    return "Spicetify: " + ("обнаружен" if found else "не найден; установщик попробует установить")
