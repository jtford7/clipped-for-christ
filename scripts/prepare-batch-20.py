import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
rows=[
('needgod',391,458.5,'What Is Faith?','Hebrews 11:1 · Titus 1:2','Ryan explains faith as confidence in God’s promise of eternal life. Read Hebrews 11:1 and Titus 1:2.'),
('needgod',568.6,600,'Why Share the Gospel?','Romans 10:14–17','Why evangelize? Ryan explains how God uses the proclamation of Christ to bring people to faith.'),
('needgod',1160.24,1268.4,'Jesus Took Our Punishment','The cross · Resurrection · Faith','Good deeds cannot erase our sin. This conversation explains Christ’s death and resurrection and receiving his finished work by trusting him.'),
('needgod',1295.6,1365.2,'Forgiveness Leads to Gratitude','Trusting Christ · Turning from sin','Ryan explains why trusting Christ’s sacrifice leads to gratitude and a desire to turn from sin.'),
('needgod',1565.28,1633.2,'Why Should God Let You In?','Christ’s finished sacrifice','What is our hope before God? This conversation points to Jesus’ sacrifice and explains why believers do good out of love for him.'),
('needgod',1985.0,2021.5,'Whoever Believes Is Not Condemned','John 3:18','Ryan reads John 3:18 and explains why he points people to faith in Christ for salvation.'),
('needgod',2209.2,2235.2,'Make Time for God’s Word','Start reading the Gospel of John','A practical encouragement to read Scripture daily and begin with the Gospel of John.'),
('needgod',2471.28,2514.7,'Share the Good News with Someone','Christ came to save sinners','The Christian message is that sinners need a Savior. Ryan encourages sharing the good news of Jesus with family and friends.'),
('needgod',2877.2,2897.3,'You Need Other Believers','Encouragement in the faith','Following Jesus can feel lonely. Ryan explains the encouragement of having fellow believers stand beside you.'),
('godlogic',1038.72,1061.2,'Why a Prophet Cannot Save Us','God came to redeem us','GodLogic explains the difference between warning us about sin and redeeming us from it.'),
('godlogic',1249.76,1362.1,'Pierced for Our Transgressions','Isaiah 53:1–6','GodLogic reads Isaiah 53 and explains how Christians understand its suffering servant in light of Jesus and his sacrifice for our sins.'),
('godlogic',1717.92,1795.12,'Jesus Laid Down His Life','John 10:17–18','Can Jesus willingly give his life? GodLogic turns to John 10:17–18 for Jesus’ answer and his authority to take his life up again.'),
('godlogic',1798.96,1854.6,'The Love of God in the Gospel','Christ died in our place','Why would God humble himself? GodLogic explains Christ’s love, his death in our place, and new life in him.'),
('bryce',176.96,223.75,'Meet Jesus Beyond Church Hurt','Seeking Jesus','Bryce Crawford reflects on people who misrepresented Jesus and encourages seeking Christ himself.'),
('bryce',287.32,315.7,'Faithful People Made a Difference','Bringing honest questions','Bryce Crawford recalls how his grandparents welcomed his questions while he wrestled with bitterness toward God.'),
('bryce',1016.68,1052.35,'God Wants a Relationship with You','Knowing Jesus','Bryce Crawford describes learning to approach God through a relationship and involve him in everyday life.'),
('bryce',1113.76,1132.0,'Why I Tell People About Jesus','Sharing the love of Christ','Bryce Crawford explains why experiencing Christ’s love moved him to tell others about Jesus.'),
('bryce',1182.64,1218.45,'Jesus Meets Us in Our Struggles','Testimony · Each journey is different','Bryce Crawford reflects on responding to opposition with compassion and recognizes that people’s paths to freedom differ and some need help.'),
('piper',196.8,266.65,'Keep Crying Out to God','Psalms 6 · 13 · 90','John Piper turns to the Psalms to show how God’s people cry out when he feels distant. Keep seeking him.'),
('piper',504.64,522.05,'A Prayer When God Feels Distant','A prayer for renewed hope','John Piper prays for someone who feels far from God, asking for renewed sight of God’s love and preciousness.')]
ids={'needgod':'22Z5We5p-hY','godlogic':'_k0yxQQbhO0','bryce':'XYCSCFhZY9I','piper':'wZv9T8KzaOU'}
credits={'needgod':('NEEDGOD.NET','#NeedGodNet'),'godlogic':('GODLOGIC APOLOGETICS','#GodLogicApologetics'),'bryce':('BRYCE CRAWFORD','#BryceCrawford'),'piper':('JOHN PIPER · DESIRING GOD','#DesiringGod')}
import re
out=[]
for i,(src,a,b,title,ref,copy) in enumerate(rows,1):
 slug=re.sub('[^a-z0-9]+','-',title.lower()).strip('-')
 out.append(dict(number=i,slug=slug,title=title,reference=ref,source_key=src,source_id=ids[src],source_start=a,source_end=b,source_url='https://www.youtube.com/watch?v='+ids[src],credit=credits[src][0],description=copy+'\n'+credits[src][1],context_review='Reviewed the surrounding source transcript; retain the complete answer and final thought. No cliffhanger ending.'))
fix={1: (390.32, 458.0), 2: (567.5, 600.65), 3: (1161.4, 1268.1), 4: (1295.55, 1362.95), 5: (1585.85, 1634.4), 6: (1986.75, 2021.15), 7: (2209.55, 2235.55), 8: (2473.25, 2515.85), 9: (2877.4, 2896.1), 10: (1039.08, 1060.25), 11: (1252.2, 1362.12), 12: (1717.87, 1794.57), 13: (1798.91, 1853.95), 14: (176.8, 224.28), 15: (286.8, 315.65), 16: (1016.65, 1054.4), 17: (1113.6, 1132.15), 18: (1180.65, 1219.2), 19: (196.72, 266.65), 20: (505.05, 521.65)}
for c in out:
 c['download_start']=max(0,c['source_start']-2)
 c['source_start'],c['source_end']=fix[c['number']]
p=root/'edit-specs/batch-20';p.mkdir(parents=True,exist_ok=True)
(p/'selections.json').write_text(json.dumps(out,indent=2))
print('Saved',len(out),'selections')
