#!/usr/bin/env python2
from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
import urlparse
import requests
import urllib
import os
import sys
import datetime

# Bouquet reference to fetch when no ?ref is given (already URL-encoded!)
BOUQUET_REF = "1%3A7%3A1%3A0%3A0%3A0%3A0%3A0%3A0%3A0%3AFROM%20BOUQUET%20%22userbouquet.favourites.tv%22%20ORDER%20BY%20bouquet"

DEBUG = os.getenv("DEBUG") == "1"

def _now():
    return datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def _err(msg):
    sys.stderr.write("[%s] ERROR: %s\n" % (_now(), msg))
    sys.stderr.flush()

def _info(msg):
    if DEBUG:
        sys.stderr.write("[%s] INFO: %s\n" % (_now(), msg))
        sys.stderr.flush()

class ZapHandler(BaseHTTPRequestHandler):
    # Suppress default "10.2.1.100 - - [..] GET / .. 302 -" lines
    def log_message(self, fmt, *args):
        if DEBUG:
            # If you want to keep a compact access log under DEBUG:
            sys.stderr.write("[%s] ACCESS: %s - %s\n" % (_now(), self.client_address[0], fmt % args))
            sys.stderr.flush()
        # else: do nothing (silence)

    def do_GET(self):
        parsed = urlparse.urlparse(self.path)
        params = urlparse.parse_qs(parsed.query)
        ref = params.get("ref", [None])[0]

        # --- get box IP from Host header of the request ---
        host_header = self.headers.get("Host")  # e.g. "10.8.1.10:8042"
        if not host_header:
            _err("Missing Host header on request path=%r" % (self.path,))
            self.send_response(400)
            self.end_headers()
            self.wfile.write("Missing Host header")
            return
        box_ip = host_header.split(":")[0]

        # No ref -> fetch bouquet M3U, rewrite, return as download
        if not ref:
            m3u_url = "http://%s/web/services.m3u?bRef=%s" % (box_ip, BOUQUET_REF)
            _info("Fetching bouquet M3U from %s" % m3u_url)
            try:
                r = requests.get(m3u_url, timeout=5)
                if r.status_code != 200:
                    _err("Bouquet fetch failed: url=%s status=%d body_first_200=%r" %
                         (m3u_url, r.status_code, (r.text[:200] if r.text else "")))
                    self.send_response(502)
                    self.end_headers()
                    self.wfile.write("Bouquet fetch failed: HTTP %d" % r.status_code)
                    return
            except Exception as e:
                _err("Bouquet fetch exception: url=%s err=%r" % (m3u_url, e))
                self.send_response(502)
                self.end_headers()
                self.wfile.write("Bouquet fetch failed: %s" % e)
                return

            old_prefix = "http://%s:8001/" % box_ip
            new_prefix = "http://%s:8042/?ref=" % box_ip
            try:
                content_text = r.text
                if old_prefix not in content_text:
                    _info("No occurrences of %r found in M3U (len=%d). Still returning file." %
                          (old_prefix, len(content_text)))
                content = content_text.replace(old_prefix, new_prefix).encode("utf-8")
            except Exception as e:
                _err("Rewrite error: old_prefix=%r new_prefix=%r err=%r" % (old_prefix, new_prefix, e))
                self.send_response(500)
                self.end_headers()
                self.wfile.write("Rewrite failed: %s" % e)
                return

            self.send_response(200)
            self.send_header("Content-Type", "audio/x-mpegurl; charset=utf-8")
            self.send_header("Content-Disposition", "attachment; filename=\"sat.m3u\"")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(content)
            except Exception as e:
                _err("Write M3U to client failed: ip=%s err=%r" % (self.client_address[0], e))
            return

        # Have a service ref: zap first (blocking), then 302 redirect to TS
        sref_q = urllib.quote(ref, safe="")
        zap_url = "http://%s/web/zap?sRef=%s" % (box_ip, sref_q)
        _info("Zapping via %s (original ref=%s)" % (zap_url, ref))
        try:
            zr = requests.get(zap_url, timeout=5)
            if zr.status_code != 200:
                _err("Zap failed: url=%s status=%d body_first_200=%r" %
                     (zap_url, zr.status_code, (zr.text[:200] if zr.text else "")))
                self.send_response(502)
                self.end_headers()
                self.wfile.write("Zap failed: HTTP %d" % zr.status_code)
                return
        except Exception as e:
            _err("Zap request exception: url=%s err=%r" % (zap_url, e))
            self.send_response(502)
            self.end_headers()
            self.wfile.write("Zap request failed: %s" % e)
            return

        stream_url = "http://%s:8001/%s" % (box_ip, ref)
        _info("Redirecting client %s to %s" % (self.client_address[0], stream_url))
        self.send_response(302)
        self.send_header("Location", stream_url)
        self.end_headers()

def run(server_class=HTTPServer, handler_class=ZapHandler):
    server_address = ('', 8042)
    httpd = server_class(server_address, handler_class)
    sys.stderr.write("[%s] INFO: Starting zap proxy on port 8042...\n" % _now())
    sys.stderr.flush()
    httpd.serve_forever()

if __name__ == "__main__":
    run()
