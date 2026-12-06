#!/usr/bin/env python3
"""Add clips awaiting Jacob's listening pass to review/queue.json.

Reads buffer-posting-tracker.json (read-only, never writes it) and adds every
clip that is not yet sent on TikTok/Instagram. Existing queue entries are kept
as they are; new clips are appended. Safe to run repeatedly.

New clips from future batches can be added with:
    python3 scripts/build-review-queue.py --add path/to/clip.mp4 --title "HOOK" \
        --description "..." [--series why-the-cross --part 1 --parts 3]
"""
import argparse, json, os, shutil, subprocess, sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(ROOT, "review", "queue.json")
TRACKER = os.path.join(ROOT, "buffer-posting-tracker.json")


def rel(p):
    return os.path.relpath(p, ROOT)


def probe_duration(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "csv=p=0", path], capture_output=True, text=True, timeout=30)
        return round(float(out.stdout.strip()), 2)
    except Exception:
        return None


def find_export(filename):
    for d, _, files in os.walk(os.path.join(ROOT, "exports")):
        if filename in files:
            return os.path.join(d, filename)
    return None


def load_queue():
    if os.path.exists(QUEUE):
        return json.load(open(QUEUE))
    return {"note": "Clips awaiting Jacob's listening pass. Decisions live in review/decisions.json.", "clips": []}


def save_queue(q):
    if os.path.exists(QUEUE):
        stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
        bdir = os.path.join(ROOT, "backups", "review-queue")
        os.makedirs(bdir, exist_ok=True)
        shutil.copy2(QUEUE, os.path.join(bdir, f"queue-{stamp}.json"))
    tmp = QUEUE + ".tmp"
    json.dump(q, open(tmp, "w"), indent=2, ensure_ascii=False)
    os.replace(tmp, QUEUE)


def from_tracker(q):
    known = {c["id"] for c in q["clips"]}
    tracker = json.load(open(TRACKER))
    added = 0
    for c in tracker["clips"]:
        cid = c["clipId"]
        if cid in known or cid == "Untitled Video":
            continue
        plats = {k: v for k, v in c.get("platforms", {}).items() if k in ("tiktok", "instagram")}
        statuses = {v.get("status") for v in plats.values()}
        if not statuses or statuses <= {"sent"}:
            continue  # already posted everywhere live
        path = (c.get("export") or {}).get("localFile") or find_export(c.get("file", ""))
        if not path or not os.path.exists(path):
            path = find_export(c.get("file", ""))
        if not path:
            print(f"skip {cid}: export file not found", file=sys.stderr)
            continue
        due = sorted(v.get("dueAt") for v in plats.values() if v.get("status") == "scheduled" and v.get("dueAt"))
        desc = next((v.get("description") for v in plats.values() if v.get("description")), "")
        q["clips"].append({
            "id": cid,
            "file": rel(path),
            "title": c.get("clipTitle") or cid.replace("-", " ").upper(),
            "description": desc,
            "source": (c.get("creator") or {}).get("sourceChannel"),
            "sourceUrl": (c.get("source") or {}).get("timestampLink") or (c.get("source") or {}).get("url"),
            "durationSeconds": (c.get("export") or {}).get("durationSeconds") or probe_duration(path),
            "bufferStatus": {k: v.get("status") for k, v in plats.items()},
            "scheduledFor": due[0] if due else None,
            "series": None, "part": None, "parts": None,
            "addedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "origin": "tracker",
        })
        added += 1
    return added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", help="path to a new export to queue")
    ap.add_argument("--id"); ap.add_argument("--title"); ap.add_argument("--description", default="")
    ap.add_argument("--source"); ap.add_argument("--source-url")
    ap.add_argument("--series"); ap.add_argument("--part", type=int); ap.add_argument("--parts", type=int)
    a = ap.parse_args()
    q = load_queue()
    if a.add:
        path = os.path.abspath(a.add)
        if not path.startswith(ROOT + os.sep) or not os.path.exists(path):
            sys.exit("export must exist inside the project folder")
        cid = a.id or os.path.splitext(os.path.basename(path))[0]
        q["clips"] = [c for c in q["clips"] if c["id"] != cid]  # a re-cut replaces its old entry
        q["clips"].append({
            "id": cid, "file": rel(path), "title": a.title or cid.replace("-", " ").upper(),
            "description": a.description, "source": a.source, "sourceUrl": a.source_url,
            "durationSeconds": probe_duration(path), "bufferStatus": {}, "scheduledFor": None,
            "series": a.series, "part": a.part, "parts": a.parts,
            "addedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "origin": "manual",
        })
        print(f"queued {cid}")
    else:
        print(f"added {from_tracker(q)} clip(s) from the tracker")
    save_queue(q)
    try:  # keep Command Center's copy in Drive current; never fail the queue update
        import subprocess
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "publish-c4c-status.py")], check=False, timeout=30)
    except Exception as e:
        print(f"(could not publish C4C status: {e})")


if __name__ == "__main__":
    main()
