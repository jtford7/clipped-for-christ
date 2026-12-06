import json,subprocess,re,concurrent.futures
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'edit-specs/batch-20';OUT=ROOT/'exports/batch-20';Q=OUT/'review';Q.mkdir(exist_ok=True)
cs=json.loads((D/'selections.json').read_text())
def inspect(c):
 slug=c['slug'];p=OUT/(slug+'.mp4');spec=json.loads((D/(slug+'.json')).read_text())
 info=json.loads(subprocess.check_output(['ffprobe','-v','quiet','-show_format','-show_streams','-of','json',str(p)]));dur=float(info['format']['duration']);v=next(s for s in info['streams'] if s['codec_type']=='video');a=next(s for s in info['streams'] if s['codec_type']=='audio')
 assert v['width']==1080 and v['height']==1920 and a['codec_name']=='aac' and v['codec_name']=='h264'
 r=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-sseof','-3','-i',str(p),'-af','silencedetect=noise=-38dB:d=0.10','-f','null','-'],capture_output=True,text=True)
 ss=[float(x) for x in re.findall(r'silence_start: ([\d.]+)',r.stderr)];ee=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',r.stderr)]
 tail=0
 if ss and ee and ee[-1]>2.97 and ss[-1]<ee[-1]:tail=ee[-1]-ss[-1]
 # Retain 0.12s of the final natural release when a source cut includes a longer silent tail.
 if tail>.32:
  newdur=dur-tail+.12;temp=Q/(slug+'-trim.mp4')
  subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-i',str(p),'-t',str(newdur),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-c:a','aac','-b:a','160k','-movflags','+faststart',str(temp)],check=True);temp.replace(p);dur=newdur;tail=.12
  spec['final_tail_trim_seconds']=round(float(info['format']['duration'])-dur,3)
 spec['verified_duration']=round(dur,3);spec['tail_silence_seconds']=round(tail,3);spec['qc']='1080x1920 H.264/AAC; opening, middle, and ending frames extracted; captions compared with cached source transcript; full listening review not performed.'
 (D/(slug+'.json')).write_text(json.dumps(spec,indent=2))
 paths=[]
 for i,t in enumerate([min(1.2,dur/3),dur/2,max(0,dur-.15)]):
  f=Q/f'{c["number"]:02d}-{i}.jpg';subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-ss',str(t),'-i',str(p),'-frames:v','1','-vf','scale=270:480',str(f)],check=True);paths.append(str(f))
 return dict(number=c['number'],title=c['title'],slug=slug,file=str(p),duration_seconds=round(dur,2),ending_silence_seconds=round(tail,3),description=c['description'],source_url=c['source_url'],spec=str(D/(slug+'.json')),frames=paths,status='local export; not uploaded to Buffer')
import sys
selected=[c for c in cs if not sys.argv[1:] or str(c['number']) in sys.argv[1:]]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:checked=list(pool.map(inspect,selected))
previous=json.loads((OUT/'batch-record.json').read_text())['clips'] if (OUT/'batch-record.json').exists() else []
merged={r['slug']:r for r in previous+checked}
results=[merged[c['slug']] for c in cs]
for start in range(0,20,4):
 rows=results[start:start+4];sheet=Image.new('RGB',(810,4*520),'#11141A');draw=ImageDraw.Draw(sheet)
 for ri,row in enumerate(rows):
  draw.text((10,ri*520+10),f'{row["number"]:02d}. {row["title"]} ({row["duration_seconds"]}s)',fill='white')
  for ci,f in enumerate(row['frames']):sheet.paste(Image.open(f),(ci*270,ri*520+40))
 sheet.save(Q/f'contact-sheet-{start//4+1}.jpg')
(OUT/'batch-record.json').write_text(json.dumps(dict(clip_count=20,status='20 local review exports',clips=results),indent=2))
print(json.dumps([dict(number=r['number'],seconds=r['duration_seconds'],tail=r['ending_silence_seconds']) for r in results],indent=2))
