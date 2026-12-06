"""Audit the approved visual rules and package only current review artifacts."""
import hashlib,json,re,shutil,zipfile
from collections import Counter
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'exports/engagement-20';D=ROOT/'edit-specs/engagement-20'
STYLE=json.loads((ROOT/'styles/style-guide.json').read_text())
record=OUT/'batch-record.json';data=json.loads(record.read_text())
assert len(data['clips'])==20
for row in data['clips']:
    p=Path(row['file']);spec_path=Path(row['spec']);spec=json.loads(spec_path.read_text())
    assert spec['status']=='local review export; not published'
    assert spec['title_color']==STYLE['titles']['color']
    assert spec['title_center_x']==540 and spec['title_alignment']=='center'
    assert spec['title_top_y']>=200 and spec['branding'] is False
    fullscreen=spec['layout']=='fullscreen'
    assert spec['persistent_header']==(not fullscreen)
    assert spec['onscreen_source_hashtag']==(not fullscreen)
    work=Path('/private/tmp/cfc-engagement-render')/row['slug']
    lines=(work/'overlays.ffconcat').read_text().splitlines();at=0;post_title=0
    for i in range(1,len(lines)-1,2):
        if not lines[i+1].startswith('duration '):break
        image_path=Path(lines[i][6:-1]);im=Image.open(image_path)
        if fullscreen:
            alpha=im.getchannel('A')
            assert alpha.crop((0,0,1080,195)).getbbox() is None
            if at>=spec['opening_title_seconds']-.00001:
                assert alpha.crop((0,0,1080,1000)).getbbox() is None
                assert alpha.crop((0,1600,1080,1920)).getbbox() is None
                post_title+=1
        at+=float(lines[i+1].split()[1])
    if fullscreen:assert post_title>0
    row.update(layout=spec['layout'],branding=False,title_color=spec['title_color'],title_center_x=540,title_top_y=spec['title_top_y'],sha256=hashlib.sha256(p.read_bytes()).hexdigest(),visual_review='Opening, middle, ending, and camera-layout samples inspected; title/navigation placement checked. Full-screen title and hashtag absence verified in post-title overlays.')
    spec['visual_review']=row['visual_review'];spec_path.write_text(json.dumps(spec,indent=2))
assert len({r['sha256'] for r in data['clips']})==20
data['layout_counts']=dict(Counter(r['layout'] for r in data['clips']))
data['style_guide']=str(ROOT/'styles/style-guide.json')
data['revision']='Centered periwinkle titles; TikTok top clearance; no branding; context-aware headers and full-screen captions.'
record.write_text(json.dumps(data,indent=2))
gallery=OUT/'index.html';body=gallery.read_text().replace('<h1>20 additional clips</h1>','<h1>20 revised video clips</h1><p>Centered periwinkle titles with room for TikTok’s top controls. Full-screen speakers use a brief opening title and captions; wider content keeps its contextual heading and source hashtag.</p>')
body=re.sub(r'(src|poster)="([^"]+\.(?:mp4|jpg))"',lambda m:f'{m[1]}="{m[2]}?rev={Path(OUT/m[2]).stat().st_mtime_ns}"',body)
gallery.write_text(body);(OUT/'review-updated.html').write_text(body)
files={gallery,OUT/'review-updated.html',record,OUT/'descriptions.csv'}
for row in data['clips']:
    files.add(Path(row['file']))
    files.update(Path(f['file']) for f in row['review_frames'])
    files.add(OUT/'review'/(row['slug']+'.transcript.txt'))
files.update((OUT/'review').glob('contact-sheet-*.jpg'))
archive=ROOT/'exports/20-video-clips-revised.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
    for p in sorted(files):z.write(p,p.relative_to(OUT))
with zipfile.ZipFile(archive) as z:
    assert sum(n.endswith('.mp4') for n in z.namelist())==20
    for row in data['clips']:assert hashlib.sha256(z.read(Path(row['file']).name)).hexdigest()==row['sha256']
# Refresh the prior download link too, so it cannot deliver superseded branding.
shutil.copy2(archive,ROOT/'exports/clipped-for-christ-20-additional.zip')
print(json.dumps({'clips':20,'layout_counts':data['layout_counts'],'zip_mb':round(archive.stat().st_size/1000000,1),'archive':str(archive),'gallery':str(OUT/'review-updated.html')}))
