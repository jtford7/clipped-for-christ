"""Find camera changes and sample every shot for framing review."""
import concurrent.futures,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'edit-specs/engagement-20';FR=D/'frames';FR.mkdir(exist_ok=True)
clips=json.loads((D/'selections.json').read_text())
def sample(c):
    src=ROOT/'sources/engagement-20'/(c['slug']+'.mp4')
    start=c['source_start']-c['download_start'];dur=c['source_end']-c['source_start']
    r=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-ss',str(start),'-t',str(dur),'-i',str(src),'-an','-vf',"scale=320:-1,select='gt(scene,0.22)',showinfo",'-f','null','-'],capture_output=True,text=True,check=True)
    changes=[float(x) for x in re.findall(r'pts_time:([0-9.]+)',r.stderr)]
    bounds=[0]+[x for x in changes if .25<x<dur-.25]+[dur]
    if c['number']==17:
        # Visually reviewed screen-share transition, followed by the host's response.
        bounds=[0,49.58,62.08,dur]
    shots=[]
    for n,(a,b) in enumerate(zip(bounds,bounds[1:])):
        times=sorted(set([a+min(.2,(b-a)/2),(a+b)/2,max(a,b-.2)]+list(range(int(a)+3,int(b),5))))
        frames=[]
        for k,t in enumerate(times):
            f=FR/f'{c["number"]:02d}-{n:02d}-{k:02d}.jpg'
            subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-ss',str(start+t),'-i',str(src),'-frames:v','1','-vf','scale=640:-1',str(f)],check=True,capture_output=True)
            frames.append({'time':round(t,3),'path':str(f)})
        shots.append({'start':a,'end':b,'frames':frames})
    (D/(c['slug']+'.shots.json')).write_text(json.dumps(shots,indent=2))
    return {'slug':c['slug'],'number':c['number'],'shots':shots}
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(sample,clips))
    (D/'shots.json').write_text(json.dumps(rows,indent=2))
    print('Sampled',sum(len(s['frames']) for r in rows for s in r['shots']),'frames across',sum(len(r['shots']) for r in rows),'shots')
