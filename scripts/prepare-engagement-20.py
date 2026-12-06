"""Prepare a separate batch of twenty additional, engagement-researched clips."""
import json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'edit-specs/engagement-20'
DEST.mkdir(parents=True, exist_ok=True)
RESEARCH = ROOT / 'sources/engagement-20/research'
RESEARCH.mkdir(parents=True, exist_ok=True)
rows = [
('lake',1849.84,1900.48,'Let Your Feelings Inform Your Faith','Emotions can help us recognize what is happening in our hearts. This conversation encourages choosing to follow Jesus in our decisions.'),
('lake',1904.56,1969.3,'Look to Your Heavenly Father','An imperfect earthly father does not define who God is. Look to the heavenly Father to understand what a good father is like.'),
('lake',2027.62,2082.7,'Bring Old Wounds to Jesus','When old wounds keep shaping our reactions, this conversation encourages grieving, healing, and forgiveness under the lordship of Jesus.'),
('lake',2267.52,2299.2,'Does Forgiveness Mean Forgetting?','Forgiveness does not require losing your memory. This conversation explains what it means for God not to relate to us on the basis of our sins.'),
('lake',2299.52,2317.7,'Waiting for an Apology','A short encouragement to release bitterness rather than making forgiveness depend on receiving an apology.'),
('lake',2318.16,2368.6,'You Can Forgive and Still Feel Pain','Lingering pain does not automatically mean you have failed to forgive. This conversation points to the hope of Revelation 21.'),
('lake',2443.32,2524.7,'Forgiveness Can Be a Repeated Choice','A restored marriage illustrates why painful memories can return and why forgiveness may need to be chosen again.'),
('lake',2587.2,2632.3,'Forgiveness and Trust Are Different','Forgiveness and trust are different. This conversation explains why maintaining wise boundaries can coexist with forgiveness.'),
('lake',2634.08,2677.3,'Forgiveness and Reconciliation','Romans 12:18 helps explain why forgiveness does not always result in a restored relationship. Repentance and rebuilt trust matter.'),
('lake',2700.4,2771.7,'Bring Your Hurt to the Cross','Be honest about the harm you experienced, then bring it to the cross. This conversation connects forgiveness with justice and Christ bearing sin.'),
('lake',2942.52,2970.4,'Forgiveness Takes Strength','Holding a grudge brings bitterness. This conversation encourages entrusting justice to God and releasing the burden of revenge. Read Romans 12.'),
('lake',3824.32,3895.7,'Did Constantine Create the Bible?','The Lakepointe conversation examines the claim that Constantine created the Bible and explains the earlier recognition of New Testament writings.'),
('lake',3895.92,3949.5,'Why the Gospels Were Written','Why preserve the apostles’ testimony? This conversation explains the importance of knowing the real Jesus and guarding against false teaching.'),
('lake',3954.0,4026.3,'Peter Called Paul’s Letters Scripture','The conversation reads 2 Peter 3:15–16 and explains how the apostles recognized inspired writings as Scripture.'),
('lake',4915.52,4956.7,'Recognizing the Word of God','The church recognized the word of God. This conversation uses the difference between discovering and creating to explain its view of the biblical canon.'),
('logic',4476.24,4537.7,'Can We Pray to Jesus?','GodLogic reads John 14:13–14 and explains why he understands Jesus’ words as an invitation to pray to him.'),
('logic',5053.28,5138.0,'God’s Character and the Incarnation','GodLogic discusses Numbers 23:19, God’s truthfulness, and the Christian belief that Jesus took on humanity without sin.'),
('logic',5254.4,5326.0,'His Blood for the Forgiveness of Sins','GodLogic reads Matthew 26:26–28 and connects Jesus’ words with his death and resurrection for the forgiveness of sins.'),
('bryce',599.52,654.5,'My Grandfather Heard the Gospel','Bryce Crawford recalls carrying guilt about his grandfather and learning that his grandmother had shared the gospel with him before he died.'),
('bryce',1262.0,1299.0,'Make Time to Be with Jesus','Bryce Crawford uses a personal illustration to encourage spending time with Jesus and turning to him in prayer.'),
]
sources = {'lake':('EK-2HiRu8xQ','Lakepointe Church','#LakepointeChurch'), 'logic':('_k0yxQQbhO0','GodLogic Apologetics','#GodLogicApologetics'), 'bryce':('XYCSCFhZY9I','Bryce Crawford','#BryceCrawford')}
clips=[]
for number,(key,a,b,title,copy) in enumerate(rows,1):
    sid,channel,tag=sources[key]
    meta=json.loads(Path('/private/tmp/cfc-engagement',sid+'.info.json').read_text())
    heat=meta.get('heatmap') or []
    buckets=[h for h in heat if h['start_time']<b and h['end_time']>a]
    comments=[]
    for c in meta.get('comments') or []:
        times=[]
        for token in re.findall(r'(?<!\d)(?:\d{1,2}:)?\d{1,2}:\d{2}(?!\d)',c.get('text','')):
            seconds=0
            for part in token.split(':'):seconds=seconds*60+int(part)
            times.append(seconds)
        if any(a-90<=t<=b+90 for t in times):
            comments.append({'id':c.get('id'),'likes':c.get('like_count'),'timestamps_seconds':times,'text':c.get('text')})
    slug=re.sub('[^a-z0-9]+','-',title.lower()).strip('-')
    clips.append(dict(number=number,slug=slug,title=title,source_id=sid,channel=channel,credit=tag,source_url='https://www.youtube.com/watch?v='+sid,source_start=a,source_end=b,download_start=max(0,a-18),download_end=b+18,description=copy+'\n'+tag,engagement={'replay_heatmap_checked':bool(heat),'overlapping_heatmap_buckets':buckets,'timestamped_comments_nearby':comments,'comments_sample_size':len(meta.get('comments') or []),'selection_note':'Replay map and top-comment sample reviewed. Candidate was retained for a complete teaching point; a replay bucket is normalized within its own source and is not a view count. Nearby comments can refer to surrounding material.'},context_review='Surrounding original-English source transcript reviewed, including the following answer or qualification. Download retains 18 seconds of handles on either side for visual and boundary review.'))
    # Word-level boundary pass. Preserve the original download offsets and handles.
    fixes={1:(1850.48,1900.08),2:(1900.64,1969.05),3:(2029.9,2079.7),4:(2268.96,2299.42),5:(2300.32,2317.3),6:(2318.88,2368.6),7:(2443.839,2525.0),8:(2587.84,2632.55),9:(2634.8,2677.35),10:(2700.16,2771.7),11:(2948.38,2970.85),12:(3824.32,3895.9),13:(3897.2,3949.9),14:(3954.0,4026.3),15:(4915.52,4957.15),16:(4476.2,4537.7),17:(5053.2,5137.5),18:(5254.0,5327.4),19:(601.0,655.25),20:(1262.0,1300.25)}
    clips[-1]['source_start'],clips[-1]['source_end']=fixes[number]
    if number==3:clips[-1]['source_end']=2080.5
    if number==6:clips[-1]['source_end']=2368.3
    if number==11:clips[-1]['source_start']=2948.25
