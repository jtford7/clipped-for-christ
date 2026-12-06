#!/usr/bin/env python3
"""Render a preaching clip in the S1 "Sermon cinematic, Midnight Gold" preset.

Usage: python3 scripts/render-sermon-cinematic.py edit-specs/sermon-cinematic/<slug>.json

Spec fields:
  slug, source (path to the full sermon video), start, end (seconds in the source),
  hook (list of 1-2 lines), captions (list of {start, end, rows: [[text, "lead"|"key"|"rest"], ...]}, times relative to the clip start).
Optional: crop_track ([[t, center_x_px], ...]); otherwise the pastor's face is tracked automatically.

Writes exports/sermon-cinematic/<slug>.mp4. Work files go to work/sermon-cinematic/<slug>/.
It overwrites only its own output and work files for that slug. No music is mixed in (none approved yet).
"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
GUIDE = json.load(open(ROOT / "styles/style-guide.json"))
STYLE = GUIDE["style_presets"]["sermon_cinematic"]
# 2026-12-04: hook and frame top move down by top_shift (TikTok's top bar); the frame bottom, captions
# and progress bar stay where they were, so the frame gets shorter by the same amount.
TOP_SHIFT = GUIDE.get("top_shift", {}).get("px", 0)
BASK = "/System/Library/Fonts/Supplemental/Baskerville.ttc"
FACES = {"reg": 0, "bold": 1, "it": 2, "semi": 4}
W, H = 1080, 1920
FX0, FY0, FX1, FY1 = STYLE["frame"]["box_px"]
FY0 += TOP_SHIFT
FW, FH = FX1 - FX0, FY1 - FY0
CREAM = (244, 236, 220)
GOLD = (233, 185, 92)
SWIFT = ROOT / "scripts/detect-people.swift"


def font(size, face):
    return ImageFont.truetype(BASK, size, index=FACES[face])


def fit(d, text, face, size, maxw):
    while size > 30 and d.textlength(text, font=font(size, face)) > maxw:
        size -= 4
    return font(size, face)


def draw_center(d, y, text, f, fill, stroke=2):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def make_static(work, hook):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = STYLE["hook"]["top_y"] + TOP_SHIFT
    for line in hook:
        draw_center(d, y, line, font(STYLE["hook"]["size_px"], "semi"), CREAM, stroke=0)
        y += 62
    img.save(work / "hook.png")
    # Opaque page-colour corners laid over the video (avoids alpha-range problems with a luma mask).
    corners = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
    cd = ImageDraw.Draw(corners)
    # soft dark fade over the bottom 40% so captions stay readable over stage lights
    fade_top = int(FH * 0.6)
    for y in range(fade_top, FH):
        a = int(190 * ((y - fade_top) / (FH - fade_top)) ** 1.3)
        cd.line([(0, y), (FW, y)], fill=(4, 6, 12, a))
    outside = Image.new("L", (FW, FH), 255)
    ImageDraw.Draw(outside).rounded_rectangle((0, 0, FW - 1, FH - 1), STYLE["frame"]["corner_radius_px"], fill=0)
    corners.paste((6, 8, 14, 255), mask=outside)
    corners.save(work / "corners.png")


def make_caption(path, cap):
    """Stacked caption: small italic lead-in, large gold key word, then the rest. Sits in the lower part of the frame."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    roles = {"lead": ("it", 50, CREAM), "key": ("bold", 116, GOLD), "rest": ("semi", 64, CREAM)}
    rows = []
    for text, role in cap["rows"]:
        face, size, color = roles[role]
        rows.append((text, fit(d, text, face, size, 920), color))
    heights = [int(r[1].size * 1.04) for r in rows]
    y = FY1 - 70 - sum(heights)  # bottom-anchored inside the frame, below the face
    for (text, f, color), h in zip(rows, heights):
        draw_center(d, y, text, f, color, stroke=3)
        y += h
    img.save(path)


