#!/usr/bin/env python2
from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
import urlparse
import requests
import time

BOX_HOST = "10.8.1.10"   # IP of your Enigma2 box

class ZapHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse.urlparse(self.path)
        params = urlparse.parse_qs(parsed.query)
        ref = params.get("ref", [None])[0]

        if not ref:
            self.send_response(400)
            self.end_headers()
            self.wfile.write("Missing ref parameter")
            return

        # 1) Zap first
        zap_url = "http://%s/web/zap?sRef=%s" % (BOX_HOST, ref)
        try:
            requests.get(zap_url, timeout=3)
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write("Zap failed: %s" % e)
            return

        # small delay to let tuner switch
        time.sleep(0.5)

        # 2) Redirect to stream URL
        stream_url = "http://%s:8001/%s" % (BOX_HOST, ref)
        self.send_response(302)
        self.send_header("Location", stream_url)
        self.end_headers()

def run(server_class=HTTPServer, handler_class=ZapHandler):
    server_address = ('', 8042)
    httpd = server_class(server_address, handler_class)
    print("Starting zap proxy on port 8042...")
    httpd.serve_forever()

if __name__ == "__main__":
    run()
