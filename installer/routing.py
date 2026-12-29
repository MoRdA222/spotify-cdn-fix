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
import struct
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

class ProfileError(ValueError):
    """A safe, user-facing message that never contains input credentials."""

class StartError(RuntimeError):
    """A safe, user-facing startup diagnostic."""

def invalid(reason):
    raise ProfileError("Unsupported or invalid VLESS profile: " + reason)

def parse_vless(link):
    """Strict supported subset; never include the input in error messages."""
    try:
        if not isinstance(link, str) or len(link) > 8192 or not link.startswith("vless://"):
            invalid("expected one vless:// link.")
        if any(ord(c) < 32 for c in link):
            raise ValueError()
        u = urlsplit(link)
        if not u.username or u.password is not None or not u.hostname or not u.port or u.path not in ("", "/"):
            invalid("missing UUID, server or port, or malformed address.")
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
        if set(q) - allowed:
            invalid("provider uses an unsupported query parameter; try importing its JSON profile.")
        if q.get("encryption", "none") != "none":
            invalid("unsupported encryption mode.")
        if q.get("allowInsecure", "0") not in ("0", "false") or q.get("headerType", "none") != "none":
            raise ValueError()
        if q.get("spx", "") not in ("", "/"):
            raise ValueError()
        security = q.get("security", "tls")
        network = q.get("type", "tcp")
        if security not in ("tls", "reality") or network not in ("tcp", "ws", "grpc"):
            invalid("only TLS/REALITY and TCP, WS or gRPC supported.")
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
    except ProfileError:
        raise
    except (ValueError, TypeError, UnicodeError):
        invalid("check UUID, server, port and TLS/REALITY options.")

def _obj(value):
    if not isinstance(value, dict):
        invalid("expected a JSON object.")
    return value

def _one(values):
    if not isinstance(values, list) or len(values) != 1:
        invalid("JSON must contain exactly one matching VLESS node.")
    return _obj(values[0])

def _subset(obj, allowed):
    if set(obj) - set(allowed):
        invalid("JSON contains unsupported VLESS node or transport settings.")

def _link_from_node(server, port, uid, params):
    # Convert only validated fields to URI and reuse the strict parser.
    if not isinstance(server, str) or not isinstance(uid, str) or type(port) is not int or not 1 <= port <= 65535:
        invalid("missing JSON server, UUID or port.")
    if ":" in server:
        try:
            server = "[" + str(ipaddress.IPv6Address(server)) + "]"
        except ValueError:
            invalid("invalid IPv6 address.")
    elif not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}", server):
        invalid("invalid server address.")
    if not all(isinstance(v, str) for v in params.values()):
        invalid("JSON transport settings must be strings.")
    try:
        uid = str(uuid.UUID(uid))
    except ValueError:
        invalid("invalid UUID.")
    return parse_vless(f"vless://{uid}@{server}:{port}?" + urlencode(params))

def _mihomo_node(node):
    _subset(node, {"name","type","server","port","uuid","network","udp","tls","skip-cert-verify",
                   "flow","servername","client-fingerprint","reality-opts","ws-opts","grpc-opts","alpn",
                   "packet-encoding","encryption"})
    if node.get("tls") is not True or node.get("skip-cert-verify", False) is not False:
        invalid("JSON requires TLS/REALITY with verification enabled.")
    if node.get("packet-encoding", "") not in ("", "xudp"):
        invalid("unsupported packet encoding.")
    if "udp" in node and type(node["udp"]) is not bool:
        invalid("invalid UDP setting.")
    net = node.get("network", "tcp")
    q = {"type": net, "security": "tls", "encryption": node.get("encryption", "none")}
    for source, target in (("flow","flow"),("servername","sni"),("client-fingerprint","fp")):
        if source in node:
            q[target] = node[source]
    if "alpn" in node:
        if not isinstance(node["alpn"], list) or not all(isinstance(v,str) for v in node["alpn"]):
            invalid("invalid ALPN list.")
        q["alpn"] = ",".join(node["alpn"])
    if "reality-opts" in node:
        r = _obj(node["reality-opts"])
        _subset(r, {"public-key","short-id"})
        q.update(security="reality", pbk=r.get("public-key",""), sid=r.get("short-id",""))
    if "ws-opts" in node:
        if net != "ws":
            invalid("WebSocket options require WS transport.")
        w = _obj(node["ws-opts"])
        _subset(w, {"path","headers"})
        h = _obj(w.get("headers",{}))
        _subset(h, {"Host"})
        q.update(path=w.get("path","/"), host=h.get("Host",""))
    if "grpc-opts" in node:
        if net != "grpc":
            invalid("gRPC options require gRPC transport.")
        g = _obj(node["grpc-opts"])
        _subset(g, {"grpc-service-name"})
        q["serviceName"] = g.get("grpc-service-name","")
    p = _link_from_node(node.get("server"), node.get("port"), node.get("uuid"), q)
    p["udp"] = node.get("udp", True)
    if "packet-encoding" in node:
        p["packet-encoding"] = node["packet-encoding"]
    return p

