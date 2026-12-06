"""Render full-screen speakers or wider content with layout-appropriate titles."""
import concurrent.futures,json,re,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'edit-specs/engagement-20';OUT=ROOT/'exports/engagement-20';OUT.mkdir(parents=True,exist_ok=True)
WORK=Path('/private/tmp/cfc-engagement-render');WORK.mkdir(exist_ok=True)
FONT='/System/Library/Fonts/Avenir Next.ttc'
STYLE=json.loads((ROOT/'styles/style-guide.json').read_text())
TITLE_COLOR=STYLE['titles']['color']
TITLE_CENTER=STYLE['titles']['center_x']
clips=json.loads((D/'selections.json').read_text())

def run(cmd):return subprocess.run(cmd,check=True,capture_output=True,text=True)
def wrap(value,size,width=890,weight=5):
    font=ImageFont.truetype(FONT,size,index=weight);lines=[];line=''
    for word in value.split():
        candidate=(line+' '+word).strip()
        if line and font.getlength(candidate)>width:lines.append(line);line=word
        else:line=candidate
    return lines+([line] if line else [])

def get_words(c):
    es=json.loads((ROOT/'sources/engagement-20/research'/(c['source_id']+'.json3')).read_text())['events']
    words=[]
    for e in es:
        for s in e.get('segs',[]):
            w=re.sub(r'>>\s*','',s.get('utf8','')).strip()
            w=re.sub(r'\bomni(?:sient|cient)\b','omniscient',w,flags=re.I)
            w=re.sub(r'\bcorruptability\b','corruptibility',w,flags=re.I)
            if c['channel']=='Lakepointe Church':w=re.sub(r'\bcannon\b','canon',w,flags=re.I)
            if not w or w in ['[music]','[laughter]','[clears throat]','[snorts]','[sighs and gasps]']:continue
            t=(e['tStartMs']+s.get('tOffsetMs',0))/1000
            if c['number']==1 and abs(t-1852.48)<.02 and w=='that':w='they'
            if c['number']==14 and 4002<t<4005 and w.lower().rstrip(',.')=='graph':w='graphē,'
            words.append((t,w))
    return words

