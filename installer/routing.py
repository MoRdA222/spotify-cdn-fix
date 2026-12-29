"""Opt-in Windows routing preview; no automatic privilege elevation or persistent service."""
import base64
import csv
import ctypes
import http.client
import hashlib
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import tempfile
import uuid
from pathlib import Path
from ctypes import wintypes
from urllib.parse import urlsplit, parse_qsl, urlencode

PROXY = "SPOTIFY-VLESS"
BRIDGE_PORT = 18766
ORIGIN = "https://xpui.app.spotify.com"
TOKEN_RE = re.compile(r"[0-9a-f]{64}")

def parse_vless(link):
    """Strict supported subset; never include the input in error messages."""
    try:
        if not isinstance(link, str) or len(link) > 8192 or not link.startswith("vless://"):
            raise ValueError()
        if any(ord(c) < 32 for c in link):
            raise ValueError()
        u = urlsplit(link)
        if not u.username or u.password is not None or not u.hostname or not u.port or u.path not in ("", "/"):
            raise ValueError()
        host = u.hostname
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}", host):
                raise ValueError()
        uid = str(uuid.UUID(u.username))
        pairs = parse_qsl(u.query, keep_blank_values=True, strict_parsing=True, max_num_fields=32)
        q = dict(pairs)
        if len(pairs) != len(q):
            raise ValueError()
        allowed = {"encryption", "security", "type", "flow", "sni", "fp", "pbk", "sid",
                   "path", "host", "serviceName", "alpn", "headerType", "spx", "allowInsecure"}
        if set(q) - allowed or q.get("encryption", "none") != "none":
            raise ValueError()
        if q.get("allowInsecure", "0") not in ("0", "false") or q.get("headerType", "none") != "none":
            raise ValueError()
        if q.get("spx", "") not in ("", "/"):
            raise ValueError()
        security = q.get("security", "tls")
        network = q.get("type", "tcp")
        if security not in ("tls", "reality") or network not in ("tcp", "ws", "grpc"):
            raise ValueError()
        flow = q.get("flow", "")
        if flow not in ("", "xtls-rprx-vision") or (flow and network != "tcp"):
            raise ValueError()
        p = {"name": PROXY, "type": "vless", "server": host, "port": u.port,
             "uuid": uid, "network": network, "udp": True, "tls": True, "skip-cert-verify": False}
        if flow:
            p["flow"] = flow
        if q.get("sni"):
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}", q["sni"]):
                raise ValueError()
            p["servername"] = q["sni"]
        if q.get("fp"):
            if q["fp"] not in ("chrome", "firefox", "safari", "ios", "android", "edge", "random", "qq"):
                raise ValueError()
            p["client-fingerprint"] = q["fp"]
        if security == "reality":
            if network != "tcp" or not q.get("sni") or not re.fullmatch(r"[A-Za-z0-9_-]{43}", q.get("pbk", "")):
                raise ValueError()
            if not re.fullmatch(r"(?:[0-9a-fA-F]{2}){0,8}", q.get("sid", "")):
                raise ValueError()
            p["client-fingerprint"] = q.get("fp") or "chrome"
            p["reality-opts"] = {"public-key": q["pbk"], "short-id": q.get("sid", "")}
        elif "pbk" in q or "sid" in q:
            raise ValueError()
        if q.get("alpn"):
            p["alpn"] = q["alpn"].split(",")
        if network == "ws":
            p["ws-opts"] = {"path": q.get("path") or "/"}
            if q.get("host"):
                p["ws-opts"]["headers"] = {"Host": q["host"]}
        if network == "grpc":
            p["grpc-opts"] = {"grpc-service-name": q.get("serviceName", "")}
        if any(ord(c) < 32 or ord(c) == 127 for v in q.values() for c in v):
            raise ValueError()
        return p
    except (ValueError, TypeError, UnicodeError):
        raise ValueError("Unsupported or invalid VLESS profile (TLS/REALITY; TCP, WS or gRPC).") from None

