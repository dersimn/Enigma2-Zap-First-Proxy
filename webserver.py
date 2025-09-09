#!/usr/bin/env python2
from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
import urlparse
import requests
import xml.etree.ElementTree as ET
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

        # Get box IP from Host header (e.g. "10.8.1.10:8042")
        host_header = self.headers.get("Host")
        if not host_header:
            self.send_response(400)
            self.end_headers()
            self.wfile.write("Missing Host header")
            return
        box_ip = host_header.split(":")[0]

        # 1) ZAP (blocking) - OpenWebif returns XML
        # URL-encode the service ref for the query param
        sref_enc = urllib.quote(ref, safe="")  # encode everything suitable for query
        zap_url = "http://%s/web/zap?sRef=%s" % (box_ip, sref_enc)

        try:
            zr = requests.get(zap_url, timeout=5)
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write("Zap request failed: %s" % e)
            return

        if zr.status_code != 200 or not zr.content:
            self.send_response(502)
            self.end_headers()
            self.wfile.write("Zap failed: HTTP %d" % zr.status_code)
            return

        # Parse XML like:
        # <e2simplexmlresult>
        #   <e2state>True</e2state>
        #   <e2statetext>Active service is now '...'</e2statetext>
        # </e2simplexmlresult>
        ok = False
        msg = ""
        try:
            root = ET.fromstring(zr.content)
            state = root.findtext("e2state") or ""
            msg = root.findtext("e2statetext") or ""
            ok = (state.strip().lower() == "true")
        except Exception as e:
            msg = "XML parse error: %s" % e

        if not ok:
            self.send_response(502)
            self.end_headers()
            self.wfile.write("Zap not confirmed: %s" % msg)
            return

        # 2) Redirect to the TS stream immediately
        stream_url = "http://%s:8001/%s" % (box_ip, ref)  # ref in path (unencoded), as usual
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
