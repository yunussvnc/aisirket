"""Loopback-only preview fixture used by the Chromium quality checks."""
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.demo import TEMPLATES, demo_csp, render_demo
from backend.site_redesign import render_site


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        kind = self.path.strip('/').removesuffix('.html')
        if kind in TEMPLATES:
            html, csp = render_demo('Örnek İşletme', 'İstanbul', kind), demo_csp()
        elif kind.startswith('site-') and kind[5:] in TEMPLATES:
            facts = {'business_names': [{'value': 'Örnek İşletme', 'source': 'listing'}],
                     'phones': [{'value': '0532 123 45 67'}], 'headings': [{'value': 'Örnek hizmet'}]}
            html, _ = render_site(facts, city='İstanbul', template=kind[5:])
            csp = "sandbox; default-src 'none'; style-src 'unsafe-inline'"
        else:
            self.send_error(404)
            return
        data = html.encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Security-Policy', csp)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_args):
        pass


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', 8765), Handler).serve_forever()