def _xray_node(node):
    _subset(node, {"protocol","tag","settings","streamSettings","mux"})
    if "mux" in node:
        mux = _obj(node["mux"])
        _subset(mux, {"enabled","concurrency","xudpConcurrency","xudpProxyUDP443"})
        if mux.get("enabled",False) is not False:
            invalid("Xray mux is not supported.")
    settings = _obj(node.get("settings"))
    _subset(settings, {"vnext"})
    server = _one(settings.get("vnext"))
    _subset(server, {"address","port","users"})
    user = _one(server.get("users"))
    _subset(user, {"id","encryption","flow","level","email"})
    stream = _obj(node.get("streamSettings"))
    _subset(stream, {"network","security","tlsSettings","realitySettings","wsSettings","grpcSettings","tcpSettings"})
    net = stream.get("network", "tcp")
    if net == "raw":
        net = "tcp"
    security = stream.get("security")
    if security not in ("tls","reality"):
        invalid("Xray JSON requires TLS or REALITY.")
    q = {"type":net,"security":security,"flow":user.get("flow",""),"encryption":user.get("encryption","none")}
    if security == "tls":
        if "realitySettings" in stream:
            invalid("conflicting TLS settings.")
        tls = _obj(stream.get("tlsSettings",{}))
        _subset(tls, {"serverName","fingerprint","allowInsecure","alpn"})
        if tls.get("allowInsecure",False) is not False:
            invalid("TLS certificate verification must be enabled.")
        if "alpn" in tls:
            if not isinstance(tls["alpn"],list) or not all(isinstance(v,str) for v in tls["alpn"]):
                invalid("invalid ALPN list.")
            q["alpn"] = ",".join(tls["alpn"])
    else:
        if "tlsSettings" in stream:
            invalid("conflicting REALITY settings.")
        tls = _obj(stream.get("realitySettings"))
        _subset(tls, {"serverName","fingerprint","publicKey","password","shortId","spiderX","show"})
        if tls.get("spiderX","") not in ("","/") or tls.get("show",False) is not False:
            invalid("unsupported REALITY options.")
        q.update(pbk=tls.get("publicKey",tls.get("password","")),sid=tls.get("shortId",""))
    for a,b in (("serverName","sni"),("fingerprint","fp")):
        if a in tls:
            q[b] = tls[a]
    if "wsSettings" in stream:
        if net != "ws":
            invalid("WebSocket options require WS transport.")
        w = _obj(stream["wsSettings"])
        _subset(w, {"path","headers"})
        h = _obj(w.get("headers",{}))
        _subset(h, {"Host"})
        q.update(path=w.get("path","/"),host=h.get("Host",""))
    if "grpcSettings" in stream:
        if net != "grpc":
            invalid("gRPC options require gRPC transport.")
        g = _obj(stream["grpcSettings"])
        _subset(g, {"serviceName","multiMode"})
        if g.get("multiMode",False) is not False:
            invalid("gRPC multiMode not supported.")
        q["serviceName"] = g.get("serviceName","")
    if "tcpSettings" in stream:
        if net != "tcp":
            invalid("TCP options require TCP transport.")
        t = _obj(stream["tcpSettings"])
        _subset(t, {"header"})
        h = _obj(t.get("header",{}))
        _subset(h, {"type"})
        if h.get("type","none") != "none":
            invalid("TCP header type not supported.")
    return _link_from_node(server.get("address"), server.get("port"), user.get("id"), q)

