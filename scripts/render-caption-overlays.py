import json
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

spec = json.loads(Path(sys.argv[1]).read_text())
directory = Path('/tmp/cfc-batch') / spec['slug']
directory.mkdir(exist_ok=True)
panels = spec['panels']
length = spec['duration']
title_end = spec.get('title_end', 4.5)
changes = sorted({item[0] for item in panels} | {title_end, length})
font_path = '/System/Library/Fonts/Avenir Next.ttc'

def text(draw, value, x, y, size, color, weight=0, outline=3):
    font = ImageFont.truetype(font_path, size, index=weight)
    draw.text((x, y + 5), value, font=font, anchor='mt', fill=(0, 0, 0, 190),
              stroke_width=outline + 3, stroke_fill=(0, 0, 0, 150))
    draw.text((x, y), value, font=font, anchor='mt', fill=color,
              stroke_width=outline, stroke_fill='#0B101B')

manifest = ['ffconcat version 1.0']
for index, (start, end) in enumerate(zip(changes, changes[1:])):
    caption = next(lines for time, lines in reversed(panels) if time <= start)
    frame = Image.new('RGBA', (1080, 1920))
    draw = ImageDraw.Draw(frame)
    if start < title_end:
        for line_index, line in enumerate(spec['title']):
            text(draw, line, 526, 200 + 76 * line_index, 68, '#FFFFFF' if line_index == 0 else '#C2CBFF', 8, 4)
        text(draw, spec['reference'], 526, 363, 29, '#F3F5FF', 0, 2)
        text(draw, spec['credit'], 526, 406, 24, '#E0E6FF', 2, 2)
    for line_index, line in enumerate(caption):
        y = 1512 - 67 * (len(caption) - line_index - 1)
        text(draw, line, 512, y, 54, '#FFFFFF', 0, 4)
    filename = f'overlay-{index:02d}.png'
    frame.save(directory / filename)
    manifest.extend([f"file '{filename}'", f'duration {end-start:.2f}'])
manifest.append(f"file '{filename}'")
concat_path = directory / 'overlays.ffconcat'
concat_path.write_text('\n'.join(manifest) + '\n')
output = '/tmp/cfc-review-exports/' + spec['slug'] + '.mp4'
crop = spec['crop']
subprocess.run([
    'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(spec['start']),
    '-i', spec['source'], '-f', 'concat', '-safe', '0', '-i', str(concat_path),
    '-filter_complex', f"[0:v]{crop},scale=1080:1920:flags=lanczos,setsar=1[base];[base][1:v]overlay=0:0:format=auto,format=yuv420p[v]",
    '-map', '[v]', '-map', '0:a:0', '-t', str(length), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
    '-c:a', 'aac', '-b:a', '160k', '-af', f'afade=t=in:d=0.07,afade=t=out:st={length - .25}:d=0.25',
    '-movflags', '+faststart', output
], check=True)
print(output)
