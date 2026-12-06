#!/usr/bin/env python3
"""Render a Format v2 clip with Scripture cards and creation B-roll cutaways (originality test, 2026-12-02).

Usage: python3 scripts/render-v2-cutaways.py edit-specs/cutaway-tests/SLUG.json

The spec is a normal render-v2 spec (stacked layout only) plus:
  base_slug   the approved clip this is a variant of (for records)
  cutaways    list, each one either
                {"kind": "scripture", "from": "<panel text prefix>", "to": "<panel text prefix>",
                 "ref": "John 3:16 (KJV)", "text": "verse text"}
                {"kind": "broll", "from": ..., "to": ..., "file": "broll/creation/<theme>/<file>.mp4"}
              "from"/"to" name caption panels by the start of their text; the cutaway runs from the first
              word of "from" to the first word of the panel after "to" (or the clip end).
The speaker's audio is never cut: cutaways only cover the video box (video_y .. video_y + box height).
Hook, captions and progress bar draw on top, exactly as render-v2.

Writes only exports/cutaway-tests/SLUG.mp4 (+ frames) and work/cutaway-tests/SLUG/. Never touches the tracker,
the review queue, Buffer or Postiz, and never overwrites exports/v2.
"""
import importlib.util, json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
spec_ = importlib.util.spec_from_file_location('rv2', ROOT / 'scripts/render-v2.py')
rv2 = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(rv2)
W, H, STYLE = rv2.W, rv2.H, rv2.STYLE
GEORGIA_B = '/System/Library/Fonts/Supplemental/Georgia Bold.ttf'
FUTURA = rv2.FUTURA
FADE = 0.25


def panel_text(p):
    return ' '.join(w['text'] for row in p for w in row)


def find_panel(panels, prefix, after=0):
    key = rv2.norm(prefix.replace(' ', ''))
    for k in range(after, len(panels)):
        if rv2.norm(panel_text(panels[k]).replace(' ', '')).startswith(key):
            return k
    raise ValueError(f'panel starting {prefix!r} not found')


def scripture_card(path, box_h, ref, text, accent):
    img = Image.new('RGBA', (W, box_h), (12, 12, 14, 255))
    d = ImageDraw.Draw(img)
    # reference chip, A1 style: dark text on the accent block
    fr = ImageFont.truetype(FUTURA, 38, index=2)
    rw = fr.getlength(ref.upper())
    d.rectangle((W / 2 - rw / 2 - 16, 54, W / 2 + rw / 2 + 16, 106), fill=accent)
    d.text((W / 2, 80), ref.upper(), font=fr, anchor='mm', fill='#111111')
    # verse text: largest size that fits the space under the chip
    for size in range(60, 30, -2):
        f = ImageFont.truetype(GEORGIA_B, size)
        words, lines, line = text.split(), [], ''
        for w in words:
            cand = (line + ' ' + w).strip()
            if line and f.getlength(cand) > 900:
                lines.append(line); line = w
            else:
                line = cand
        lines.append(line)
        lh = int(size * 1.32)
        if len(lines) * lh <= box_h - 170:
            break
    top = 130 + (box_h - 150 - len(lines) * lh) / 2
    for k, l in enumerate(lines):
        d.text((W / 2, top + k * lh + lh / 2), l, font=f, anchor='mm', fill='#FFFFFF')
    img.save(path)


