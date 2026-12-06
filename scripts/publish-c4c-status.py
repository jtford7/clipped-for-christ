#!/usr/bin/env python3
"""Publish the listening-queue status for the Command Center dashboard.

    python3 scripts/publish-c4c-status.py

Reads review/queue.json and review/decisions.json (read-only) and writes ONE
file, C4C-Status.json, into Command Center/Clipped For Christ in Jacob's
personal My Drive (synced by Google Drive for Desktop). Command Center reads it
live. It writes nothing inside this project.

review-server.py runs this after every Approve / Re-cut, and
build-review-queue.py runs it after every queue change. A failure here never
stops those scripts.
"""
import json, os
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(ROOT, "review", "queue.json")
DECISIONS = os.path.join(ROOT, "review", "decisions.json")
OUT_DIR = os.path.expanduser("~/My Drive/Command Center/Clipped For Christ")
OUT = os.path.join(OUT_DIR, "C4C-Status.json")

LABEL = {"approved": "Approved", "recut": "Re-cut"}


def fingerprint(path):
    st = os.stat(path)
    return f"{st.st_size}-{int(st.st_mtime)}"


def build():
    q = json.load(open(QUEUE)) if os.path.exists(QUEUE) else {"clips": []}
    log = json.load(open(DECISIONS)) if os.path.exists(DECISIONS) else []
    latest = {}
    for d in log:  # same rule as review-server.py: a decision counts only for the export it was made on
        latest[(d["clipId"], d["fingerprint"])] = d
    rows = []
    for c in q["clips"]:
        path = os.path.join(ROOT, c["file"])
        d = latest.get((c["id"], fingerprint(path))) if os.path.exists(path) else None
        if not os.path.exists(path):
            decision = "Export missing"
        elif d:
            decision = LABEL.get(d["decision"], d["decision"])
        else:
            decision = "Not listened yet"
        title = c.get("title") or c["id"]
        bs = c.get("bufferStatus") or {}
        rows.append({
            "id": c["id"],
            "title": title.title() if title.isupper() else title,
            "source": c.get("source") or "",
            "seconds": round(c.get("durationSeconds") or 0),
            "tiktok": bs.get("tiktok") or "",
            "instagram": bs.get("instagram") or "",
            "scheduledFor": c.get("scheduledFor") or "",
            "series": c.get("series") or "",
            "part": c.get("part") or "",
            "decision": decision,
            "decidedAt": d["decidedAt"] if d else "",
            "note": (d.get("note") or "") if d else "",
        })
    return {"updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "rows": rows}


def main():
    if not os.path.isdir(os.path.dirname(OUT_DIR)):
        raise SystemExit(f"Command Center folder not found: {os.path.dirname(OUT_DIR)}")
    os.makedirs(OUT_DIR, exist_ok=True)
    data = build()
    tmp = OUT + ".tmp"
    json.dump(data, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, OUT)
    print(f"published {len(data['rows'])} clip(s) to {OUT}")


def safe_publish():
    """For other scripts: publish, but never raise."""
    try:
        main()
    except BaseException as e:  # noqa: BLE001 - a status copy must never break review work
        print(f"(could not publish C4C status for Command Center: {e})")


if __name__ == "__main__":
    main()
