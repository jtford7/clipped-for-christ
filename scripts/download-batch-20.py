import json,subprocess,concurrent.futures
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'sources/batch-20';out.mkdir(exist_ok=True)
clips=json.loads((root/'edit-specs/batch-20/selections.json').read_text())
def download(c):
 if c['source_key']=='piper':return c['slug']+' uses local media'
 dest=out/(c['slug']+'.mp4')
 if dest.exists() and dest.stat().st_size>10000:return c['slug']+' already downloaded'
 info=json.load(open('/private/tmp/cfc-sources/'+c['source_id']+'.info.json'))
 video=next(f for f in info['formats'] if f['format_id']=='137')
 audio=next(f for f in info['formats'] if f['format_id']==('140-9' if c['source_key']=='bryce' else '140'))
 a=c.get('download_start',max(0,c['source_start']-2));length=c['source_end']-a+3
 cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-ss',str(a),'-i',video['url'],'-ss',str(a),'-i',audio['url'],'-t',str(length),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','ultrafast','-crf','19','-threads','2','-c:a','aac','-b:a','160k',str(dest)]
 result=subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 if result.returncode:
  (out/(c['slug']+'.download-error.log')).write_bytes(result.stderr)
  return c['slug']+' FAILED (details in local log)'
 return c['slug']+' downloaded'
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for f in concurrent.futures.as_completed([pool.submit(download,c) for c in clips]):print(f.result(),flush=True)