def main(spec_path):
    spec = rv2.apply_top_shift(json.loads(Path(spec_path).read_text()))
    assert spec.get('layout') == 'stacked', 'cutaway test supports the stacked layout only'
    slug, preset, ranges = spec['slug'], spec['preset'], spec['ranges']
    duration = round(sum(b - a for a, b in ranges), 3)
    words = rv2.load_words(ROOT / spec['transcript'], ranges)
    panels = rv2.align(spec['panels'], words, ranges)
    work = ROOT / 'work/cutaway-tests' / slug
    work.mkdir(parents=True, exist_ok=True)
    for old in work.glob('*.png'):
        old.unlink()

    # Same overlay sequence as render-v2 (hook, captions, progress-bar track)
    events = []
    for p in panels:
        allw = [w for row in p for w in row]
        events += [(w['t'], p, w) for w in allw] if preset == 'electric_periwinkle' else [(allw[0]['t'], p, None)]
    events.sort(key=lambda e: e[0])
    events[0] = (0.0,) + events[0][1:]
    concat, bar_y = ['ffconcat version 1.0'], None
    for n, (t, p, active) in enumerate(events):
        end = events[n + 1][0] if n + 1 < len(events) else duration
        if end - t < 0.001:
            continue
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, spec['video_y']), fill='black')
        bar_y = rv2.draw_hook(d, spec, preset)
        d.rectangle((0, bar_y, W, bar_y + 8), fill=(255, 255, 255, 51))
        rv2.caption_layer(d, spec, preset, p, active)
        f = work / f'{n:04d}.png'
        img.save(f)
        concat += [f"file '{f}'", f'duration {end - t:.4f}']
    concat.append(f"file '{f}'")
    (work / 'overlays.ffconcat').write_text('\n'.join(concat) + '\n')

    c = spec.get('crop')
    box_h = int(round(W * (c['h'] if c else 1080) / (c['w'] if c else 1920) / 2) * 2)
    vy = spec['video_y']
    accent = STYLE[preset]['captions'].get('keyword_color', '#FFE14D')

    # Resolve cutaway times from caption panels
    cuts, log = [], []
    for k, cw in enumerate(spec['cutaways']):
        a = find_panel(panels, cw['from'])
        b = find_panel(panels, cw['to'], a)
        start = panels[a][0][0]['t']
        end = panels[b + 1][0][0]['t'] if b + 1 < len(panels) else duration
        if k == 0 and start < 0.5:
            start = 0.0
        d = round(end - start, 3)
        cuts.append(dict(cw, start=round(start, 3), dur=d))
        log.append(f"{cw['kind']:9s} {start:7.2f}-{end:7.2f} ({d:4.1f}s)  {cw.get('ref') or cw.get('file')}")

    inputs, filt = [], []
    off = spec.get('source_offset', 0)
    seek = max(0, ranges[0][0] - off - 3)
    for i, (a, b) in enumerate(ranges):
        sa, sb = a - off - seek, b - off - seek
        pre = f"crop={c['w']}:{c['h']}:{c['x']}:{c['y']}," if c else ''
        filt.append(f"[0:v]trim=start={sa}:end={sb},setpts=PTS-STARTPTS,{pre}scale={W}:-2,pad={W}:{H}:0:{vy}:black,setsar=1,fps=30[v{i}]")
        filt.append(f"[0:a]atrim=start={sa}:end={sb},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,"
                    f"afade=t=out:st={max(0, b - a - 0.04)}:d=0.04[a{i}]")
    filt.append(''.join(f'[v{i}][a{i}]' for i in range(len(ranges))) + f'concat=n={len(ranges)}:v=1:a=1[base][aout]')
    prev = 'base'
    for k, cw in enumerate(cuts):
        idx = 2 + k
        d = cw['dur']
        if cw['kind'] == 'scripture':
            png = work / f'card-{k}.png'
            scripture_card(png, box_h, cw['ref'], cw['text'], accent)
            inputs += ['-loop', '1', '-framerate', '30', '-t', str(d), '-i', str(png)]
            src = f'[{idx}:v]format=rgba'
        else:
            clip = ROOT / cw['file']
            cl = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(clip)],
                                      capture_output=True, text=True).stdout)
            ss = max(0.0, (cl - d) / 2)  # the middle of the clip, not its first frames
            inputs += ['-ss', f'{ss:.3f}', '-t', str(d), '-i', str(clip)]
            src = f'[{idx}:v]scale={W}:{box_h}:force_original_aspect_ratio=increase,crop={W}:{box_h},fps=30,format=rgba'
        filt.append(f"{src},fade=t=in:st=0:d={FADE}:alpha=1,fade=t=out:st={max(0, d - FADE)}:d={FADE}:alpha=1,"
                    f"setpts=PTS-STARTPTS+{cw['start']}/TB[c{k}]")
        filt.append(f"[{prev}][c{k}]overlay=0:{vy}:eof_action=pass[m{k}]")
        prev = f'm{k}'
    bar_color = STYLE[preset]['progress_bar']['color']
    filt.append(f'[{prev}][1:v]overlay=0:0:format=auto[ov]')
    filt.append(f"color=c={bar_color}:s={W}x8:r=30:d={duration}[bar]")
    filt.append(f"[ov][bar]overlay=x='-{W}+{W}*t/{duration}':y={bar_y}:shortest=1,format=yuv420p[vout]")

    out = ROOT / 'exports/cutaway-tests' / f'{slug}.mp4'
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(seek), '-i', str(ROOT / spec['source']),
                    '-f', 'concat', '-safe', '0', '-i', str(work / 'overlays.ffconcat'), *inputs,
                    '-filter_complex', ';'.join(filt), '-map', '[vout]', '-map', '[aout]', '-t', str(duration),
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '6M', '-bufsize', '12M',
                    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(out)], check=True)
    (work / 'cutaways.txt').write_text('\n'.join(log) + '\n')
    print('\n'.join(log))
    print(out, duration)


if __name__ == '__main__':
    main(sys.argv[1])
