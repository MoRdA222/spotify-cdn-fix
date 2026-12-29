"""Minimal read-only local bridge; no proxy credentials or core control exposed."""
import hmac
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from routing import BRIDGE_PORT, ORIGIN, TOKEN_RE

def make_handler(token, snapshot):
    if not TOKEN_RE.fullmatch(token):
        raise ValueError("Invalid bridge token")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def valid_origin(self):
            return (self.headers.get("Host") == f"127.0.0.1:{BRIDGE_PORT}"
                    and self.headers.get("Origin") == ORIGIN)
        def reply(self, code, data=None):
            body = json.dumps(data).encode() if data is not None else b""
            self.send_response(code)
            if self.valid_origin():
                self.send_header("Access-Control-Allow-Origin", ORIGIN)
                self.send_header("Vary", "Origin")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_OPTIONS(self):
            if not self.valid_origin() or self.path != "/status":
                return self.reply(403)
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", ORIGIN)
            self.send_header("Access-Control-Allow-Methods", "GET")
            self.send_header("Access-Control-Allow-Headers", "Authorization")
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Content-Length", "0")
            self.end_headers()
        def do_GET(self):
            if not self.valid_origin() or not hmac.compare_digest(
                    self.headers.get("Authorization", "").encode("latin-1"), ("Bearer " + token).encode()):
                return self.reply(403)
            if self.path != "/status":
                return self.reply(404)
            status = snapshot()
            fields = ("running", "tun_reported", "version", "country", "delay", "proxied",
                      "other_route", "received", "sent")
            self.reply(200, {k: status[k] for k in fields if k in status})
        def do_POST(self):
            self.reply(405)
    return Handler

def serve(token, snapshot):
    return ThreadingHTTPServer(("127.0.0.1", BRIDGE_PORT), make_handler(token, snapshot))
