"""Render complete, local style comparisons from an existing batch-20 edit spec.

Usage: python3 scripts/render-style-variations.py edit-specs/batch-20/SLUG.json
Keeps source cuts, audio, caption text/timing, and description from the edit spec.
"""
import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = '/System/Library/Fonts/Avenir Next.ttc'
OUT = ROOT / 'exports/style-variations'


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True)


def font(size, weight=0):
    return ImageFont.truetype(FONT, size, index=weight)


def wrap(value, size, width, weight=0):
    lines, line = [], ''
    for word in value.split():
        candidate = (line + ' ' + word).strip()
        if line and font(size, weight).getlength(candidate) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + ([line] if line else [])


def text_overlay(spec, style, time, credit):
    """Typography-only variation over the existing full-screen portrait framing."""
    image = Image.new('RGBA', (1080,1920))
    draw = ImageDraw.Draw(image)
    center = 510
    if time < 4.5:
        title = spec['title'].upper() if style['uppercase_title'] else spec['title']
        lines = wrap(title, 59, 940, style['title_weight'])
        y = spec['title_y']
        for k,line in enumerate(lines):
            draw.text((526,y+k*71),line,font=font(59,style['title_weight']),anchor='mt',fill='white',stroke_width=3,stroke_fill='#10121B')
        y += len(lines)*71+15
        for k,line in enumerate(wrap(spec['reference'].upper(),25,940)):
            draw.text((526,y+k*32),line,font=font(25,5),anchor='mt',fill='#F0F3FF',stroke_width=2,stroke_fill='#10121B')
        draw.text((526,y+70),credit,font=font(24,5),anchor='mt',fill='#E0E6FF',stroke_width=2,stroke_fill='#10121B')
    caption = next((lines for t,lines in reversed(spec['panels']) if t<=time),[])
    lines = wrap(' '.join(caption),54,900,style['caption_weight'])
    bottom = spec['caption_bottom_y']
    top = bottom-(len(lines)-1)*68
    f = font(54,style['caption_weight'])
    for k,line in enumerate(lines):
        y = top+k*68
        width = f.getlength(line)
        if style.get('caption_box'):
            draw.rounded_rectangle((center-width/2-22,y-10,center+width/2+22,y+65),radius=14,fill=(12,17,27,195))
        # Word emphasis follows the source wording; no additional claims are inserted.
        x = center-width/2
        for word in line.split(' '):
            color = style['accent'] if word.lower().strip('.,?!;:') in style.get('highlight_words',[]) else '#FFFFFF'
            draw.text((x,y+4),word,font=f,anchor='lt',fill=(0,0,0,200),stroke_width=6,stroke_fill=(0,0,0,150))
            draw.text((x,y),word,font=f,anchor='lt',fill=color,stroke_width=2 if style.get('caption_box') else 3,stroke_fill='#10121B')
            x += f.getlength(word+' ')
    return image


