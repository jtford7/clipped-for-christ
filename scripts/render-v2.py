#!/usr/bin/env python3
"""Render a Format v2 clip from an edit spec (edit-specs/v2/SLUG.json).

Usage: python3 scripts/render-v2.py edit-specs/v2/SLUG.json

Format v2 (AGENTS.md "Layout"): a persistent hook for the whole clip, phrase-based
captions, a thin progress bar with no timer text, and no channel branding.
Presets come from style_presets in styles/style-guide.json:
  highlighter          A1, hard truths: black hook on a yellow block, yellow keywords
  electric_periwinkle  C1, general teaching/testimony: periwinkle hook, cyan active-word pill
  debate_red_chip      D1, apologetics/debate (added 2026-12-01): red matchup chip (spec "matchup"),
                       white condensed hook, yellow Scripture/key words, red progress bar

Writes only exports/v2/SLUG.mp4 (+ three review frames) and work/v2/SLUG/ (overlay PNGs).
Never touches the tracker, the queue or Buffer.

Spec fields
  slug, hook, preset, source, transcript (json3), ranges [[in, out], ...] in source seconds
  crop        {"w","h","x","y"} static, or crop_samples [{"t": source_s, "x"}...] with crop_w/crop_h
  layout      optional "stacked": the (optional) crop is scaled to full width and placed at video_y,
              for multi-person shots, Scripture overlays and screen shares
  source_offset  optional: the media file starts this many seconds into the original upload
              (a downloaded section). ranges and transcript stay in original-upload seconds.
  video_y     top of the video in the 1080x1920 frame (black band above holds the hook)
  caption_y   vertical centre of the caption block
  top_shift_px  optional: overrides style-guide top_shift.px for this clip. The hook and video_y move down
              by it; caption_y only moves if the stacked video would otherwise overlap the captions.
  panels      caption panels in spoken order; "|" forces a line break, *word* marks a keyword.
              Words are matched to the transcript for timing; transcript stutters may be skipped.
              "shown^heard" shows one spelling and matches the transcript's (fixes caption typos).
              "+[word]" shows a bracketed word that was not spoken (use sparingly, for clarity only).
"""
import json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1080, 1920
GUIDE = json.loads((ROOT / 'styles/style-guide.json').read_text())
STYLE = GUIDE['style_presets']
TOP_SHIFT = GUIDE.get('top_shift', {}).get('px', 0)  # 2026-12-04: hook + footage moved down for TikTok's top bar
FUTURA = '/System/Library/Fonts/Supplemental/Futura.ttc'
AVENIR = '/System/Library/Fonts/Avenir Next.ttc'
AVENIR_COND = '/System/Library/Fonts/Avenir Next Condensed.ttc'


def norm(w):
    return re.sub(r"[^a-z0-9']", '', w.lower().replace('’', "'"))


def load_words(path, ranges):
    ev = json.load(open(path))['events']
    out = []
    for e in ev:
        for s in e.get('segs', []):
            t = (e['tStartMs'] + s.get('tOffsetMs', 0)) / 1000
            if any(a - 0.05 <= t < b for a, b in ranges):
                for k, w in enumerate(s['utf8'].split()):  # some segments hold two words ("have a")
                    if norm(w):  # drop speaker-change marks (">>")
                        out.append((t + k * 0.001, w))
    out.sort()
    return out


def to_out(t, ranges):
    """Map a source time to the output timeline."""
    acc = 0
    for a, b in ranges:
        if a - 0.05 <= t < b:
            return max(0.0, acc + t - a)
        acc += b - a
    raise ValueError(f'time {t} not inside kept ranges')


def align(panels, words, ranges):
    """Give every caption word an output start time by walking the transcript in order."""
    i, timed = 0, []
    for p in panels:
        lines = []
        for line in p.split('|'):
            row = []
            for raw in line.split():
                if raw.startswith('+'):  # "+[not]": shown, not spoken; timed with the word before it
                    t = row[-1]['t'] if row else (lines[-1][-1]['t'] if lines else (timed[-1][-1][-1]['t'] if timed else 0.0))
                    row.append(dict(text=raw[1:], key=False, t=t))
                    continue
                # "shown^heard": show the first form, match the transcript's spelling (e.g. "hundred^100red")
                shown, _, heard = raw.partition('^')
                key = norm((heard or shown).strip('*'))
                for skip in range(10):
                    if i + skip < len(words) and norm(words[i + skip][1]) == key:
                        break
                else:
                    ctx = ' '.join(w for _, w in words[i:i + 8])
                    raise ValueError(f'caption word {raw!r} not found near: {ctx}')
                i += skip
                row.append(dict(text=shown.strip('*'), key=raw.startswith('*'), t=to_out(words[i][0], ranges)))
                i += 1
            lines.append(row)
        timed.append(lines)
    return timed


def font(path, size, index):
    return ImageFont.truetype(path, size, index=index)


