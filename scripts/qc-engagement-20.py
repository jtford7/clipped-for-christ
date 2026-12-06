"""Verify rendered exports, save review frames, and build a local review gallery."""
import concurrent.futures,csv,html,json,re,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'edit-specs/engagement-20';OUT=ROOT/'exports/engagement-20';Q=OUT/'review';Q.mkdir(exist_ok=True)
clips=json.loads((D/'selections.json').read_text())
def check(c):
    p=OUT/(c['slug']+'.mp4');sp=D/(c['slug']+'.json');spec=json.loads(sp.read_text())
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
    v=next(s for s in info['streams'] if s['codec_type']=='video');a=next(s for s in info['streams'] if s['codec_type']=='audio');duration=float(info['format']['duration'])
    assert (v['width'],v['height'],v['codec_name'],a['codec_name'])==(1080,1920,'h264','aac')
    assert abs(duration-spec.get('verified_duration_seconds',spec['duration_seconds']))<.12
    result=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(p),'-af','silencedetect=noise=-38dB:d=0.15','-f','null','-'],capture_output=True,text=True,check=True)
    ss=[float(x) for x in re.findall(r'silence_start: ([0-9.]+)',result.stderr)];ee=[float(x) for x in re.findall(r'silence_end: ([0-9.]+)',result.stderr)]
    tail=ee[-1]-ss[-1] if ss and ee and ee[-1]>duration-.06 else 0
    if tail>.35:
        trim=duration-tail+.12;tmp=Q/(c['slug']+'-tail.mp4')
        subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-i',str(p),'-t',str(trim),'-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-c:a','aac','-b:a','160k','-movflags','+faststart',str(tmp)],check=True)
        tmp.replace(p);spec['final_tail_trim_seconds']=round(duration-trim,3);duration=trim;tail=.12
    # Sample each shot plus every six seconds, including opening and final frame.
    times={min(1.2,duration/2),duration/2,max(0,duration-.12)}|set(range(3,int(duration),6))
    # Shot positions mapped through the retained source ranges.
    for shot in spec['framing']:
        source_t=c['source_start']+(shot['start']+shot['end'])/2;offset=0
        for a,b in spec['kept_source_ranges']:
            if a<=source_t<b:times.add(offset+source_t-a);break
            offset+=b-a
    frames=[]
    for i,t in enumerate(sorted(times)):
        f=Q/f'{c["number"]:02d}-{i:02d}.jpg'
        subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-ss',str(t),'-i',str(p),'-frames:v','1','-vf','scale=270:480',str(f)],capture_output=True,check=True)
        frames.append({'time':round(t,3),'file':str(f)})
    (Q/(c['slug']+'.transcript.txt')).write_text('\n'.join(f"{p['start']:.2f} {p['text']}" for p in spec['panels']))
    spec.update(verified_duration_seconds=round(duration,3),ending_silence_seconds=round(tail,3),technical_qc='Passed full-file decode, 1080x1920 H.264/AAC and duration checks. Every camera shot and periodic frames extracted. Captions derived from original-English source captions; no full manual listening pass.',status='local review export; not published')
    sp.write_text(json.dumps(spec,indent=2))
    return dict(c,file=str(p),duration_seconds=round(duration,3),ending_silence_seconds=round(tail,3),spec=str(sp),review_frames=frames,layout=spec.get('layout'),branding=spec.get('branding'),title_color=spec.get('title_color'),title_top_y=spec.get('title_top_y'),status='local review export; not published')
def gallery(rows):
    font='/System/Library/Fonts/Avenir Next.ttc'
    for batch in range(0,len(rows),4):
        part=rows[batch:batch+4];sheet=Image.new('RGB',(1080,len(part)*520),'#151922');dr=ImageDraw.Draw(sheet)
        for ri,row in enumerate(part):
            dr.text((12,ri*520+8),f"{row['number']:02d}. {row['title']} — {row['duration_seconds']:.1f}s",font=ImageFont.truetype(font,21),fill='white')
            fs=row['review_frames'];targets=[fs[0],min(fs,key=lambda f:abs(f['time']-row['duration_seconds']/3)),min(fs,key=lambda f:abs(f['time']-row['duration_seconds']*2/3)),fs[-1]]
            for ci,f in enumerate(targets):sheet.paste(Image.open(f['file']),(ci*270,ri*520+40))
        sheet.save(Q/f'contact-sheet-{batch//4+1}.jpg')
    cards=[]
    for row in rows:
        poster=Path(row['review_frames'][0]['file']).relative_to(OUT)
        cards.append(f'''<article><h2>{row['number']:02d}. {html.escape(row['title'])}</h2><video controls preload="none" poster="{poster}" src="{Path(row['file']).name}"></video><p>{row['duration_seconds']:.1f} seconds · {html.escape(row['channel'])}</p><p>{html.escape(row['description']).replace(chr(10),'<br>')}</p><details><summary>Selection evidence</summary><p>Replay heatmap checked; {row['engagement']['comments_sample_size']} comments and replies sampled for this source. {len(row['engagement']['timestamped_comments_nearby'])} timestamped comments within 90 seconds of this clip.</p><a href="{row['source_url']}&t={int(row['source_start'])}">Internal source reference</a><p>Source: {row['source_start']:.2f}–{row['source_end']:.2f} seconds.</p></details><a download href="{Path(row['file']).name}">Download MP4</a></article>''')
    body='''<!doctype html><html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>20 video clips</title><style>body{background:#10131a;color:#f5f5fa;font:17px system-ui;max-width:1400px;margin:40px auto;padding:0 24px}h1{font-size:38px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px}article{background:#1b2130;padding:20px;border-radius:15px}h2{font-size:21px;min-height:52px}video{width:100%;max-height:580px;background:#080a0f}a{color:#c2cbff}p{line-height:1.5}summary{cursor:pointer}details{margin:20px 0}</style><h1>20 additional clips</h1><p>Replay heatmaps and samples of 100 comments and replies per source, retrieved using top-comment sorting informed selection. Complete thoughts and gospel context took priority. Local review exports; not published.</p><p>Technical checks cover full-file decode, output format, duration, and silent tails. Visual review uses shot samples and periodic frames. Caption wording comes from original-English source captions, with limited spelling corrections; a full manual listening pass has not been performed.</p><main>'''+''.join(cards)+'</main></html>'
    (OUT/'index.html').write_text(body)
    (OUT/'batch-record.json').write_text(json.dumps({'clip_count':len(rows),'total_duration_seconds':round(sum(r['duration_seconds'] for r in rows),2),'status':'20 additional local review exports; not published','clips':rows},indent=2))
    with (OUT/'descriptions.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['number','title','description','file']);w.writeheader();w.writerows({k:r[k] for k in w.fieldnames} for r in rows)
if __name__=='__main__':
    selected=[c for c in clips if not sys.argv[1:] or str(c['number']) in sys.argv[1:]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:checked=list(pool.map(check,selected))
    old=json.loads((OUT/'batch-record.json').read_text())['clips'] if (OUT/'batch-record.json').exists() else []
    merged={r['number']:r for r in old+checked};rows=[merged[k] for k in sorted(merged)]
    gallery(rows)
    print(json.dumps([{'number':r['number'],'seconds':r['duration_seconds'],'tail':r['ending_silence_seconds']} for r in rows]),flush=True)