def render(spec, style_id, style):
    slug = spec['slug']
    work = Path('/private/tmp/cfc-style-variations') / style_id / slug
    work.mkdir(parents=True, exist_ok=True)
    samples = spec['crop_samples']
    cy, cw, ch = Counter((s['y'], s['w'], s['h']) for s in samples).most_common(1)[0][0]
    points = sorted((s['t'], s['x']) for s in samples if (s['y'], s['w'], s['h']) == (cy, cw, ch))
    shift = spec.get('vertical_shift') or 0
    text_only = style.get('text_only',False)
    ranges = [(a-spec['source_offset'], b-spec['source_offset']) for a,b in spec['kept_source_ranges']]
    duration = sum(b-a for a,b in ranges)
    # Retain the complete original portrait view, including hands, inside a dedicated window.
    # Removing only the existing black lower pad avoids shrinking the speaker unnecessarily.
    video_w = 800
    video_h = round(video_w * (1920-shift) / 1080 / 2) * 2
    if video_h > 1210:
        video_h = 1210
        video_w = round(video_h * 1080 / (1920-shift) / 2) * 2
    vx, vy = (1000-video_w)//2, 290
    title = spec['title'].upper() if style['uppercase_title'] else spec['title']
    title_size = 62 if style_id == 'quiet-grace' else 64
    title_lines = wrap(title, title_size, 850, style['title_weight'])
    while len(title_lines) > 2:
        title_size -= 2
        title_lines = wrap(title, title_size, 850, style['title_weight'])
    credit = next((h for h in re.findall(r'#[A-Za-z0-9]+', spec['description']) if h.lower() not in ['jesus','christian','gospel']), None)
    if not credit:
        raise ValueError('Edit spec needs a source-channel hashtag in its description')
    panels = spec['panels']
    changes = sorted({0, duration} | {t for t,_ in panels if 0 <= t < duration})
    concat = ['ffconcat version 1.0']
    for i,(a,b) in enumerate(zip(changes,changes[1:])):
        image = Image.new('RGBA',(1080,1920),style['background'])
        draw = ImageDraw.Draw(image)
        if style_id == 'quiet-grace':
            draw.line((76,103,166,103),fill=style['accent'],width=4)
        else:
            draw.rounded_rectangle((76,93,924,108),radius=7,fill=style['accent'])
        for k,line in enumerate(title_lines):
            draw.text((76,128+k*72),line,font=font(title_size,style['title_weight']),fill=style['ink'])
        draw.rounded_rectangle((vx-3,vy-3,vx+video_w+3,vy+video_h+3),radius=4,fill=style['accent'])
        # Punch an opening for video; everything else is an opaque, face-safe text region.
        draw.rectangle((vx,vy,vx+video_w-1,vy+video_h-1),fill=(0,0,0,0))
        caption = next((lines for t,lines in reversed(panels) if t <= a),[])
        lines = wrap(' '.join(caption),49,780,style['caption_weight'])
        if len(lines)>3:
            raise ValueError('Caption needs manual regrouping')
        if lines:
            top = 1535
            draw.rounded_rectangle((76,top-22,924,top+len(lines)*63+18),radius=18,fill=style['caption_background'])
            if style_id == 'clear-answer':
                draw.rounded_rectangle((76,top-22,84,top+len(lines)*63+18),radius=4,fill=style['accent'])
            for k,line in enumerate(lines):
                draw.text((500,top+k*63),line,font=font(49,style['caption_weight']),anchor='mt',fill=style['ink'])
        draw.text((76,1770),credit,font=font(28,8),fill=style['muted'])
        if text_only:
            image = text_overlay(spec,style,a,credit)
        file = work/f'{i:03d}.png'
        image.save(file)
        concat += [f"file '{file}'",f'duration {b-a:.6f}']
    concat.append(f"file '{file}'")
    overlay = work/'overlays.ffconcat'
    overlay.write_text('\n'.join(concat)+'\n')
    filters, labels = [], []
    for i,(a,b) in enumerate(ranges):
        expr = str(points[-1][1])
        for (ta,xa),(tb,xb) in reversed(list(zip(points,points[1:]))):
            expr = f'if(lt(t+{a},{tb}),{xa}+({xb-xa})*clip((t+{a}-{ta})/{tb-ta},0,1),{expr})'
        expr = expr.replace(',',r'\,')
        visual = f'crop={cw}:{ch}:x={expr}:y={cy},scale=1080:1920,crop=1080:{1920-shift}:0:{shift}'
        if text_only:
            visual += ',pad=1080:1920:0:0:color=black'
        else:
            visual += f',scale={video_w}:{video_h},pad=1080:1920:{vx}:{vy}:color={style["background"].replace("#","0x")}'
        filters.append(f'[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,{visual},setsar=1,fps=30[v{i}]')
        filters.append(f'[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={max(0,b-a-.015)}:d=0.015[a{i}]')
        labels.append(f'[v{i}][a{i}]')
    filters += [''.join(labels)+f'concat=n={len(ranges)}:v=1:a=1[base][audio]', '[base][1:v]overlay=0:0:format=auto,format=yuv420p[video]']
    dest = OUT/f'{slug}--{style_id}.mp4'
    run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',spec['source'],'-f','concat','-safe','0','-i',str(overlay),'-filter_complex_threads','2','-filter_complex',';'.join(filters),'-map','[video]','-map','[audio]','-t',str(duration),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-c:a','aac','-b:a','160k','-movflags','+faststart',str(dest)])
    frames=[]
    for n,t in enumerate([1.5,duration/2,duration-.4]):
        file=OUT/f'{slug}--{style_id}-{n}.jpg'
        run(['ffmpeg','-loglevel','error','-y','-ss',str(t),'-i',str(dest),'-frames:v','1','-update','1',str(file)])
        frames.append(file)
    record = dict(style=style_id,export=str(dest),duration=duration,description=spec['description'],source_url=spec['source_url'],source_spec=spec['_path'],kept_source_ranges=spec['kept_source_ranges'],status='Local style comparison; not published',review_frames=[str(x) for x in frames])
    (OUT/f'{slug}--{style_id}.json').write_text(json.dumps(record,indent=2)+'\n')
    print(dest,flush=True)
    return frames


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec',type=Path)
    parser.add_argument('--text-only',action='store_true',help='Keep original full-screen framing; vary typography only')
    args=parser.parse_args()
    spec=json.loads(args.spec.read_text())
    spec['_path']=str(args.spec.resolve())
    if args.text_only:
        OUT = ROOT / 'exports/text-variations'
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    config = 'text-variations.json' if args.text_only else 'variations.json'
    for style_id,style in json.loads((ROOT/'styles'/config).read_text()).items():
        rows.append((style['name'],render(spec,style_id,style)))
    sheet=Image.new('RGB',(1080,1100),'#10141B')
    draw=ImageDraw.Draw(sheet)
    for row,(name,frames) in enumerate(rows):
        draw.text((18,row*550+12),name,font=font(28,8),fill='white')
        for col,path in enumerate(frames):
            preview=Image.open(path).resize((270,480))
            sheet.paste(preview,(col*354+18,row*550+56))
    sheet.save(OUT/'comparison.jpg',quality=94)
