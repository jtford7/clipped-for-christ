import json,subprocess,re,math,concurrent.futures
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'edit-specs/batch-20';OUT=ROOT/'exports/batch-20';OUT.mkdir(exist_ok=True)
TMP=Path('/private/tmp/cfc-render-20');TMP.mkdir(exist_ok=True)
clips=json.loads((D/'selections.json').read_text())
face_data={x['path']:x['faces'] for x in [json.loads(l) for l in (D/'faces.jsonl').read_text().splitlines()] if 'path' in x}
index=json.loads((D/'frames/index.json').read_text())
FONT='/System/Library/Fonts/Avenir Next.ttc'
def run(cmd):return subprocess.run(cmd,capture_output=True,text=True,check=True)
def wrap(text,size,width,bold=False):
 font=ImageFont.truetype(FONT,size,index=8 if bold else 0);lines=[];line=''
 for w in text.split():
  if line and font.getlength(line+' '+w)>width:lines.append(line);line=w
  else:line=(line+' '+w).strip()
 if line:lines.append(line)
 return lines

def draw_text(draw,s,x,y,size,color='#FFFFFF',bold=False):
 f=ImageFont.truetype(FONT,size,index=8 if bold else 0)
 draw.text((x,y),s,font=f,anchor='mt',fill=color,stroke_width=3,stroke_fill='#10121B')

