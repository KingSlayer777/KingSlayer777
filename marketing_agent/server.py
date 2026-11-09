"""Small HTTP server: approve/reject links from the email, and video files for publishing."""
from __future__ import annotations

import html
import logging
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .notify import verify
from .pipeline import Services, handle_decision

log = logging.getLogger(__name__)
MEDIA = re.compile(r"^/media/(\d+)\.mp4$")


def make_handler(svc: Services, brands: dict):
    class Handler(BaseHTTPRequestHandler):
        def _page(self, code: int, text: str) -> None:
            body = f"<html><body style='font-family:sans-serif;padding:40px'><h2>{html.escape(text)}</h2></body></html>"
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode())

        def do_GET(self):  # noqa: N802
            url = urlparse(self.path)
            if m := MEDIA.match(url.path):
                post = svc.store.get(int(m.group(1)))
                if not post or not post["video_path"]:
                    return self._page(404, "Video not found.")
                data = open(post["video_path"], "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if url.path in ("/approve", "/reject"):
                q = parse_qs(url.query)
                try:
                    post_id = int(q.get("post", [""])[0])
                except ValueError:
                    return self._page(400, "Bad link.")
                action = url.path.strip("/")
                if not verify(svc.settings.approval_secret, post_id, action, q.get("token", [""])[0]):
                    return self._page(403, "This link is not valid.")
                post = svc.store.get(post_id)
                if not post:
                    return self._page(404, "Post not found.")
                return self._page(200, handle_decision(svc, brands[post["brand"]], post_id, action))
            if url.path == "/":
                return self._page(200, f"Marketing agent is running. {len(svc.store.by_status('pending'))} post(s) pending.")
            self._page(404, "Not found.")

        def log_message(self, fmt, *args):
            log.info("%s - %s", self.address_string(), fmt % args)

    return Handler


def serve(svc: Services, brands: dict, host: str = "0.0.0.0", port: int = 8787) -> None:
    server = ThreadingHTTPServer((host, port), make_handler(svc, brands))
    log.info("Approval server listening on http://%s:%s", host, port)
    server.serve_forever()
