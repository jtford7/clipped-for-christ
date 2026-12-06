#!/usr/bin/env python3
"""Render an S2 "Storybook cutaway" sermon clip (style variation, Jacob 2026-12-03).

Usage: python3 scripts/render-storybook.py edit-specs/animated-scripture/SLUG.json

The look: the sermon fills the 9:16 frame (speaker tracked), and hard cuts go to hand-built 2D cartoon
shots (scripts/cartoon_shots.py) while the preacher tells the Bible story. The sermon audio never stops or
gets cut for an animation. Persistent serif hook at the top, phrase captions with gold key words, thin gold
progress bar. No Jesus depicted, ever: only symbols.

Spec: slug, source (media file), source_offset (media starts this many seconds into the upload), transcript
(json3, upload seconds), ranges [[in, out], ...] (upload seconds), hook [line, ...], panels (render-v2 syntax:
"|" line break, *word* gold key word, "shown^heard"), shots [[name, in, out], ...] (upload seconds).

Writes exports/animated-scripture/SLUG.mp4 (+ 3 review frames) and work/animated-scripture/SLUG/.
It overwrites only its own outputs. Never touches the tracker, the review queue, Buffer or Postiz.
"""
import importlib.util, json, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
W, H = 1080, 1920
BASK = '/System/Library/Fonts/Supplemental/Baskerville.ttc'
AVENIR = '/System/Library/Fonts/Avenir Next.ttc'
CREAM, GOLD = (255, 246, 230), (245, 192, 74)
CAP_Y = 1400  # centre of the caption block
# 2026-12-04: hook, progress bar and sermon footage move down by top_shift (TikTok's top bar). Captions stay.
TOP_SHIFT = json.loads((Path(__file__).resolve().parents[1] / 'styles/style-guide.json').read_text()).get('top_shift', {}).get('px', 0)


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / file)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


rv2 = load('rv2', 'render-v2.py')
s1 = load('s1', 'render-sermon-cinematic.py')


def out_time(t, ranges, end=False):
    if end:
        return rv2.to_out(t - 0.02, ranges) + 0.02
    return rv2.to_out(t, ranges)


def draw_text(d, x, y, s, f, fill, stroke):
    d.text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def make_hook(path, lines):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    band = 560 + TOP_SHIFT
    for y in range(0, band):  # soft dark band behind the hook
        a = int(170 * (1 - y / band) ** 1.6)
        d.line([(0, y), (W, y)], fill=(6, 6, 12, a))
    size = 78
    f = ImageFont.truetype(BASK, size, index=1)
    while max(d.textlength(l, font=f) for l in lines) > 940:
        size -= 4
        f = ImageFont.truetype(BASK, size, index=1)
    y = 214 + TOP_SHIFT
    for l in lines:
        draw_text(d, (W - d.textlength(l, font=f)) / 2, y, l, f, CREAM, 4)
        y += int(size * 1.18)
    d.rounded_rectangle([60, 160 + TOP_SHIFT, 1020, 168 + TOP_SHIFT], 4, fill=(255, 255, 255, 70))  # progress track
    img.save(path)


def make_caption(path, lines):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    size = 62
    f = ImageFont.truetype(AVENIR, size, index=0)

    def width(row, f):
        return d.textlength(' '.join(w['text'] for w in row), font=f)
    while max(width(r, f) for r in lines) > 980:
        size -= 4
        f = ImageFont.truetype(AVENIR, size, index=0)
    lh = int(size * 1.2)
    y = CAP_Y - lh * len(lines) / 2
    for row in lines:
        x = (W - width(row, f)) / 2
        for w in row:
            draw_text(d, x, y, w['text'], f, GOLD if w['key'] else CREAM, 7)
            x += d.textlength(w['text'] + ' ', font=f)
        y += lh
    img.save(path)


def render_shot(args):
    name, dur, out = args
    import cartoon_shots
    if not Path(out).exists():
        cartoon_shots.render(name, dur, out)
    return out


def write_crop(path, track, cw, dur, fps=30):
    """Like render-sermon-cinematic's crop track, but a big jump in the speaker's position (a camera cut)
    moves the crop at once instead of sliding 12 px a frame across the cut."""
    maxx = 1920 - cw
    pts = [(t, min(max(cx - cw / 2, 0), maxx)) for t, cx in track]
    lines, x, j = [], pts[0][1], 0
    for k in range(int(dur * fps) + 1):
        t = k / fps
        while j + 1 < len(pts) and pts[j + 1][0] <= t:
            j += 1
        target = pts[j][1]
        if j + 1 < len(pts) and abs(pts[j + 1][1] - pts[j][1]) < 200:
            (t0, x0), (t1, x1) = pts[j], pts[j + 1]
            target = x0 + (x1 - x0) * (t - t0) / (t1 - t0)
        x = target if abs(target - x) > 200 else x + max(-12, min(12, target - x))
        lines.append(f"{t:.4f} crop x {x:.0f};")
    path.write_text("\n".join(lines) + "\n")
    return pts[0][1]


