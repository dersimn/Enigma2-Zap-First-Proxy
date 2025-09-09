#!/usr/bin/env python2
from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
import urlparse
import requests
import urllib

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

        # --- get box IP from Host header of the request ---
        host_header = self.headers.get("Host")  # e.g. "10.8.1.10:8042"
        if not host_header:
            self.send_response(400)
            self.end_headers()
            self.wfile.write("Missing Host header")
            return

        box_ip = host_header.split(":")[0]

        # 1) Zap first (blocking until Enigma2 responds)
        sref_q = urllib.quote(ref, safe="")  # URL-encode for query param
        zap_url = "http://%s/web/zap?sRef=%s" % (box_ip, sref_q)
        try:
            zr = requests.get(zap_url, timeout=5)
            if zr.status_code != 200:
                self.send_response(502)
                self.end_headers()
                self.wfile.write("Zap failed: HTTP %d" % zr.status_code)
                return
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write("Zap request failed: %s" % e)
            return

        # (Optional) quick probe: uncomment to verify stream availability
        # try:
        #     pr = requests.get("http://%s:8001/%s" % (box_ip, ref),
        #                       stream=True, timeout=3)
        #     if pr.status_code != 200:
        #         self.send_response(502)
        #         self.end_headers()
        #         self.wfile.write("Stream not ready: HTTP %d" % pr.status_code)
        #         return
        # finally:
        #     try:
        #         pr.close()
        #     except:
        #         pass

        # 2) Redirect immediately to stream URL
        stream_url = "http://%s:8001/%s" % (box_ip, ref)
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
