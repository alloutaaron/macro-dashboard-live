#!/usr/bin/env python3
"""Serve the dashboard locally with a working Refresh button.

    python3 market/serve.py            then open http://localhost:8765

A published Artifact is a snapshot: the claude.ai sandbox blocks outbound
network calls, so a page there can never pull new data. Served from here the
Refresh button POSTs to /refresh, which runs fetch.py and build_dashboard.py on
this machine and reloads. That is the only place live refresh can work.
"""
import http.server, socketserver, subprocess, sys, os, threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8765"))
lock = threading.Lock()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(HERE), **kw)

    def end_headers(self):
        # dashboard.html is rewritten in place by /refresh, so a cached copy is
        # indistinguishable from a refresh that did nothing — which is exactly
        # what "I pressed refresh and the data is the same" looks like.
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def guess_type(self, path):
        # SimpleHTTPRequestHandler sends "text/html" with no charset, and a
        # browser then guesses — usually Windows-1252, which turns every em dash
        # into "â€”" and every middot into "Â·". The header wins over the
        # page's own meta tag, so it has to be right here too.
        t = super().guess_type(path)
        if t in ("text/html", "text/plain", "text/css", "application/javascript",
                 "text/javascript", "application/json"):
            return t + "; charset=utf-8"
        return t

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.path = "/dashboard.html"
        return super().do_GET()

    def do_POST(self):
        if self.path != "/refresh":
            self.send_error(404); return
        if not lock.acquire(blocking=False):
            self.send_error(409, "refresh already running"); return
        try:
            env = dict(os.environ)
            import certifi
            env["SSL_CERT_FILE"] = env["REQUESTS_CA_BUNDLE"] = certifi.where()
            print("\n--- refresh: fetching ---", flush=True)
            r1 = subprocess.run([sys.executable, str(HERE / "fetch.py")],
                                capture_output=True, text=True, env=env, timeout=600)
            sys.stdout.write(r1.stdout[-2000:])
            if r1.returncode != 0:
                sys.stderr.write(r1.stderr[-2000:])
                self.send_error(500, "fetch failed"); return
            r2 = subprocess.run([sys.executable, str(HERE / "build_dashboard.py")],
                                capture_output=True, text=True, env=env, timeout=180)
            sys.stdout.write(r2.stdout[-500:])
            if r2.returncode != 0:
                sys.stderr.write(r2.stderr[-2000:])
                self.send_error(500, "build failed"); return
            body = b"ok"
            try:
                import json as _json
                pj = _json.loads((HERE / "data" / "panel.json").read_text())
                body = pj["dates"][-1].encode()
            except Exception:
                pass
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            print("--- refresh: done ---", flush=True)
        except subprocess.TimeoutExpired:
            self.send_error(504, "refresh timed out")
        finally:
            lock.release()

    def log_message(self, fmt, *args):
        if "POST" in (args[0] if args else ""):
            super().log_message(fmt, *args)


class Reusable(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    if not (HERE / "dashboard.html").exists():
        print("dashboard.html missing — run fetch.py and build_dashboard.py first")
        sys.exit(1)
    with Reusable(("127.0.0.1", PORT), Handler) as httpd:
        print(f"Macro Monitor -> http://localhost:{PORT}   (ctrl-C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")
