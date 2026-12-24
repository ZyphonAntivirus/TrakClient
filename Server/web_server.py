from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


SERVER_DIR = Path(__file__).resolve().parent
PUBLIC_JSON_FILES = {"Prices.json"}


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/":
            self._send_file(SERVER_DIR / "dashboard.html", "text/html; charset=utf-8")
        elif path.lstrip("/") in PUBLIC_JSON_FILES and path.count("/") == 1:
            filename = path.lstrip("/")
            self._send_file(SERVER_DIR / filename, "application/json; charset=utf-8")
        else:
            self.send_error(404, "Not found")

    def _send_file(self, file_path: Path, content_type: str) -> None:
        try:
            content = file_path.read_bytes()
        except OSError:
            self.send_error(500, "Unable to read requested file")
            return

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        print("%s - %s" % (self.address_string(), format % args))


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the local server dashboard.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), DashboardHandler)
    print("Dashboard available at http://%s:%d/" % (args.host, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
