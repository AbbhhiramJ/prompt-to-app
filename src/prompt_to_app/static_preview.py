"""Trusted static preview server: never execute a command supplied by a model."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread


class StaticHandler(SimpleHTTPRequestHandler):
    def list_directory(self, path):
        self.send_error(403)
        return None

    def translate_path(self, path):
        # The generated directory is checked for symlinks before serving.
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-src 'none'; base-uri 'none'; form-action 'self'")
        super().end_headers()


class StaticPreview:
    def __init__(self, root: Path, port: int):
        root = root.resolve()
        if any(p.is_symlink() for p in root.rglob("*")):
            raise ValueError("Preview directory contains a symbolic link")
        self.server = ThreadingHTTPServer(("127.0.0.1", port), partial(StaticHandler, directory=str(root)))
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