def render(c):
    slug=c['slug'];work=WORK/slug;work.mkdir(exist_ok=True)
    source=ROOT/'sources/engagement-20'/(slug+'.mp4')
    dest=OUT/(slug+'.mp4');start=c['source_start']-c['download_start'];end=c['source_end']-c['download_start']
    words=get_words(c)
    detect=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-ss',str(start),'-t',str(end-start),'-i',str(source),'-af','silencedetect=noise=-38dB:d=0.8','-f','null','-'],capture_output=True,text=True,check=True).stderr
    begins=[float(x) for x in re.findall(r'silence_start: ([0-9.]+)',detect)]
    ends=[float(x) for x in re.findall(r'silence_end: ([0-9.]+)',detect)]
    cuts=[]
    for a,b in zip(begins,ends):
        ca=a+.22;cb=b-.22
        if cb-ca>.35 and not any(c['source_start']+ca-.15<t<c['source_start']+cb+.15 for t,w in words):cuts.append((ca,cb))
    # Keep a short natural release; never discard a final word to shorten a tail.
    duration=end-start
    if begins and ends and ends[-1]>=duration-.04:
        tail_a=begins[-1]
        if duration-tail_a>.35 and not any(c['source_start']+tail_a-.15<t<c['source_end'] for t,w in words):
            end=start+tail_a+.12;duration=end-start
            cuts=[(a,b) for a,b in cuts if b<duration]
    kept=[];pos=0
    for a,b in cuts:
        if a>pos:kept.append((pos,a))
        pos=b
    if duration>pos:kept.append((pos,duration))
    mapped=[];offset=0
    for a,b in kept:
        mapped += [(t-c['source_start']-a+offset,w) for t,w in words if c['source_start']+a<=t<c['source_start']+b]
        offset+=b-a
    duration=offset
    groups=[];g=[]
    for t,w in mapped:
        candidate=' '.join(x[1] for x in g+[ (t,w) ])
        sentence_end=bool(g and len(g)>=3 and re.search(r'[.!?][”\"]?$',g[-1][1]))
        phrase_end=c['number']==1 and abs(t-2.0)<.02
        if g and (len(candidate)>47 or t-g[0][0]>2.6 or len(wrap(candidate,53,870))>2 or sentence_end or phrase_end):groups.append(g);g=[]
        g.append((t,w))
    if g:groups.append(g)
    panels=[{'start':g[0][0],'text':' '.join(w for t,w in g)} for g in groups]
    if not panels or panels[0]['start']>0:panels.insert(0,{'start':0,'text':''})
    shots=json.loads((D/(slug+'.shots.json')).read_text())
    faces={r['path']:r.get('faces',[]) for r in [json.loads(s) for s in (D/'faces.jsonl').read_text().splitlines()] if 'path' in r}
    # A wide crop retains shoulders and hand gestures. Multi-person views keep their full width.
    framing=[]
    for shot in shots:
        fs=[f for fr in shot['frames'] for f in faces.get(fr['path'],[])]
        multi=any(len([f for f in faces.get(fr['path'],[]) if f['w']>.04])>1 for fr in shot['frames'])
        if c['number']==16:
            framing.append(dict(start=shot['start'],end=shot['end'],mode='scripture',x=54,y=180,w=890,h=840))
        elif c['number']==17 and shot['start']>=62.08:
            framing.append(dict(start=shot['start'],end=shot['end'],mode='host',x=240,y=0,w=960,h=1080))
        elif c['number']==17 and shot['start']>=49.58:
            framing.append(dict(start=shot['start'],end=shot['end'],mode='wide',x=0,w=1920,h=1080))
        elif c['number'] in [17,18] and (c['number']==17 or shot['start']>6):
            framing.append(dict(start=shot['start'],end=shot['end'],mode='scripture',x=366,y=180,w=768,h=760))
        elif multi or not fs:
            framing.append(dict(start=shot['start'],end=shot['end'],mode='wide',x=0,w=1920,h=1080))
        else:
            centers=sorted((f['x']+f['w']/2)*1920 for f in fs)
            center=centers[len(centers)//2]
            # The GodLogic stream uses a large host panel and a screen-share panel.
            if c['channel']=='GodLogic Apologetics':
                framing.append(dict(start=shot['start'],end=shot['end'],mode='wide',x=0,w=1920,h=1080))
            else:
                cw=1012;x=max(0,min(1920-cw,int(center-cw/2)))//2*2
                framing.append(dict(start=shot['start'],end=shot['end'],mode='speaker',x=x,w=cw,h=1080))
    # Full-screen treatment is reserved for a continuous single-speaker view.
    # Group views and screen shares preserve their wider context throughout the clip.
    fullscreen=all(f['mode']=='speaker' for f in framing)
    title_end=min(STYLE['titles']['opening_duration_seconds'],duration)
    title_y=STYLE['titles']['minimum_top_y']
    caption_y=1420
    if fullscreen:
        for fr in framing:
            center=fr['x']+fr['w']/2
            fr.update(x=max(0,min(1920-608,int(center-304)))//2*2,w=608,h=1080,y=0,mode='portrait')
        face_tops=[f['y']*1920 for shot in shots for sample in shot['frames'] for f in faces.get(sample['path'],[]) if f['w']>.04]
        # Reserve the top 200 pixels for TikTok navigation; fit the title above the face.
        face_top=min(face_tops) if face_tops else 440
    source_top=450 if c.get('discussion_context') else 376
    source_height=1396-source_top
    # Split rendering at real camera changes as well as removed pauses.
    pieces=[];out_at=0
    for a,b in kept:
        for frame in framing:
            aa=max(a,frame['start']);bb=min(b,frame['end'])
            if bb-aa<.001:continue
            pieces.append(dict(a=aa,b=bb,frame=frame,out=out_at));out_at+=bb-aa
    assert abs(out_at-duration)<.01,(slug,out_at,duration)
    changes=sorted({0,duration,title_end}|{round(p['start'],6) for p in panels if 0<=p['start']<duration})
    concat=['ffconcat version 1.0']
    for i,(a,b) in enumerate(zip(changes,changes[1:])):
        im=Image.new('RGBA',(1080,1920),(0,0,0,0) if fullscreen else '#151922');draw=ImageDraw.Draw(im)
        if not fullscreen:draw.rectangle((0,source_top,1079,1395),fill=(0,0,0,0))
        size=54 if fullscreen else 60
        title=wrap(c['title'].upper(),size,900,8)
        while len(title)>2:size-=2;title=wrap(c['title'],size,900,8)
        if fullscreen:
            while size>32 and title_y+len(title)*(size+12)-6>face_top-4:
                size-=2;title=wrap(c['title'].upper(),size,900,8)
        if not fullscreen or a<title_end:
            y=title_y if fullscreen else 215
            if c.get('discussion_context'):
                draw.text((TITLE_CENTER,200),c['discussion_context'],font=ImageFont.truetype(FONT,28,index=5),anchor='mt',fill=TITLE_COLOR)
                if c.get('participant_detail'):
                    draw.text((TITLE_CENTER,240),c['participant_detail'],font=ImageFont.truetype(FONT,25,index=5),anchor='mt',fill='#CDD4E4')
                y=290
            for k,line in enumerate(title):
                draw.text((TITLE_CENTER,y+k*(size+12)),line,font=ImageFont.truetype(FONT,size,index=8),anchor='mt',fill=TITLE_COLOR,stroke_width=3 if fullscreen else 0,stroke_fill='#10121B')
        caption=next(p['text'] for p in reversed(panels) if p['start']<=a+.00001)
        lines=wrap(caption,53,870)
        if len(lines)>2:raise ValueError('Caption overflow: '+slug)
        y=caption_y-(len(lines)-1)*66 if fullscreen else 1430
        for k,line in enumerate(lines):
            draw.text((510,y+66*k),line,font=ImageFont.truetype(FONT,53,index=5),anchor='mt',fill='white',stroke_width=3 if fullscreen else 0,stroke_fill='#10121B')
        if not fullscreen:draw.text((70,1615),c['credit'],font=ImageFont.truetype(FONT,27,index=5),fill='#C2CBFF')
        f=work/f'overlay-{i:03d}.png';im.save(f)
        concat += [f"file '{f}'",f'duration {b-a:.6f}']
    concat.append(f"file '{f}'");cat=work/'overlays.ffconcat';cat.write_text('\n'.join(concat)+'\n')
    filters=[];labels=[]
    for i,p in enumerate(pieces):
        aa=start+p['a'];bb=start+p['b'];fr=p['frame'];length=bb-aa
        if fullscreen:
            visual=f"crop={fr['w']}:{fr['h']}:{fr['x']}:{fr.get('y',0)},scale=1080:1920"
        else:
            visual=f"crop={fr['w']}:{fr['h']}:{fr['x']}:{fr.get('y',0)},scale=1080:{source_height}:force_original_aspect_ratio=decrease,pad=1080:{source_height}:(ow-iw)/2:(oh-ih)/2:color=0x151922,pad=1080:1920:0:{source_top}:color=0x151922"
        filters.append(f'[0:v]trim=start={aa}:end={bb},setpts=PTS-STARTPTS,{visual},setsar=1,fps=30[v{i}]')
        filters.append(f'[0:a]atrim=start={aa}:end={bb},asetpts=PTS-STARTPTS,afade=t=in:d=0.006,afade=t=out:st={max(0,length-.01)}:d=0.01[a{i}]')
        labels.append(f'[v{i}][a{i}]')
    filters += [''.join(labels)+f'concat=n={len(pieces)}:v=1:a=1[base][audio]','[base][1:v]overlay=0:0:format=auto,format=yuv420p[video]']
    try:
        run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',str(source),'-f','concat','-safe','0','-i',str(cat),'-filter_complex_threads','2','-filter_complex',';'.join(filters),'-map','[video]','-map','[audio]','-t',str(duration),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-c:a','aac','-b:a','160k','-movflags','+faststart',str(dest)])
    except subprocess.CalledProcessError as e:
        (work/'render-error.log').write_text(e.stderr);raise
    spec=dict(c,source=str(source),export=str(dest),duration_seconds=round(duration,3),removed_pause_seconds=round(sum(b-a for a,b in cuts),3),kept_source_ranges=[[round(c['source_start']+a,3),round(c['source_start']+b,3)] for a,b in kept],framing=framing,panels=panels,layout='fullscreen' if fullscreen else 'wide-content',opening_title_seconds=title_end if fullscreen else None,title_color=TITLE_COLOR,title_center_x=TITLE_CENTER,title_alignment='center',title_top_y=title_y if fullscreen else (290 if c.get('discussion_context') else 215),title_font_size=size,branding=False,persistent_header=not fullscreen,onscreen_source_hashtag=not fullscreen,style_guide=str(ROOT/'styles/style-guide.json'),status='rendered; awaiting visual QC')
    (D/(slug+'.json')).write_text(json.dumps(spec,indent=2))
    print(f"{c['number']:02d} {slug}: {duration:.2f}s",flush=True)
    return spec
if __name__=='__main__':
    selected=[c for c in clips if not sys.argv[1:] or str(c['number']) in sys.argv[1:]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for r in pool.map(render,selected):pass
