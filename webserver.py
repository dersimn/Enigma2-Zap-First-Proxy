#!/usr/bin/env python2
from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
import urlparse
import requests
import urllib

# Bouquet reference to fetch when no ?ref is given
BOUQUET_REF = "1:7:1:0:0:0:0:0:0:0:FROM BOUQUET \"userbouquet.favourites.tv\" ORDER BY bouquet"

class ZapHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse.urlparse(self.path)
        params = urlparse.parse_qs(parsed.query)
        ref = params.get("ref", [None])[0]

        # --- get box IP from Host header of the request ---
        host_header = self.headers.get("Host")  # e.g. "10.8.1.10:8042"
        if not host_header:
            self.send_response(400)
            self.end_headers()
            self.wfile.write("Missing Host header")
            return
        box_ip = host_header.split(":")[0]

        if not ref:
            # No ref -> serve rewritten bouquet M3U
            bRef_q = urllib.quote(BOUQUET_REF, safe="")
            m3u_url = "http://%s/web/services.m3u?bRef=%s" % (box_ip, bRef_q)
            try:
                r = requests.get(m3u_url, timeout=5)
                if r.status_code != 200:
                    self.send_response(502)
                    self.end_headers()
                    self.wfile.write("Bouquet fetch failed: HTTP %d" % r.status_code)
                    return
            except Exception as e:
                self.send_response(502)
                self.end_headers()
                self.wfile.write("Bouquet fetch failed: %s" % e)
                return

            # Replace all occurrences of 8001 links with our proxy links
            old_prefix = "http://%s:8001/" % box_ip
            new_prefix = "http://%s:8042/?ref=" % box_ip
            content = r.text.replace(old_prefix, new_prefix)

            self.send_response(200)
            self.send_header("Content-Type", "application/text")
            self.send_header("Content-Disposition", "attachment; filename=\"sat.m3u\"")
            self.end_headers()
            self.wfile.write(content.encode("utf-8"))
            return

        # 1) Zap first (blocking until Enigma2 responds)
        sref_q = urllib.quote(ref, safe="")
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
