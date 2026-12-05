"""Local-only preview with HTTP byte ranges for reliable video seeking."""
import argparse
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class PreviewHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # Preview files are edited in place. Never mix cached JS/CSS with new HTML.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_head(self):
        # Old browser caches may still send a validator after the policy changes.
        if "If-Modified-Since" in self.headers:
            del self.headers["If-Modified-Since"]
        self.bytes_remaining = None
        requested = self.headers.get("Range")
        path = Path(self.translate_path(self.path))
        if not requested or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", requested)
        if not match or not any(match.groups()):
            return super().send_head()
        first, last = match.groups()
        start = int(first) if first else max(0, size - int(last))
        end = min(int(last), size - 1) if first and last else size - 1
        if start > end or start >= size:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        source = path.open("rb")
        source.seek(start)
        self.bytes_remaining = end - start + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(str(path)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(self.bytes_remaining))
        self.end_headers()
        return source

    def copyfile(self, source, outputfile):
        try:
            if self.bytes_remaining is None:
                return super().copyfile(source, outputfile)
            while self.bytes_remaining > 0:
                chunk = source.read(min(65536, self.bytes_remaining))
                if not chunk:
                    break
                outputfile.write(chunk)
                self.bytes_remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass  # Browsers cancel a pending range when the viewer seeks again.


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4174)
    args = parser.parse_args()
    handler = partial(PreviewHandler, directory=str(Path(__file__).parent))
    print(f"COURTSIDE preview: http://localhost:{args.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), handler).serve_forever()
