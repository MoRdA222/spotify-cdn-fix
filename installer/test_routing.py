import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from routing import parse_vless, make_config, connection_summary, PROXY, ORIGIN
from routing_bridge import make_handler

BASE = "vless://00000000-0000-4000-8000-000000000001@example.net:443?"
class Profiles(unittest.TestCase):
    def test_tls(self):
        p = parse_vless(BASE + "security=tls&type=ws&path=%2Ftest&host=example.net")
        self.assertEqual(p["ws-opts"]["path"], "/test")
        self.assertFalse(p["skip-cert-verify"])
    def test_reality(self):
        p = parse_vless(BASE + "security=reality&type=tcp&sni=example.net&pbk=" + "A"*43 +
                        "&sid=abcd&flow=xtls-rprx-vision")
        self.assertEqual(p["reality-opts"]["short-id"], "abcd")
        self.assertEqual(p["flow"], "xtls-rprx-vision")
    def test_reject(self):
        for tail in ["security=none", "security=tls&allowInsecure=1", "security=reality",
                     "security=tls&security=tls", "security=tls&type=xhttp", "foo=bar",
                     "security=tls&path=%0Asecret", "security=tls&type=ws&flow=xtls-rprx-vision"]:
            with self.subTest(tail=tail), self.assertRaisesRegex(ValueError, "Unsupported or invalid"):
                parse_vless(BASE + tail)
    def test_config(self):
        c = make_config(parse_vless(BASE+"security=tls"), 10001, 10002, "a"*64, "b"*64)
        self.assertEqual(c["rules"], ["PROCESS-NAME,Spotify.exe,"+PROXY, "MATCH,DIRECT"])
        self.assertFalse(c["allow-lan"])
        self.assertEqual(c["external-controller"], "127.0.0.1:10001")
        self.assertEqual(c["listeners"][0]["proxy"], PROXY)
        self.assertTrue(c["tun"]["strict-route"])
    def test_summary(self):
        data = {"connections":[
            {"metadata":{"processPath":r"C:\Spotify\Spotify.exe"}, "chains":[PROXY], "download": 42, "upload": 3},
            {"metadata":{"process":"Spotify.exe"}, "chains":["DIRECT"]},
            {"metadata":{"process":"chrome.exe"}, "chains":[PROXY], "download": 999}]}
        self.assertEqual(connection_summary(data), {"proxied":1,"other_route":1,"received":42,"sent":3})

class Bridge(unittest.TestCase):
    def test_authorization_and_redaction(self):
        token = "a"*64
        server = ThreadingHTTPServer(("127.0.0.1",0), make_handler(token, lambda: {"running":True,"uuid":"secret"}))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        try:
            with patch("routing_bridge.BRIDGE_PORT", port):
                def get(origin, auth, path="/status", method="GET"):
                    c = http.client.HTTPConnection("127.0.0.1",port,timeout=2)
                    try:
                        c.request(method,path,headers={"Origin":origin,"Authorization":auth})
                        r=c.getresponse()
                        return r.status,r.read()
                    finally:
                        c.close()
                self.assertEqual(get("https://evil.example","Bearer "+token)[0],403)
                self.assertEqual(get(ORIGIN,"")[0],403)
                self.assertEqual(get(ORIGIN,"Bearer "+token,"/configs")[0],404)
                self.assertEqual(get(ORIGIN,"Bearer "+token,method="POST")[0],405)
                status,body=get(ORIGIN,"Bearer "+token)
                self.assertEqual(status,200)
                self.assertEqual(json.loads(body),{"running":True})
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