discussion={
    16:dict(title='Can We Pray to Jesus?',discussion_context='GodLogic answers a Christian caller',participant_detail='A question about his father’s objection'),
    17:dict(title='Can God Become Man?',discussion_context='GodLogic vs. Pst Odia A Ogbebor',participant_detail='Muslim convert • Numbers 23:19'),
    18:dict(title='Why Did Jesus Shed His Blood?',discussion_context='GodLogic vs. Pst Odia A Ogbebor',participant_detail='Muslim convert • Matthew 26:26–28'),
}
for clip in clips:
    if clip['number'] in discussion:clip.update(discussion[clip['number']])
for key,(sid,channel,tag) in sources.items():
    m=json.loads(Path('/private/tmp/cfc-engagement',sid+'.info.json').read_text())
    safe={k:m.get(k) for k in ['id','title','channel','channel_id','duration','webpage_url','heatmap','comments']}
    (RESEARCH/(sid+'.engagement.json')).write_text(json.dumps(safe,indent=2))
    original=Path('/private/tmp/cfc-engagement',sid+'.en-orig.json3') if key=='lake' else Path('/private/tmp/cfc-sources',sid+'.en.json3')
    shutil.copy2(original,RESEARCH/(sid+'.json3'))
(DEST/'selections.json').write_text(json.dumps(clips,indent=2))
print('Prepared',len(clips),'new selections')