def track_speaker(work, src, start, dur, step=0.5):
    """Horizontal centre of the speaker every `step` s: the largest face, else the largest standing person."""
    frames = []
    t = 0.0
    while t < dur:
        p = work / f"track-{int(round(t * 100)):06d}.jpg"
        if not p.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start + t), "-i", src, "-frames:v", "1", "-vf", "scale=960:-2", str(p)], check=True)
        frames.append((round(t, 2), p))
        t += step
    out = subprocess.run(["swift", str(SWIFT)] + [str(p) for _, p in frames], capture_output=True, text=True, check=True).stdout
    found = {}
    for line in out.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        boxes = o.get("faces") or o.get("people") or []
        if boxes:
            b = max(boxes, key=lambda b: b["w"] * b["h"])
            found[o["path"]] = (b["x"] + b["w"] / 2) * 1920
    raw, last = [], 960.0
    for t, p in frames:
        last = found.get(str(p), last)
        raw.append([t, last])
    # median of 3 removes single bad detections; a 50 px dead band stops jitter
    sm = []
    for i in range(len(raw)):
        xs = sorted(raw[j][1] for j in range(max(0, i - 1), min(len(raw), i + 2)))
        x = xs[len(xs) // 2]
        if sm and abs(x - sm[-1][1]) < 50:
            x = sm[-1][1]
        sm.append([raw[i][0], round(x)])
    return sm


def write_crop_cmds(path, track, cw, dur, fps=30):
    """sendcmd file that sets the crop x every frame, interpolated between track points (moves capped at 12 px/frame)."""
    maxx = 1920 - cw
    pts = [(t, min(max(cx - cw / 2, 0), maxx)) for t, cx in track]
    lines, x, j = [], pts[0][1], 0
    n = int(dur * fps) + 1
    for k in range(n):
        t = k / fps
        while j + 1 < len(pts) and pts[j + 1][0] <= t:
            j += 1
        if j + 1 < len(pts):
            (t0, x0), (t1, x1) = pts[j], pts[j + 1]
            target = x0 + (x1 - x0) * (t - t0) / (t1 - t0)
        else:
            target = pts[-1][1]
        x += max(-12, min(12, target - x))
        lines.append(f"{t:.4f} crop x {x:.0f};")
    path.write_text("\n".join(lines) + "\n")
    return pts[0][1]


def main(spec_path):
    spec = json.load(open(spec_path))
    slug = spec["slug"]
    work = ROOT / "work/sermon-cinematic" / slug
    work.mkdir(parents=True, exist_ok=True)
    out_dir = ROOT / "exports/sermon-cinematic"
    out_dir.mkdir(parents=True, exist_ok=True)
    start, end = spec["start"], spec["end"]
    dur = round(end - start, 3)

    make_static(work, spec["hook"])
    caps = spec["captions"]
    for i, c in enumerate(caps):
        make_caption(work / f"cap-{i:03d}.png", c)

    cw = round(1080 * FW / FH)
    track = spec.get("crop_track") or track_speaker(work, spec["source"], start, dur)
    (work / "crop-track.json").write_text(json.dumps(track))
    cmds = work / "crop.cmd"
    x0 = write_crop_cmds(cmds, track, cw, dur)

    g = STYLE["frame"]["grade"]
    inputs = ["-ss", str(start), "-t", str(dur), "-i", spec["source"], "-i", str(work / "corners.png"), "-i", str(work / "hook.png")]
    for i in range(len(caps)):
        inputs += ["-i", str(work / f"cap-{i:03d}.png")]
    tint = g["tint"].lstrip("#")
    fc = [
        f"[0:v]fps=30,sendcmd=f='{cmds}',crop={cw}:1080:{x0:.0f}:0,scale={FW}:{FH},setsar=1,"
        f"eq=saturation={g['saturation']}:contrast={g['contrast']}:brightness={g.get('brightness', 0)}:gamma={g.get('gamma', 1)},format=rgb24[v0]",
        f"color=c=0x{tint}:s={FW}x{FH}:r=30:d={dur},format=rgb24[tn]",
        # blend normal: result = top*opacity + bottom*(1-opacity), so the tint goes on top
        f"[tn][v0]blend=all_mode=normal:all_opacity={g['tint_mix']},vignette=angle={g.get('vignette_angle', 'PI/5')}[v1]",
        "[v1][1:v]overlay=0:0[v2]",
        f"color=c=0x06080E:s={W}x{H}:r=30:d={dur}[bg]",
        f"[bg][v2]overlay={FX0}:{FY0}[b0]",
        "[b0][2:v]overlay=0:0[c0]",
    ]
    last = "c0"
    for i, c in enumerate(caps):
        fc.append(f"[{last}][{i + 3}:v]overlay=0:0:enable='between(t,{c['start']},{c['end']})'[c{i + 1}]")
        last = f"c{i + 1}"
    by = FY1 + 26
    bx0, bw = FX0 + 30, FW - 60
    # Progress bar: grey track, then a gold strip that slides in from the left; the part of the
    # strip left of the track is painted over with the page colour.
    fc.append(f"color=c=0xE9B95C:s={bw}x6:r=30:d={dur}[gold]")
    fc.append(f"[{last}]drawbox=x={bx0}:y={by}:w={bw}:h=6:color=0x3C3C42:t=fill[trk]")
    fc.append(f"[trk][gold]overlay=x='{bx0}-{bw}+{bw}*t/{dur}':y={by}[pg]")
    fc.append(f"[pg]drawbox=x=0:y={by}:w={bx0}:h=6:color=0x06080E:t=fill,format=yuv420p[vout]")
    fade_out = max(0, dur - 0.04)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs + [
        "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "0:a",
        "-af", f"afade=t=in:d=0.01,afade=t=out:st={fade_out}:d=0.04",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-t", str(dur), str(out_dir / f"{slug}.mp4")]
    subprocess.run(cmd, check=True)
    print(out_dir / f"{slug}.mp4")


if __name__ == "__main__":
    main(sys.argv[1])