def make_config(proxy, api_port, probe_port, api_secret, probe_secret):
    # The diagnostic inbound is authenticated and explicitly bound to the upstream.
    # No domain-wide Spotify rules: browser and all other processes are DIRECT.
    return {
        "mode": "rule", "log-level": "warning", "allow-lan": False, "ipv6": True,
        "find-process-mode": "always",
        "external-controller": f"127.0.0.1:{api_port}", "secret": api_secret,
        "external-controller-cors": {"allow-origins": [], "allow-private-network": False},
        "profile": {"store-selected": False, "store-fake-ip": False},
        "tun": {"enable": True, "stack": "mixed", "auto-route": True,
                "auto-detect-interface": True, "strict-route": True},
        "listeners": [{"name": "diagnostic", "type": "mixed", "listen": "127.0.0.1",
                       "port": probe_port, "proxy": PROXY, "udp": False,
                       "users": [{"username": "probe", "password": probe_secret}]}],
        "proxies": [proxy],
        "rules": ["PROCESS-NAME,Spotify.exe," + PROXY, "MATCH,DIRECT"]
    }

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

def private_dir():
    """Session-only config; restrict ACL to current user and SYSTEM before writing secrets."""
    if os.name != "nt":
        raise RuntimeError("Windows only")
    root = Path(os.environ["LOCALAPPDATA"]) / "SpotifyCDNFix"
    root.mkdir(exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="routing-", dir=root))
    try:
        sys32 = Path(os.environ["SystemRoot"]) / "System32"
        data = subprocess.check_output([str(sys32 / "whoami.exe"), "/user", "/fo", "csv", "/nh"],
                                       text=True, creationflags=subprocess.CREATE_NO_WINDOW)
        sid = next(row[1] for row in csv.reader(data.splitlines()) if len(row) == 2)
        if not re.fullmatch(r"S-1-[0-9-]+", sid):
            raise RuntimeError("User SID unavailable")
        subprocess.run([str(sys32 / "icacls.exe"), str(directory), "/inheritance:r", "/grant:r",
                        f"*{sid}:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        return directory
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise RuntimeError("Could not protect routing session folder.") from None

def core_json(port, token, path):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=12)
    try:
        conn.request("GET", path, headers={"Authorization": "Bearer " + token})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError("Core API unavailable")
        return json.loads(response.read(2_000_000))
    finally:
        conn.close()

def probe_geo(port, password):
    # Explicit opt-in request via authenticated inbound, never an ambient system proxy.
    conn = http.client.HTTPSConnection("127.0.0.1", port, timeout=15,
                                       context=ssl.create_default_context())
    auth = base64.b64encode(("probe:" + password).encode()).decode()
    conn.set_tunnel("ipinfo.io", 443, headers={"Proxy-Authorization": "Basic " + auth})
    try:
        conn.request("GET", "/json", headers={"Host": "ipinfo.io", "Accept": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError("Geo check failed")
        data = json.loads(response.read(65536))
        country = data.get("country", "")
        if not re.fullmatch(r"[A-Z]{2}", country):
            raise RuntimeError("Unknown exit country")
        return {"country": country, "ip": str(ipaddress.ip_address(data["ip"]))}
    finally:
        conn.close()

def connection_summary(data):
    result = {"proxied": 0, "other_route": 0, "received": 0, "sent": 0}
    for c in data.get("connections") or []:
        m = c.get("metadata") or {}
        process = str(m.get("process", "") or m.get("processPath", "")).replace("\\", "/").split("/")[-1].lower()
        if process != "spotify.exe":
            continue
        if PROXY in (c.get("chains") or []):
            result["proxied"] += 1
            result["received"] += max(0, int(c.get("download") or 0))
            result["sent"] += max(0, int(c.get("upload") or 0))
        else:
            result["other_route"] += 1
    return result

class Session:
    def __init__(self, link):
        proxy = parse_vless(link)
        self.api_port = free_port()
        self.probe_port = free_port()
        while self.probe_port == self.api_port:
            self.probe_port = free_port()
        self.api_secret = secrets.token_hex(32)
        self.probe_secret = secrets.token_hex(32)
        self.directory = private_dir()
        self.config = self.directory / "session.yaml"
        try:
            # JSON is valid YAML; avoids unsafe interpolation or YAML tags.
            self.config.write_text(json.dumps(make_config(proxy, self.api_port, self.probe_port,
                                                        self.api_secret, self.probe_secret)), encoding="utf-8")
        except Exception:
            shutil.rmtree(self.directory, ignore_errors=True)
            raise
        self.geo = None
        self.delay = None
        self.handle = None

    def start(self, executable, sha256):
        exe = Path(executable).resolve(strict=True)
        if exe.suffix.lower() != ".exe":
            raise RuntimeError("Select official Mihomo executable")
        if not re.fullmatch(r"[0-9a-fA-F]{64}", sha256):
            raise RuntimeError("Expected SHA256 required")
        with exe.open("rb") as file:
            if hashlib.file_digest(file, "sha256").hexdigest() != sha256.lower():
                raise RuntimeError("Mihomo checksum mismatch")
        test = subprocess.run([str(exe), "-t", "-d", str(self.directory), "-f", str(self.config)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
        if test.returncode:
            raise RuntimeError("Mihomo rejected session configuration")
        arguments = subprocess.list2cmdline(["-d", str(self.directory), "-f", str(self.config)])
        # User explicitly chose the binary; only it receives UAC, not installer or plugin.
        class ExecuteInfo(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG),
                        ("hwnd", wintypes.HWND), ("lpVerb", wintypes.LPCWSTR),
                        ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                        ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int),
                        ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
                        ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                        ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE),
                        ("hProcess", wintypes.HANDLE)]
        info = ExecuteInfo()
        info.cbSize = ctypes.sizeof(info)
        info.fMask = 0x40  # SEE_MASK_NOCLOSEPROCESS
        info.lpVerb, info.lpFile, info.lpParameters = "runas", str(exe), arguments
        info.lpDirectory, info.nShow = str(self.directory), 1
        call = ctypes.windll.shell32.ShellExecuteExW
        call.argtypes = [ctypes.POINTER(ExecuteInfo)]
        call.restype = wintypes.BOOL
        if not call(ctypes.byref(info)) or not info.hProcess:
            raise RuntimeError("Mihomo launch cancelled or failed")
        self.handle = info.hProcess

    def active(self):
        if not self.handle:
            return False
        wait = ctypes.windll.kernel32.WaitForSingleObject
        wait.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        wait.restype = wintypes.DWORD
        return wait(self.handle, 0) != 0  # unknown status is treated as active


    def status(self):
        info = core_json(self.api_port, self.api_secret, "/version")
        cfg = core_json(self.api_port, self.api_secret, "/configs")
        summary = connection_summary(core_json(self.api_port, self.api_secret, "/connections"))
        return {"running": True, "tun_reported": bool((cfg.get("tun") or {}).get("enable")),
                "version": str(info.get("version", ""))[:40], "country": (self.geo or {}).get("country"),
                "delay": self.delay,
                **summary}

    def check_geo(self):
        self.geo = None
        self.delay = None
        delay = core_json(self.api_port, self.api_secret, "/proxies/" + PROXY + "/delay?" +
                          urlencode({"url": "https://www.gstatic.com/generate_204", "timeout": 8000}))
        self.geo = probe_geo(self.probe_port, self.probe_secret)
        self.delay = delay.get("delay")
        return {**self.geo, "delay": self.delay}

    def cleanup(self):
        if self.active():
            raise RuntimeError("Stop Mihomo before deleting its session.")
        if self.handle:
            close = ctypes.windll.kernel32.CloseHandle
            close.argtypes = [wintypes.HANDLE]
            close(self.handle)
            self.handle = None
        shutil.rmtree(self.directory)
