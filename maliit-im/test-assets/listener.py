import http.server, sys, urllib.parse, time
class H(http.server.BaseHTTPRequestHandler):
    def _r(self):
        u = urllib.parse.urlparse(self.path)
        print("PAGE %s %r" % (u.path[1:], urllib.parse.unquote(u.query)), flush=True)
        self.send_response(204); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers()
    do_GET = do_POST = do_OPTIONS = _r
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", 8765), H).serve_forever()
