"""Local installer helpers. No persistent service, no network reconfiguration."""
import os
import ctypes
import plistlib
import re
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "0.4.0-preview.2"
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
                "scripts/uninstall-windows.ps1", "scripts/windows-common.ps1", "scripts/windows-status.ps1", "src/spotify-routing-monitor.js")
    return all((ROOT / p).is_file() for p in expected) and (
        'const VERSION = "' + CORE_VERSION + '";'
    ) in (ROOT / expected[0]).read_text(encoding="utf-8")

def action_command(action, system=None, close_spotify=False):
    system = system or platform.system()
    if action not in ("install", "uninstall"):
        raise ValueError("Unknown action")
    if system == "Darwin":
        return ["/bin/bash", str(ROOT / "scripts" / (action + "-macos.sh"))]
    if system == "Windows":
        powershell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        command = [str(powershell), "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
                   "Bypass", "-File", str(ROOT / "scripts" / (action + "-windows.ps1"))]
        if close_spotify:
            command.append("-CloseSpotify")
        return command
    raise RuntimeError("Supported systems: macOS and Windows")

def startup_flags():
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0

def is_elevated():
    system = platform.system()
    if system == "Windows":
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    if system == "Darwin":
        return os.geteuid() == 0
    return False

def assert_standard_user():
    if is_elevated():
        raise RuntimeError("Не запускайте установщик от имени администратора или root. Закройте его и запустите как обычный пользователь.")

def run_action(action, emit, close_spotify=False):
    assert_standard_user()
    if not payload_ok():
        raise RuntimeError("Installer payload missing or version mismatch.")
    tail = []
    with subprocess.Popen(action_command(action, close_spotify=close_spotify), env=child_env(), cwd=str(ROOT),
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                          errors="replace", creationflags=startup_flags()) as process:
        for line in process.stdout:
            line = line.rstrip()
            tail.append(line)
            if len(tail) > 80:
                tail.pop(0)
            emit(line)
        result = process.wait()
    if result:
        raise RuntimeError(action_error(result, "\n".join(tail)))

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


def windows_state():
    if platform.system() != "Windows":
        return {}
    command = action_command("install")
    command[-1] = str(ROOT / "scripts/windows-status.ps1")
    result = subprocess.run(command, env=child_env(), capture_output=True, text=True,
                            encoding="utf-8-sig", errors="replace", timeout=25,
                            creationflags=startup_flags())
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "Не удалось проверить Spotify.")
    state = json.loads(result.stdout)
    if not isinstance(state, dict):
        raise RuntimeError("Неверный формат состояния Spotify.")
    return state

def mac_state():
    env = child_env()
    resources = Path(env.get("SPOTIFY_RESOURCES") or "/Applications/Spotify.app/Contents/Resources")
    desktop = resources.parent.parent
    exists = (resources / "Apps").is_dir()
    version = None
    if exists:
        try:
            with (resources.parent / "Info.plist").open("rb") as handle:
                version = plistlib.load(handle).get("CFBundleShortVersionString")
        except (OSError, ValueError, plistlib.InvalidFileException):
            pass
    config = Path(env.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")) / "spicetify/config-xpui.ini"
    exe = shutil.which("spicetify", path=env["PATH"])
    if exe:
        result = subprocess.run([exe, "-c"], env=env, capture_output=True,
                                text=True, timeout=15, creationflags=startup_flags())
        if result.returncode == 0 and result.stdout.strip():
            candidate = Path(result.stdout.strip().splitlines()[-1])
            if candidate.is_absolute():
                config = candidate
    registered, ext_version = False, None
    if config.is_file():
        match = re.search(r"(?m)^\s*extensions\s*=([^\r\n]*)", config.read_text(encoding="utf-8-sig", errors="replace"))
        if match:
            registered = "spotify-cdn-fix.js" in [v.strip() for v in match.group(1).split("|")]
    extension = config.parent / "Extensions/spotify-cdn-fix.js"
    if extension.is_file():
        match = re.search(r'const VERSION = "([^"]+)"', extension.read_text(encoding="utf-8", errors="replace"))
        if match:
            ext_version = match.group(1)
    proc = subprocess.run(["/usr/bin/pgrep", "-x", "Spotify"], capture_output=True, timeout=5)
    return {"desktop": str(desktop) if exists else None, "version": version,
            "prefs": (Path.home() / "Library/Application Support/Spotify/prefs").is_file(),
            "running": proc.returncode == 0, "registered": registered,
            "extensionVersion": ext_version, "store": False}

def status_lines():
    system = platform.system()
    if system not in ("Windows", "Darwin"):
        return dependency_status()
    state = windows_state() if system == "Windows" else mac_state()
    if state.get("desktop"):
        spotify = "Spotify: обычная версия " + (state.get("version") or "")
        if state.get("store"):
            spotify += " • также установлен Microsoft Store"
        if not state.get("prefs"):
            spotify += " • требуется первый запуск"
    elif state.get("store"):
        spotify = "Spotify: Microsoft Store — необходим обычный клиент"
    else:
        spotify = "Spotify: обычная версия не найдена"
    registration = ("в конфигурации включено" if state.get("registered") else "в конфигурации не включено")
    if state.get("extensionVersion"):
        registration += " • файл " + state["extensionVersion"]
    elif state.get("registered"):
        registration += " • файл отсутствует, требуется восстановление"
    running = "запущен" if state.get("running") else "закрыт"
    result = spotify + " • " + running + "\n" + dependency_status() + "\nCDN Fix: " + registration
    if is_elevated():
        result += "\nВнимание: для изменения Spotify запустите установщик без повышения прав."
    return result

def open_spotify():
    assert_standard_user()
    if platform.system() == "Windows":
        state = windows_state()
        if not state.get("desktop"):
            raise RuntimeError("Обычная версия Spotify не найдена.")
        subprocess.Popen([state["desktop"]], env=child_env(), creationflags=startup_flags())
    elif platform.system() == "Darwin":
        state = mac_state()
        if not state.get("desktop"):
            raise RuntimeError("Spotify не найден в стандартном каталоге.")
        subprocess.run(["/usr/bin/open", "-a", state["desktop"]], check=True)
    else:
        raise RuntimeError("Unsupported system")

def action_error(code, output):
    messages = {
        "Do not run as administrator or root": "Закройте установщик и запустите его без прав администратора или root.",
        "Microsoft Store Spotify is installed": "Обнаружена версия Spotify из Microsoft Store. Удалите её вручную и установите обычный Spotify с официального сайта.",
        "Spotify desktop installation not found": "Обычный Spotify не найден. Установите его с официального сайта.",
        "Spotify preferences not found": "Настройки Spotify не найдены. Запустите Spotify, войдите в аккаунт и повторите операцию.",
        "Spotify is still running": "Не удалось завершить все процессы Spotify. Закройте приложение и повторите операцию.",
        "Quit Spotify completely": "Полностью закройте Spotify и повторите операцию.",
        "Quit Spotify (Cmd+Q)": "Полностью закройте Spotify сочетанием Cmd+Q и повторите операцию.",
        "Spicetify installed but not yet on PATH": "Spicetify установлен, но не найден в PATH. Перезапустите установщик.",
    }
    for fragment, message in messages.items():
        if fragment in output:
            return message
    return f"Команда завершилась с кодом {code}. См. журнал."
