#!/usr/bin/env python3
"""Local review page for Jacob's listening gate.

    python3 scripts/review-server.py        → http://127.0.0.1:8765

Serves review/index.html, the clips listed in review/queue.json, and records
each Approve / Re-cut as a new line of review/decisions.json (append-only log;
nothing is ever overwritten). Listens on 127.0.0.1 only.

A decision is tied to the exact export it was made on (file size + modified
time). If a clip is re-rendered, it shows up as pending again.
"""
import json, mimetypes, os, re, sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEW = os.path.join(ROOT, "review")
QUEUE = os.path.join(REVIEW, "queue.json")
DECISIONS = os.path.join(REVIEW, "decisions.json")
PORT = int(os.environ.get("PORT", "8765"))


def publish_status():
    """Copy the listening-queue status to Command Center in Drive. Never fails the request."""
    try:
        import subprocess
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "publish-c4c-status.py")], check=False, timeout=30)
    except Exception as e:
        print(f"(could not publish C4C status: {e})")


def fingerprint(path):
    st = os.stat(path)
    return f"{st.st_size}-{int(st.st_mtime)}"


def load_decisions():
    if not os.path.exists(DECISIONS):
        return []
    return json.load(open(DECISIONS))


def queue_with_state():
    q = json.load(open(QUEUE)) if os.path.exists(QUEUE) else {"clips": []}
    latest = {}
    for d in load_decisions():
        latest[(d["clipId"], d["fingerprint"])] = d
    clips = []
    for c in q["clips"]:
        path = os.path.join(ROOT, c["file"])
        c = dict(c)
        if not os.path.exists(path):
            c["state"], c["decision"] = "missing", None
        else:
            fp = fingerprint(path)
            d = latest.get((c["id"], fp))
            c["fingerprint"] = fp
            c["decision"] = d
            c["state"] = d["decision"] if d else "pending"
        clips.append(c)
    return {"clips": clips}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path in ("/", "/index.html"):
            return self.send_file(os.path.join(REVIEW, "index.html"))
        if path == "/api/queue":
            return self.send_json(queue_with_state())
        if path.startswith("/media/"):
            # only files listed in the queue can be served
            rel = path[len("/media/"):]
            q = json.load(open(QUEUE)) if os.path.exists(QUEUE) else {"clips": []}
            if rel not in {c["file"] for c in q["clips"]}:
                return self.send_error(404)
            return self.send_file(os.path.join(ROOT, rel))
        self.send_error(404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/decision":
            return self.send_error(404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        except Exception:
            return self.send_json({"error": "bad json"}, 400)
        if body.get("decision") not in ("approved", "recut"):
            return self.send_json({"error": "decision must be approved or recut"}, 400)
        q = queue_with_state()
        clip = next((c for c in q["clips"] if c["id"] == body.get("clipId")), None)
        if not clip or clip["state"] == "missing":
            return self.send_json({"error": "unknown clip"}, 404)
        rec = {
            "clipId": clip["id"],
            "decision": body["decision"],
            "note": (body.get("note") or "").strip(),
            "listenedToEnd": bool(body.get("listenedToEnd")),
            "file": clip["file"],
            "fingerprint": clip["fingerprint"],
            "series": clip.get("series"),
            "part": clip.get("part"),
            "decidedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        log = load_decisions()
        log.append(rec)
        tmp = DECISIONS + ".tmp"
        json.dump(log, open(tmp, "w"), indent=2, ensure_ascii=False)
        os.replace(tmp, DECISIONS)
        publish_status()
        return self.send_json(rec)

    def send_file(self, full):
        if not os.path.isfile(full):
            return self.send_error(404)
        size = os.path.getsize(full)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)", rng or "")
        if m:
            if m.group(1):
                start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
            elif m.group(2):  # suffix range
                start = max(0, size - int(m.group(2)))
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        length = end - start + 1
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store" if full.endswith(".html") else "max-age=60")
        self.end_headers()
        try:
            with open(full, "rb") as f:
                f.seek(start)
                while length > 0:
                    chunk = f.read(min(1 << 20, length))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    length -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Review page: http://127.0.0.1:{PORT}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
