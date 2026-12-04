#!/usr/bin/env python3
"""Замена Nginx на стенде (в рабочей среде Nginx не установлен):
HTTPS 443 с сертификатом portal.test и HTTP 80 с редиректом — то же поведение, что в nginx/portal.test.conf."""
import http.server, ssl, threading, functools, sys
root, crt, key = sys.argv[1:4]
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)

class Redirect(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(301); self.send_header("Location", "https://portal.test" + self.path); self.end_headers()

http80 = http.server.ThreadingHTTPServer(("0.0.0.0", 80), Redirect)
threading.Thread(target=http80.serve_forever, daemon=True).start()
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.minimum_version = ssl.TLSVersion.TLSv1_2
ctx.load_cert_chain(crt, key)
https = http.server.ThreadingHTTPServer(("0.0.0.0", 443), H)
https.socket = ctx.wrap_socket(https.socket, server_side=True)
https.serve_forever()