def render(c):
 n=c['number'];slug=c['slug'];work=TMP/slug;work.mkdir(exist_ok=True)
 src=ROOT/'sources/batch-20/desiring-god-source.mp4' if c['source_key']=='piper' else ROOT/'sources/batch-20'/(slug+'.mp4')
 local=0 if c['source_key']=='piper' else c['download_start']
 start=c['source_start']-local;end=c['source_end']-local
 info=json.loads(run(['ffprobe','-v','quiet','-show_streams','-show_format','-of','json',str(src)]).stdout)
 vs=next(s for s in info['streams'] if s['codec_type']=='video');W,H=vs['width'],vs['height']
 assert end<=float(info['format']['duration'])+.05,(slug,end,info['format']['duration'])
 samples=[]
 for row in index:
  if row['slug']!=slug:continue
  fs=face_data.get(row['path'],[])
  if c['source_key']=='needgod' and len([f for f in fs if f['x']<.5])>=2:
   f=max([f for f in fs if f['x']<.5],key=lambda f:f['y'])
   ch=int(H*.47)//2*2; cy=int(H*.515)//2*2
  elif fs:
   f=max(fs,key=lambda f:f['w']*f['h']);ch=H;cy=0
  else:continue
  cw=int(ch*9/16)//2*2;cx=round((f['x']+f['w']/2)*W-cw/2);cx=max(0,min(W-cw,cx))//2*2
  samples.append(dict(t=row['time'],x=cx,y=cy,w=cw,h=ch,face=f))
 if c['source_key']=='piper':samples=[dict(t=0,x=1310,y=0,w=608,h=1080)]
 graphic_mode=slug in ['pierced-for-our-transgressions','jesus-laid-down-his-life']
 if graphic_mode:samples=[dict(t=0,x=65,y=180,w=850,h=650)]
 if not samples:raise RuntimeError(slug+': no reliable framing sample')
 # Scene layout stays stable in these selects. Follow the horizontal face position within it.
 from collections import Counter
 shape=Counter((s['y'],s['w'],s['h']) for s in samples).most_common(1)[0][0]
 samples=[s for s in samples if (s['y'],s['w'],s['h'])==shape];cy,cw,ch=shape
 points=sorted((s['t'],s['x']) for s in samples)
 def expression(offset):
  expr=str(points[-1][1])
  for (ta,xa),(tb,xb) in reversed(list(zip(points,points[1:]))):
   val=f'{xa}+({xb-xa})*clip((t+{offset}-{ta})/{tb-ta},0,1)'
   expr=f'if(lt(t+{offset},{tb}),{val},{expr})'
  return expr
 # Cut only sustained low-level pauses with no transcript word starting in the removed center.
 es=json.load(open(ROOT/'sources/transcripts'/(c['source_id']+'.en.json3')))['events']
 words=[]
 for e in es:
  for s in e.get('segs',[]):
   val=re.sub(r'>>\s*','',s['utf8']).strip()
   if val:words.append(((e['tStartMs']+s.get('tOffsetMs',0))/1000-local,val))
 detect=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-ss',str(start),'-t',str(end-start),'-i',str(src),'-af','silencedetect=noise=-38dB:d=0.65','-f','null','-'],capture_output=True,text=True).stderr
 begins=[float(x) for x in re.findall(r'silence_start: ([\d.]+)',detect)];ends=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',detect)]
 cuts=[]
 for a,b in zip(begins,ends):
  a+=start;b+=start
  ca=a+.16;cb=b-.16
  if cb-ca>.25 and not any(ca<t<cb for t,w in words):cuts.append((ca,cb))
 ranges=[];pos=start
 for a,b in cuts:
  if a>pos:ranges.append((pos,a))
  pos=max(pos,b)
 if end>pos:ranges.append((pos,end))
 # Build captions from words mapped to the shortened output, retaining each complete utterance.
 mapped=[];offset=0
 for a,b in ranges:
  mapped += [(t-a+offset,w) for t,w in words if a<=t<b]
  offset+=b-a
 duration=offset
 groups=[];group=[]
 for t,w in mapped:
  if group and (len(' '.join(x[1] for x in group)+' '+w)>48 or t-group[0][0]>2.8):groups.append(group);group=[]
  group.append((t,w))
 if group:groups.append(group)
 if n==6:
  j=next(i for i,(t,w) in enumerate(mapped) if w.lower()=='never')
  if j and mapped[j-1][1].lower()=='and':j-=1
  boundary=mapped[j][0]
  groups=[[x for x in g if x[0]<boundary] for g in groups if g[0][0]<boundary]
  groups=[g for g in groups if g]+[mapped[j:]]
 panels=[[round(g[0][0],3),wrap(' '.join(x[1] for x in g),52,920)] for g in groups]
 if panels[0][0]>0:panels.insert(0,[0,[]])
 # Place the title below the face when the source puts the head close to the top edge.
 face_boxes=[]
 for s in samples:
  if 'face' in s:
   f=s['face'];face_boxes.append(((f['y']*H-cy)*1920/ch,((f['y']+f['h'])*H-cy)*1920/ch))
 shift=0
 if face_boxes:
  shift=int(min(max(0,max(b for a,b in face_boxes)-1200),max(0,min(a for a,b in face_boxes)-355)))//2*2
  face_boxes=[(a-shift,b-shift) for a,b in face_boxes]
 caption_y=max(1370,int(max((b for a,b in face_boxes),default=0)+150))
 if caption_y>1510:raise RuntimeError(slug+': face crosses caption area; inspect framing')
 if graphic_mode:face_boxes=[];shift=0;caption_y=1370
 title_y=85 if not face_boxes or min(a for a,b in face_boxes)>345 else 900
 title_lines=wrap(c['title'].upper(),59,950,True)
 if len(title_lines)>2:title_lines=wrap(c['title'].upper(),52,950,True)
 changes=sorted({0,duration,min(4.5,duration)}|{p[0] for p in panels});manifest=['ffconcat version 1.0']
 for i,(a,b) in enumerate(zip(changes,changes[1:])):
  lines=next(p[1] for p in reversed(panels) if p[0]<=a)
  frame=Image.new('RGBA',(1080,1920),'#151922' if graphic_mode else (0,0,0,0));dr=ImageDraw.Draw(frame)
  if n==1:dr.rectangle((0,1280,1080,1920),fill='#151922')
  if a<4.5 or graphic_mode:
   for k,line in enumerate(title_lines):draw_text(dr,line,526,title_y+k*71,59,'#FFFFFF' if k==0 else '#C2CBFF',True)
   y=title_y+len(title_lines)*71+15
   for k,line in enumerate(wrap(c['reference'].upper(),25,940)):draw_text(dr,line,526,y+32*k,25,'#F0F3FF')
   draw_text(dr,c['credit'],526,y+70,24,'#E0E6FF')
  if graphic_mode:
   passed=0;source_time=c['source_start']
   for ra,rb in ranges:
    if a<passed+rb-ra:source_time=ra+local+a-passed;break
    passed+=rb-ra
   if n==11:
    if source_time<1272.24:verse='ISAIAH 53:1';quote='Who has believed what he has heard from us? And to whom has the arm of the LORD been revealed?'
    elif source_time<1284.8:verse='ISAIAH 53:3';quote='He was despised and rejected by men, a man of sorrows and acquainted with grief.'
    elif source_time<1294.64:verse='ISAIAH 53:4';quote='Surely he has borne our griefs and carried our sorrows.'
    elif source_time<1307.84 or source_time>=1320:verse='ISAIAH 53:5';quote='He was pierced for our transgressions; he was crushed for our iniquities.'
    else:verse='ISAIAH 53:6';quote='All we like sheep have gone astray … the LORD has laid on him the iniquity of us all.'
   else:
    if source_time<1745.76:verse='JOHN 10:17–18';quote='Jesus willingly gave his life. He has authority to take it up again.'
    elif source_time<1755.5:verse='JOHN 10:17';quote='I lay down my life that I may take it up again.'
    elif source_time<1761:verse='JOHN 10:18';quote='No one takes it from me, but I lay it down of my own accord.'
    else:verse='JOHN 10:18';quote='I have authority to lay it down, and I have authority to take it up again.'
   dr.line((160,570,920,570),fill='#7883AA',width=3)
   draw_text(dr,verse,540,490,34,'#C2CBFF',True)
   for k,line in enumerate(wrap(quote,62,870)):draw_text(dr,line,540,650+k*90,62)
   draw_text(dr,'SCRIPTURE EXCERPTS · ESV' if n==11 or source_time>=1745.76 else 'JESUS’ ANSWER IN JOHN 10',540,1120,24,'#BFC8DC')
  for k,line in enumerate(lines):draw_text(dr,line,510,caption_y-(len(lines)-1-k)*66,52)
  f=work/f'overlay-{i:03d}.png';frame.save(f)
  manifest += [f"file '{f}'",f'duration {b-a:.6f}']
 manifest.append(f"file '{f}'");cat=work/'overlays.ffconcat';cat.write_text('\n'.join(manifest)+'\n')
 filters=[];labels=[]
 for i,(a,b) in enumerate(ranges):
  x=expression(a).replace(',',r'\,')
  visual=f'crop={cw}:{ch}:x={x}:y={cy},scale=1080:1920:flags=lanczos'
  if graphic_mode:visual='crop=850:650:65:180,scale=1080:826:flags=lanczos,pad=1080:1920:0:400:color=0x13151B'
  filters.append(f'[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,{visual},setsar=1,fps=30[v{i}]')
  filters.append(f'[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={max(0,b-a-.015)}:d=0.015[a{i}]');labels.append(f'[v{i}][a{i}]')
 filters.append(''.join(labels)+f'concat=n={len(ranges)}:v=1:a=1[base][audio]')
 filters.append(f'[base]crop=1080:{1920-shift}:0:{shift},pad=1080:1920:0:0:color=black[framed]')
 filters.append('[framed][1:v]overlay=0:0:format=auto,format=yuv420p[video]')
 dest=OUT/(slug+'.mp4')
 cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',str(src),'-f','concat','-safe','0','-i',str(cat),'-filter_complex_threads','2','-filter_complex',';'.join(filters),'-map','[video]','-map','[audio]','-t',str(duration),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-c:a','aac','-b:a','160k','-movflags','+faststart',str(dest)]
 try:run(cmd)
 except subprocess.CalledProcessError as e:(work/'render-error.log').write_text(e.stderr);raise RuntimeError(slug+': render failed; see local render-error.log')
 spec=dict(c,source=str(src),export=str(dest),source_offset=local,kept_source_ranges=[[round(a+local,3),round(b+local,3)] for a,b in ranges],removed_pause_seconds=round(end-start-duration,3),duration=round(duration,3),crop_samples=samples,title_y=title_y,caption_bottom_y=caption_y,vertical_shift=shift,panels=panels,status='local review export')
 (D/(slug+'.json')).write_text(json.dumps(spec,indent=2))
 return f'{n:02d} {slug}: {duration:.1f}s, {len(cuts)} pauses tightened'
if __name__=='__main__':
 import sys
 selected=[c for c in clips if not sys.argv[1:] or str(c['number']) in sys.argv[1:]]
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
  fs=[pool.submit(render,c) for c in selected]
  for f in concurrent.futures.as_completed(fs):
   try:print(f.result(),flush=True)
   except Exception as e:print('ERROR',type(e).__name__,repr(e),flush=True)