def sermon_segment(spec, a, b, work, i):
    """One kept range, cropped 9:16 on the speaker, 30 fps, with 15 ms audio fades so the cuts don't click."""
    out = work / f'seg-{i:02d}.mov'
    if out.exists():
        return out
    off = spec.get('source_offset', 0)
    start, dur = a - off, round(b - a, 3)
    tw = work / f'track-{i:02d}'
    tw.mkdir(exist_ok=True)
    track = s1.track_speaker(tw, spec['source'], start, dur)
    cw = 608
    cmds = work / f'crop-{i:02d}.cmd'
    x0 = write_crop(cmds, track, cw, dur)
    vf = (f"scale=1920:1080,fps=30,sendcmd=f='{cmds}',crop={cw}:1080:{x0:.0f}:0,scale={W}:{H}:flags=lanczos,crop={W}:{H - 140 - TOP_SHIFT}:0:0,pad={W}:{H}:0:{140 + TOP_SHIFT}:color=0x06060C,setsar=1,"
          f"eq=saturation=0.92:contrast=1.05,unsharp=5:5:0.6,vignette=angle=PI/6")
    af = f"afade=t=in:d=0.015,afade=t=out:st={max(0, dur - 0.015)}:d=0.015"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(dur), '-i', spec['source'],
                    '-vf', vf, '-af', af, '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-c:a', 'pcm_s16le',
                    '-ar', '48000', str(out)], check=True)
    return out


def detect_wide(base, work, thresh=0.09):
    """Spans (output seconds) where the camera is on a wide stage shot (largest face under 9% of frame height).
    Those spans switch to the stacked layout: the full 16:9 shot over a blurred fill. Edges snap to camera cuts."""
    cache = work / 'wide-spans.json'
    if cache.exists():
        return json.loads(cache.read_text())
    fdir = work / 'wide-4fps'
    fdir.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(base), '-vf', 'fps=4,scale=270:480', str(fdir / 'f-%05d.jpg')], check=True)
    frames = sorted(fdir.glob('f-*.jpg'))
    out = subprocess.run(['swift', str(ROOT / 'scripts/detect-people.swift')] + [str(f) for f in frames],
                         capture_output=True, text=True).stdout
    h = {}
    for line in out.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        h[o['path']] = max([b['h'] for b in o.get('faces', [])], default=0)
    wide = [(int(Path(f).stem[2:]) - 1) / 4 for f in map(str, frames) if h.get(f, 1) < thresh]
    spans = []
    for t in wide:
        if spans and t - spans[-1][1] <= 1.0:
            spans[-1][1] = t
        else:
            spans.append([t, t])
    spans = [[a, b + 0.25] for a, b in spans if b - a >= 0.5]
    info = subprocess.run(['ffmpeg', '-v', 'info', '-i', str(base), '-vf', "select='gt(scene,0.12)',showinfo", '-f', 'null', '-'],
                          capture_output=True, text=True).stderr
    cuts = [float(x) for x in __import__('re').findall(r'pts_time:([0-9.]+)', info)]

    def snap(t):
        near = [c for c in cuts if abs(c - t) <= 0.6]
        return min(near, key=lambda c: abs(c - t)) if near else t
    spans = [[round(snap(a), 3), round(snap(b), 3)] for a, b in spans]
    cache.write_text(json.dumps(spans))
    return spans


def stacked_segment(spec, a, b, work, i):
    out = work / f'stk-{i:02d}.mov'
    if out.exists():
        return out
    off = spec.get('source_offset', 0)
    vf = (f"[0:v]scale=1920:1080,fps=30,split[x][y];[x]scale=-2:{H},crop={W}:{H},boxblur=40:2,eq=brightness=-0.22:saturation=0.7[bg];"
          f"[y]scale={W}:-2,eq=saturation=0.92:contrast=1.05[fg];[bg][fg]overlay=0:{520 + TOP_SHIFT},setsar=1[v]")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a - off), '-t', str(round(b - a, 3)), '-i', spec['source'],
                    '-filter_complex', vf, '-map', '[v]', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', str(out)], check=True)
    return out


