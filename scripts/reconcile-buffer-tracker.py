"""Merge a verified Buffer post snapshot without deleting research or history."""
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

path = Path(__file__).resolve().parents[1] / 'buffer-posting-tracker.json'
data = json.loads(path.read_text())
posts = json.loads(Path(sys.argv[1]).read_text())
for post in posts:
    clip = next((c for c in data['clips'] if any(p['postId'] == post['id'] for p in c['platforms'].values())), None)
    if clip is None:
        if post.get('via') == 'network':
            matches = [c for c in data['clips'] if post['channelService'] in c['platforms'] and
                       c['platforms'][post['channelService']].get('description', '').strip() == post.get('text', '').strip()]
            if len(matches) == 1:
                record = matches[0]['platforms'][post['channelService']]
                network = record.setdefault('networkRecords', [])
                network_record = {key: post.get(key) for key in ['id', 'status', 'sentAt', 'dueAt', 'externalLink']}
                network_record['associationBasis'] = 'Unique exact caption match; imported network record, not an additional scheduled clip.'
                previous = next((i for i, p in enumerate(network) if p['id'] == post['id']), None)
                if previous is None: network.append(network_record)
                else: network[previous] = network_record
                continue
        raise ValueError('New post must be inventoried and enriched first: ' + post['id'])
    record = clip['platforms'][post['channelService']]
    record.update(status=post['status'], dueAt=post.get('dueAt'), sentAt=post.get('sentAt'),
                  error=post.get('error'), description=post.get('text', record.get('description')))
    for key in ['schedulingType', 'notificationStatus', 'metadata']:
        if key in post: record[key] = post[key]
    if post.get('externalLink'): record['publishedUrl'] = post['externalLink']
    record['lastVerifiedAt'] = datetime.now(timezone.utc).isoformat()
for clip in data['clips']:
    clip['remainingPlatforms'] = [s for s, p in clip['platforms'].items() if p['status'] != 'sent']
    clip['nextAction'] = ('complete' if not clip['remainingPlatforms'] else
                          'schedule_remaining_drafts' if any(p['status'] == 'draft' for p in clip['platforms'].values()) else
                          'verify_publication')
all_posts = [p for c in data['clips'] for p in c['platforms'].values()]
data['summary'].update(totalClips=len(data['clips']), clipsRemaining=sum(bool(c['remainingPlatforms']) for c in data['clips']),
                       completedClips=sum(not c['remainingPlatforms'] for c in data['clips']), platformPosts=len(all_posts),
                       statusCounts=dict(Counter(p['status'] for p in all_posts)))
data['lastVerifiedAt'] = datetime.now(timezone.utc).isoformat()
path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
