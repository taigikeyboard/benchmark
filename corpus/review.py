"""The person's pass over every sentence, in a local page.

  uv run python corpus/review.py <reviewer> [--port 8765] [--items build/review-items.json] [--out sets/c1/reviews]

Each decision is saved at once to <out>/<reviewer>.jsonl, the last line of a sentence counting; closing the
page and starting again goes on where it stopped. Only this computer can reach the page.
"""

import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import kautian
import rows

ROOT = Path(__file__).resolve().parents[1]
PAGE = Path(__file__).with_name("review.html")
PRIVATE = ("id", "control")  # what the reviewer must not see


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("reviewer")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--items", type=Path, default=ROOT / "build/review-items.json")
    p.add_argument("--out", type=Path, default=ROOT / "sets/c1/reviews")
    a = p.parse_args()
    if not a.reviewer.replace("-", "").isalnum():
        p.error("reviewer: letters, digits and hyphens only")
    items = json.loads(a.items.read_text(encoding="utf-8"))
    scripts, out = rows.Scripts(), a.out / f"{a.reviewer}.jsonl"
    kautian.pairs()

    def decisions() -> dict[int, dict]:
        lines = out.read_text(encoding="utf-8").splitlines() if out.exists() else []
        return {d["n"]: d for d in map(json.loads, lines)}

    class Handler(BaseHTTPRequestHandler):
        def reply(self, body: bytes, kind: str = "application/json", status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def local(self) -> bool:
            """Refuse requests another site's page makes through the browser."""
            host = f"127.0.0.1:{a.port}"
            return self.headers["Host"] == host and self.headers.get("Origin", f"http://{host}") == f"http://{host}"

        def do_GET(self) -> None:
            if not self.local():
                return self.reply(b"{}", status=403)
            if self.path == "/":
                return self.reply(PAGE.read_bytes(), "text/html")
            if self.path == "/items":
                shown = [{k: v for k, v in item.items() if k not in PRIVATE} for item in items]
                return self.reply(json.dumps({"items": shown, "decisions": decisions()}, ensure_ascii=False).encode())
            self.reply(b"{}", status=404)

        def do_POST(self) -> None:
            if not self.local():
                return self.reply(b"{}", status=403)
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/words":
                try:
                    words = rows.parse_words(data["text"], scripts)
                except ValueError:
                    return self.reply(json.dumps({"error": "write every word as Hanji/TL, with spaces between words"}).encode(), status=400)
                flags = rows.check({"words": words})
                return self.reply(json.dumps({"words": words, "flags": flags}, ensure_ascii=False).encode())
            if self.path == "/decide":
                out.parent.mkdir(parents=True, exist_ok=True)
                data["at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                with out.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(data, ensure_ascii=False) + "\n")
                return self.reply(b"{}")
            self.reply(b"{}", status=404)

        def log_message(self, *_) -> None:
            pass

    print(f"http://127.0.0.1:{a.port}/  ({len(items)} sentences, {len(decisions())} done) -> {out}", flush=True)
    HTTPServer(("127.0.0.1", a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
