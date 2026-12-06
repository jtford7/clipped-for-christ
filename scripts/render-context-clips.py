import json, subprocess, textwrap, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TMP=Path('/private/tmp/cfc-context-first'); TMP.mkdir(exist_ok=True)
SOURCE='/private/tmp/cfc-sources/wZv9T8KzaOU.mp4'
events=json.load(open('/private/tmp/cfc-sources/wZv9T8KzaOU.en.json3'))['events']
words=[]
for e in events:
 for s in e.get('segs',[]):
  if s['utf8'].strip(): words.append((round((e['tStartMs']+s.get('tOffsetMs',0))/1000,3),s['utf8'].strip()))
clips=[dict(slug='christ-died-and-rose-for-sinners',title=['CHRIST DIED AND ROSE','FOR SINNERS'],reference='THE GOSPEL · RECEIVED BY FAITH',ranges=[[86.68,88.98],[89.5,132.52]],description='Jesus died for sinners and rose from the dead. John Piper explains the hope Christ gives and how we receive him by faith.\n#DesiringGod',context='Keeps death for sins, resurrection, hope, faith alone, receiving Christ, and the closing “That’s the gospel.” Removes 0.52 seconds from a pause; no theological steps removed.'),dict(slug='seek-god-and-wait-for-him',title=['WHEN GOD FEELS FAR','SEEK HIM AND WAIT'],reference='PSALMS 27:8–9, 14 · 37:7',ranges=[[155.16,157.64],[158.25,180.98],[181.75,192.15],[266.9,297.4]],description='What can you do when God feels distant? John Piper points to the Psalms: seek God’s face and wait patiently for him. Read Psalm 27:8–9, 14 and Psalm 37:7.\n#DesiringGod',context='Retains the question, the two-part answer, seeking God’s face in Psalm 27, and waiting in Psalms 37 and 27. Omits additional examples of seeking (193–266 seconds), then resumes the original “wait” section. Ends after “Wait for the Lord.”')]
for clip in clips:
 slug=clip['slug']; pieces=[]; panels=[]; offset=0
 for i,(a,b) in enumerate(clip['ranges']):
  p=TMP/f'{slug}-{i}.mp4'; pieces.append(p)
  subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(a),'-i',SOURCE,'-t',str(b-a),'-vf','crop=608:1080:1310:0,scale=1080:1920,setsar=1','-c:v','libx264','-preset','veryfast','-crf','20','-c:a','aac','-b:a','160k','-af','afade=t=in:d=0.008,afade=t=out:st='+str(b-a-.015)+':d=0.015',str(p)],check=True)
  selected=[(t-a+offset,w) for t,w in words if a<=t<b]
  group=[]
  for t,w in selected:
   if group and (len(' '.join(x[1] for x in group)+' '+w)>57 or t-group[0][0]>3.4):
    panels.append([round(group[0][0],3),textwrap.wrap(' '.join(x[1] for x in group),width=29)]); group=[]
   group.append((t,w))
  if group: panels.append([round(group[0][0],3),textwrap.wrap(' '.join(x[1] for x in group),width=29)])
  offset+=b-a
 concat=TMP/f'{slug}.ffconcat'; concat.write_text('ffconcat version 1.0\n'+''.join("file '"+str(p)+"'\n" for p in pieces))
 joined=TMP/f'{slug}.mp4'
 subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy',str(joined)],check=True)
 if panels[0][0]>0: panels.insert(0,[0,[]])
 # The final caption includes only words spoken before the cut; it holds through the final word.
 spec=dict(clip,source=str(joined),source_id='wZv9T8KzaOU',source_url='https://www.youtube.com/watch?v=wZv9T8KzaOU',start=0,duration=round(offset,3),crop='null',credit='JOHN PIPER · DESIRING GOD',panels=panels,title_end=round(offset,3))
 path=ROOT/'edit-specs/context-first'/f'{slug}.json';path.write_text(json.dumps(spec,indent=2))
 subprocess.run(['python3',str(ROOT/'scripts/render-caption-overlays.py'),str(path)],check=True)
 shutil.copy2('/private/tmp/cfc-review-exports/'+slug+'.mp4',ROOT/'exports/context-first'/f'{slug}.mp4')
print('Completed both clips')