def main(spec_path):
    spec = json.load(open(spec_path))
    slug, ranges = spec['slug'], spec['ranges']
    work = ROOT / 'work/animated-scripture' / slug
    work.mkdir(parents=True, exist_ok=True)
    out_dir = ROOT / 'exports/animated-scripture'
    out_dir.mkdir(parents=True, exist_ok=True)
    total = round(sum(b - a for a, b in ranges), 3)

    # 1. cartoon shots (parallel)
    shots = []
    jobs = []
    for i, (name, a, b) in enumerate(spec['shots']):
        t0, t1 = out_time(a, ranges), out_time(b, ranges, end=True)
        p = work / f'shot-{i:02d}-{name}-{t1 - t0:.2f}.mp4'
        shots.append((t0, t1, p))
        jobs.append((name, round(t1 - t0, 3), str(p)))
    with ProcessPoolExecutor(max_workers=8) as ex:
        list(ex.map(render_shot, jobs))

    # 2. sermon base: every kept range, then concatenated
    segs = [sermon_segment(spec, a, b, work, i) for i, (a, b) in enumerate(ranges)]
    lst = work / 'segments.txt'
    lst.write_text(''.join(f"file '{s}'\n" for s in segs))
    base = work / 'base.mov'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(base)], check=True)

    # 2b. wide stage shots switch to the stacked layout
    wide = detect_wide(base, work)
    stacked = None
    if wide:
        stk = [stacked_segment(spec, a, b, work, i) for i, (a, b) in enumerate(ranges)]
        (work / 'stacked.txt').write_text(''.join(f"file '{x}'\n" for x in stk))
        stacked = work / 'stacked.mov'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(work / 'stacked.txt'), '-c', 'copy', str(stacked)], check=True)

    # 3. overlays: hook, captions
    make_hook(work / 'hook.png', spec['hook'])
    words = rv2.load_words(ROOT / spec['transcript'], ranges)
    panels = rv2.align(spec['panels'], words, ranges)
    caps = []
    for i, p in enumerate(panels):
        t0 = p[0][0]['t']
        last = p[-1][-1]['t']
        nxt = panels[i + 1][0][0]['t'] if i + 1 < len(panels) else total
        t1 = min(nxt, last + 1.6) if i + 1 < len(panels) else total
        cp = work / f'cap-{i:03d}.png'
        make_caption(cp, p)
        caps.append((round(t0, 3), round(t1, 3), cp))

    inputs = ['-i', str(base)]
    fc = ['[0:v]null[v0]']
    last, n = 'v0', 1
    if stacked:
        en = '+'.join(f'between(t,{a},{b})' for a, b in wide)
        inputs += ['-i', str(stacked)]
        fc.append(f"[{last}][{n}:v]overlay=0:0:enable='{en}'[w{n}]")
        last, n = f'w{n}', n + 1
    for t0, t1, p in shots:
        inputs += ['-i', str(p)]
        fc.append(f'[{n}:v]fps=30,setpts=PTS-STARTPTS+{t0:.3f}/TB[a{n}]')
        fc.append(f"[{last}][a{n}]overlay=0:0:eof_action=pass:enable='between(t,{t0:.3f},{t1 - 0.001:.3f})'[v{n}]")
        last, n = f'v{n}', n + 1
    inputs += ['-i', str(work / 'hook.png')]
    fc.append(f'[{last}][{n}:v]overlay=0:0[h]')
    last, n = 'h', n + 1
    for i, (t0, t1, p) in enumerate(caps):
        inputs += ['-i', str(p)]
        fc.append(f"[{last}][{n}:v]overlay=0:0:enable='gte(t,{t0})*lt(t,{t1})'[c{i}]")
        last, n = f'c{i}', n + 1
    fc.append(f"color=c=0xF5C04A:s=960x8:r=30:d={total},format=rgba,geq=r=245:g=192:b=74:a='if(lt(X,960*T/{total}),255,0)'[bar]")
    fc.append(f"[{last}][bar]overlay=60:{160 + TOP_SHIFT},format=yuv420p[vout]")
    out = out_dir / f'{slug}.mp4'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y'] + inputs + [
        '-filter_complex', ';'.join(fc), '-map', '[vout]', '-map', '0:a', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-c:a', 'aac', '-b:a', '192k',
        '-movflags', '+faststart', '-t', str(total), str(out)], check=True)
    for k, frac in enumerate((0.15, 0.5, 0.85)):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(total * frac), '-i', str(out), '-frames:v', '1',
                        str(out_dir / f'{slug}-frame{k}.jpg')], check=True)
    (work / 'timeline.json').write_text(json.dumps({'total': total, 'wide': wide, 'shots': [(a, b, Path(p).name) for a, b, p in shots],
                                                    'captions': [(a, b) for a, b, _ in caps]}, indent=1))
    print(out, total)


if __name__ == '__main__':
    main(sys.argv[1])
