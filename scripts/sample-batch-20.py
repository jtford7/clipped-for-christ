import json,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1];tmp=root/'edit-specs/batch-20/frames';tmp.mkdir(exist_ok=True)
clips=json.loads((root/'edit-specs/batch-20/selections.json').read_text());index=[]
for c in clips:
 if c['source_key']=='piper':continue
 path=root/'sources/batch-20'/(c['slug']+'.mp4')
 r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(path)],capture_output=True,text=True)
 if r.returncode:continue
 length=float(r.stdout)
 for i,t in enumerate(range(2,int(length),4)):
  f=tmp/f"{c['number']:02d}-{i:03d}.jpg"
  subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-ss',str(t),'-i',str(path),'-frames:v','1','-vf','scale=640:-1',str(f)],check=True)
  index.append(dict(slug=c['slug'],time=t,path=str(f)))
(tmp/'index.json').write_text(json.dumps(index))
print('Sampled',len(index),'frames')