def draw_debate_hook(draw, spec):
    """D1: red matchup chip (who is involved), then the white condensed hook, in the top band."""
    st = STYLE['debate_red_chip']
    y = 200 + spec.get('_top_shift', 0)
    chip = spec.get('matchup', '').upper()
    if chip:
        fc = font(AVENIR_COND, 40, 8)
        cw = fc.getlength(chip)
        draw.rounded_rectangle((W / 2 - cw / 2 - 22, y, W / 2 + cw / 2 + 22, y + 60), radius=12,
                               fill=st['matchup_chip']['background'])
        draw.text((W / 2, y + 31), chip, font=fc, anchor='mm', fill=st['matchup_chip']['text'])
        y += 92
    f = font(AVENIR_COND, 84, 8)
    lines = [l.upper() for l in spec['hook_lines']]
    for k, l in enumerate(lines):
        draw.text((W / 2, y + k * 90 + 42), l, font=f, anchor='mm', fill=st['hook']['color'],
                  stroke_width=5, stroke_fill='#000000')
    return y + len(lines) * 90 + 20


def draw_hook(draw, spec, preset):
    if preset == 'debate_red_chip':
        return draw_debate_hook(draw, spec)
    hook = spec['hook'].upper()
    if preset == 'highlighter':
        f, size_lines = font(FUTURA, 66, 2), []
    else:
        f = font(AVENIR, 70, 8)
    words, lines, line = hook.split(), [], ''
    for w in words:
        cand = (line + ' ' + w).strip()
        if line and f.getlength(cand) > 900:
            lines.append(line); line = w
        else:
            line = cand
    lines.append(line)
    if spec.get('hook_lines'):
        lines = [l.upper() for l in spec['hook_lines']]
    y, lh = 220 + spec.get('_top_shift', 0), 82
    for k, l in enumerate(lines):
        cy = y + k * lh
        if preset == 'highlighter':
            st = STYLE['highlighter']['hook']
            wdt = f.getlength(l)
            pv, ph = st['block_padding_px']
            draw.rectangle((W / 2 - wdt / 2 - ph, cy - pv, W / 2 + wdt / 2 + ph, cy + 70 + pv), fill=st['block_background'])
            draw.text((W / 2, cy + 35), l, font=f, anchor='mm', fill=st['color'])
        else:
            st = STYLE['electric_periwinkle']['hook']
            draw.text((W / 2, cy + 35), l, font=f, anchor='mm', fill=st['color'],
                      stroke_width=st['outline_px'] + 1, stroke_fill=st['outline_color'])
    return y + len(lines) * lh + 18  # progress bar y


def caption_layer(draw, spec, preset, lines, active_t):
    if preset == 'highlighter':
        f = font(FUTURA, 62, 2)
        st = STYLE['highlighter']['captions']
    elif preset == 'debate_red_chip':
        f = font(AVENIR, 62, 8)
        st = dict(STYLE['debate_red_chip']['captions'], keyword_color=STYLE['debate_red_chip']['captions']['scripture_color'])
    else:
        f = font(AVENIR, 62, 8)
        st = STYLE['electric_periwinkle']['captions']
    lh = 84
    top = spec['caption_y'] - len(lines) * lh / 2
    for k, row in enumerate(lines):
        text = ' '.join(w['text'] for w in row)
        x = W / 2 - f.getlength(text) / 2
        y = top + k * lh
        for n, w in enumerate(row):
            nxt = None
            # active word = last word whose start has passed
            wl = f.getlength(w['text'])
            fill = st['color']
            if preset in ('highlighter', 'debate_red_chip') and w['key']:
                fill = st['keyword_color']
            if preset == 'electric_periwinkle' and active_t is not None and w is active_t:
                pill = st['active_word_pill']
                draw.rounded_rectangle((x - 12, y - 4, x + wl + 12, y + 76), radius=16, fill=pill['background'])
                draw.text((x, y + 36), w['text'], font=f, anchor='lm', fill=pill['text'])
            else:
                draw.text((x, y + 36), w['text'], font=f, anchor='lm', fill=fill, stroke_width=6, stroke_fill=st['outline_color'])
            x += wl + f.getlength(' ')


def crop_filter(spec, a):
    """ffmpeg crop for a range starting at source time a (t in the trimmed stream starts at 0)."""
    if 'crop' in spec:
        c = spec['crop']
        return f"crop={c['w']}:{c['h']}:{c['x']}:{c['y']}"
    pts = sorted((s['t'], s['x']) for s in spec['crop_samples'])
    expr = str(pts[-1][1])
    for (ta, xa), (tb, xb) in reversed(list(zip(pts, pts[1:]))):
        expr = f'if(lt(t+{a},{tb}),{xa}+({xb - xa})*clip((t+{a}-{ta})/{tb - ta},0,1),{expr})'
    expr = f'if(lt(t+{a},{pts[0][0]}),{pts[0][1]},{expr})'.replace(',', r'\,')
    return f"crop={spec['crop_w']}:{spec['crop_h']}:x={expr}:y=0"


