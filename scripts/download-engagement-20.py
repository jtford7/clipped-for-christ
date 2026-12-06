import concurrent.futures, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'sources/engagement-20';OUT.mkdir(parents=True,exist_ok=True)
clips=json.loads((ROOT/'edit-specs/engagement-20/selections.json').read_text())
def download(c):
    dest=OUT/(c['slug']+'.mp4')
    if dest.exists() and dest.stat().st_size>10000:return c['slug']+' exists'
    meta=json.loads(Path('/private/tmp/cfc-engagement',c['source_id']+'.info.json').read_text())
    v=next(f for f in meta['formats'] if f['format_id']=='137')
    audios=[f for f in meta['formats'] if f['format_id'].startswith('140') and (f.get('language') or '').startswith('en')]
    audio=next((f for f in audios if 'drc' not in f['format_id']),audios[0])
    a=c['download_start'];length=c['download_end']-a
    cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-ss',str(a),'-i',v['url'],'-ss',str(a),'-i',audio['url'],'-t',str(length),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','ultrafast','-crf','19','-threads','2','-c:a','aac','-b:a','160k',str(dest)]
    r=subprocess.run(cmd,capture_output=True)
    if r.returncode:
        # Signed source URLs remain confined to temporary diagnostic files.
        Path('/private/tmp',c['slug']+'.download-error.log').write_bytes(r.stderr)
        return c['slug']+' FAILED'
    return c['slug']+' downloaded'
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for r in pool.map(download,clips):print(r,flush=True)