def parse_profile(text):
    if not isinstance(text, str) or len(text) > 262144:
        invalid("profile is too large.")
    text = text.strip()
    if text.startswith("vless://"):
        return parse_vless(text)
    def unique(pairs):
        result = {}
        for k,v in pairs:
            if k in result:
                invalid("duplicate JSON fields.")
            result[k] = v
        return result
    try:
        obj = _obj(json.loads(text, object_pairs_hook=unique))
        if "proxies" in obj:
            if not isinstance(obj["proxies"], list):
                invalid("invalid Mihomo proxies array.")
            obj = _one([p for p in obj["proxies"] if isinstance(p,dict) and p.get("type")=="vless"])
        elif "outbounds" in obj:
            if not isinstance(obj["outbounds"], list):
                invalid("invalid Xray outbounds array.")
            obj = _one([p for p in obj["outbounds"] if isinstance(p,dict) and p.get("protocol")=="vless"])
        if obj.get("type") == "vless":
            return _mihomo_node(obj)
        if obj.get("protocol") == "vless":
            return _xray_node(obj)
        invalid("expected a Mihomo or Xray VLESS node.")
    except ProfileError:
        raise
    except (ValueError,TypeError,RecursionError):
        invalid("invalid JSON or unsupported format.")

def executable_digest(executable):
    try:
        exe = Path(executable).resolve(strict=True)
        if exe.suffix.lower() != ".exe":
            raise StartError("Select the official Mihomo EXE.")
        with exe.open("rb") as f:
            if f.read(2) != b"MZ":
                raise StartError("Selected file is not a Windows executable.")
            f.seek(60)
            offset = struct.unpack("<I", f.read(4))[0]
            if offset > 16 * 1024 * 1024:
                raise StartError("Invalid executable header.")
            f.seek(offset)
            if f.read(4) != b"PE\0\0" or f.read(2) != b"\x64\x86":
                raise StartError("Select the Windows AMD64 (x64) Mihomo executable, not 386 or ARM64.")
            f.seek(0)
            return hashlib.file_digest(f, "sha256").hexdigest()
    except (OSError, struct.error):
        raise StartError("Unable to read Mihomo executable.") from None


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
        raise StartError("Could not protect routing session folder (Windows ACL).") from None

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
        proxy = parse_profile(link)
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
        actual = executable_digest(executable)
        expected = sha256.strip().lower().removeprefix("sha256:").strip()
        if expected and (not re.fullmatch(r"[0-9a-f]{64}", expected) or actual != expected):
            raise StartError("Mihomo SHA256 mismatch: expected the hash of the extracted EXE, not ZIP.")
        exe = Path(executable).resolve(strict=True)
        try:
            test = subprocess.run([str(exe), "-t", "-d", str(self.directory), "-f", str(self.config)],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
        except subprocess.TimeoutExpired:
            raise StartError("Mihomo config test timed out.") from None
        except OSError:
            raise StartError("Could not execute Mihomo config test.") from None
        if test.returncode:
            # Classify core output without echoing arbitrary text that can contain profile secrets.
            output = test.stdout.lower()
            reason = "configuration or core compatibility"
            for markers, label in [
                ((b"permission denied",b"access is denied"),"permission denied"),
                ((b"unknown field",b"unsupported",b"unmarshal"),"unsupported config field or value"),
                ((b"download",b"geoip",b"geosite"),"core resource download or geodata"),
                ((b"already in use",b"bind:"), "local port conflict"),
                ((b"invalid",b"parse"), "invalid generated configuration"),
            ]:
                if any(m in output for m in markers):
                    reason = label
                    break
            raise StartError(f"Mihomo config test failed (exit code {test.returncode}): {reason}.")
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
            raise StartError("Mihomo UAC launch cancelled or failed.")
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
        errors = []
        try:
            delay = core_json(self.api_port, self.api_secret, "/proxies/" + PROXY + "/delay?" +
                              urlencode({"url": "https://www.gstatic.com/generate_204", "timeout": 8000}))
            self.delay = delay.get("delay")
        except Exception:
            errors.append("Проверка задержки не прошла.")
        try:
            self.geo = probe_geo(self.probe_port, self.probe_secret)
        except Exception:
            errors.append("Не удалось проверить выходной IP через прокси.")
        return {**(self.geo or {}), "delay": self.delay, "errors": errors}

    def cleanup(self):
        if self.active():
            raise RuntimeError("Stop Mihomo before deleting its session.")
        if self.handle:
            close = ctypes.windll.kernel32.CloseHandle
            close.argtypes = [wintypes.HANDLE]
            close(self.handle)
            self.handle = None
        shutil.rmtree(self.directory)