def video_height(spec):
    """Height of the stacked video box once scaled to full width (crop, else the source frame)."""
    c = spec.get('crop')
    if c:
        w, h = c['w'], c['h']
    else:
        out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                              '-of', 'csv=p=0', str(ROOT / spec['source'])], capture_output=True, text=True, check=True)
        w, h = map(int, out.stdout.strip().split(',')[:2])
    return int(round(W * h / w / 2) * 2)


def apply_top_shift(spec):
    """Move the hook and footage down (style-guide top_shift). Captions stay put unless the stacked
    video would reach them; then they move just below it. Call once, right after loading the spec."""
    shift = spec.get('top_shift_px', TOP_SHIFT)
    spec['_top_shift'] = shift
    spec['video_y'] += shift
    if shift and spec.get('layout') == 'stacked':
        bottom = spec['video_y'] + video_height(spec)
        spec['caption_y'] = max(spec['caption_y'], bottom + 140)  # 2-line block top = caption_y - 84; ~56 px gap
    return spec


def main(spec_path):
    spec = apply_top_shift(json.loads(Path(spec_path).read_text()))
    slug, preset = spec['slug'], spec['preset']
    ranges = spec['ranges']
    duration = round(sum(b - a for a, b in ranges), 3)
    words = load_words(ROOT / spec['transcript'], ranges)
    panels = align(spec['panels'], words, ranges)
    work = ROOT / 'work/v2' / slug
    work.mkdir(parents=True, exist_ok=True)
    for old in work.glob('*.png'):
        old.unlink()

    # One overlay image per visual change: each panel start, and each word start for C1's pill.
    events = []
    for p in panels:
        allw = [w for row in p for w in row]
        if preset == 'electric_periwinkle':
            events += [(w['t'], p, w) for w in allw]
        else:
            events.append((allw[0]['t'], p, None))
    events.sort(key=lambda e: e[0])
    events[0] = (0.0,) + events[0][1:]  # first caption shows from frame one
    concat = ['ffconcat version 1.0']
    bar_y = None
    for n, (t, p, active) in enumerate(events):
        end = events[n + 1][0] if n + 1 < len(events) else duration
        if end - t < 0.001:
            continue
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, spec['video_y']), fill='black')
        bar_y = draw_hook(d, spec, preset)
        d.rectangle((0, bar_y, W, bar_y + 8), fill=(255, 255, 255, 51))
        caption_layer(d, spec, preset, p, active)
        f = work / f'{n:04d}.png'
        img.save(f)
        concat += [f"file '{f}'", f'duration {end - t:.4f}']
    concat.append(f"file '{f}'")
    (work / 'overlays.ffconcat').write_text('\n'.join(concat) + '\n')

    bar_color = STYLE[preset]['progress_bar']['color']
    off = spec.get('source_offset', 0)  # media file starts this many seconds into the original
    seek = max(0, ranges[0][0] - off - 3)
    vh = H - spec['video_y']
    filt, labels = [], []
    for i, (a, b) in enumerate(ranges):
        sa, sb = a - off - seek, b - off - seek
        if spec.get('layout') == 'stacked':
            # Wider source window scaled to full width, placed below the hook band.
            c = spec.get('crop')
            pre = f"crop={c['w']}:{c['h']}:{c['x']}:{c['y']}," if c else ''
            vf = f"{pre}scale={W}:-2,pad={W}:{H}:0:{spec['video_y']}:black"
        else:
            vf = f"{crop_filter(spec, a)},scale={W}:{H},crop={W}:{vh}:0:0,pad={W}:{H}:0:{spec['video_y']}:black"
        filt.append(f"[0:v]trim=start={sa}:end={sb},setpts=PTS-STARTPTS,{vf},setsar=1,fps=30[v{i}]")
        filt.append(f"[0:a]atrim=start={sa}:end={sb},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,"
                    f"afade=t=out:st={max(0, b - a - 0.04)}:d=0.04[a{i}]")
        labels.append(f'[v{i}][a{i}]')
    filt.append(''.join(labels) + f'concat=n={len(ranges)}:v=1:a=1[base][aout]')
    filt.append('[base][1:v]overlay=0:0:format=auto[ov]')
    filt.append(f"color=c={bar_color}:s={W}x8:r=30:d={duration}[bar]")
    filt.append(f"[ov][bar]overlay=x='-{W}+{W}*t/{duration}':y={bar_y}:shortest=1,format=yuv420p[vout]")
    out = ROOT / 'exports/v2' / f'{slug}.mp4'
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(seek), '-i', str(ROOT / spec['source']),
                    '-f', 'concat', '-safe', '0', '-i', str(work / 'overlays.ffconcat'),
                    '-filter_complex', ';'.join(filt), '-map', '[vout]', '-map', '[aout]', '-t', str(duration),
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-c:a', 'aac', '-b:a', '192k',
                    '-movflags', '+faststart', str(out)], check=True)
    for n, t in enumerate([0.5, duration / 2, duration - 0.3]):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', str(out), '-frames:v', '1', '-update', '1',
                        str(ROOT / 'exports/v2' / f'{slug}-frame{n}.jpg')], check=True)
    print(out, duration)


if __name__ == '__main__':
    main(sys.argv[1])
