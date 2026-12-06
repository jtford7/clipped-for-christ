"""Rebuild research metadata without replacing Buffer state or performance history."""
import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'buffer-posting-tracker.json'
data = json.loads(PATH.read_text())
specs = {}
for path in (ROOT / 'edit-specs').rglob('*.json'):
    spec = json.loads(path.read_text())
    if isinstance(spec, dict) and spec.get('slug'):
        specs[spec['slug']] = (spec, path)
metadata = {p.stem: json.loads(p.read_text()) for p in (ROOT / 'sources/metadata').glob('*.json')}

def clock(seconds):
    millis = round(seconds * 1000)
    hours, rem = divmod(millis, 3600000)
    minutes, rem = divmod(rem, 60000)
    return f'{hours:02}:{minutes:02}:{rem / 1000:06.3f}'

def spoken_opening(panels):
    parts = []
    for panel in panels:
        if isinstance(panel, dict):
            start = panel.get('start', panel.get('t', panel.get('time')))
            lines = panel.get('lines', panel.get('text', []))
        else:
            start, lines = panel[0], panel[1]
        if isinstance(start, (int, float)) and start <= 5 and lines:
            parts.append(lines if isinstance(lines, str) else ' '.join(lines))
    return ' '.join(parts)

channels = {
    '22Z5We5p-hY': ('NeedGod.net', 'Ryan Hemelaar'),
    '_k0yxQQbhO0': ('GodLogic Apologetics', 'GodLogic'),
    'XYCSCFhZY9I': ('Bryce Crawford', 'Bryce Crawford'),
    'wZv9T8KzaOU': ('Desiring God', 'John Piper'),
    'vh-_y6MO3ds': ('True Christian Ministry', 'Michael Pagano'),
    'EK-2HiRu8xQ': ('Lakepointe Church', 'Josh Howerton'),
}
for clip in data['clips']:
    slug = clip['clipId']
    initial = slug == 'Untitled Video'
    if initial:
        spec = {'title': 'What God Did for You in Christ', 'source_id': '_dbE1K37bmY',
                'source_start': 2187, 'source_end': 2219, 'reference': 'Ephesians 2:4–6',
                'source': '/Users/jacob/Downloads/Alive+In+Christ.mp4',
                'panels': [[0, ['But God, rich in mercy']]]}
        evidence = [str(ROOT / 'clipped-for-christ-2026-11-28-review.md')]
    else:
        spec, path = specs[slug]
        evidence = [str(path)]
    sid = spec.get('source_id')
    info = metadata.get(sid, {})
    source_file = spec.get('source')
    channel, speaker = channels.get(sid, (None, None))
    if initial or slug.startswith('2819-'):
        channel, speaker = '2819 Church', 'Philip Anthony Mitchell'
    elif slug == 'bryce-crawford-podcast-gods-love-in-suffering':
        channel, speaker = 'Bryce Crawford Podcast', 'Josh Howerton (with Bryce Crawford)'
    ranges = spec.get('kept_source_ranges') or spec.get('ranges')
    if not ranges:
        start = spec.get('source_start', spec.get('start'))
        end = spec.get('source_end', start + spec.get('duration', 0))
        ranges = [[start, end]]
    source_title = info.get('title')
    title_status = 'cached YouTube metadata' if source_title else 'unknown'
    if initial or slug.startswith('2819-'):
        source_title = 'Alive In Christ' if initial or 'created-for-good' in slug else 'Peace In Christ'
        title_status = 'local source filename; exact published title unverified'
    elif slug == 'bryce-crawford-podcast-gods-love-in-suffering':
        source_title = 'brycecrawfordpodcast-7708884803096956191.mp4'
        title_status = 'downloaded short filename; original episode/title unknown'
    title = spec.get('title')
    if isinstance(title, list): title = ' '.join(title)
    clip['clipTitle'] = title
    clip['creator'] = {'sourceChannel': channel, 'speaker': speaker,
                       'creditHashtag': next((w for w in next(iter(clip['platforms'].values()))['description'].split() if w.startswith('#')), None)}
    clip['source'] = {
        'videoId': sid, 'videoTitle': source_title, 'titleStatus': title_status,
        'url': spec.get('source_url') or ('https://www.youtube.com/watch?v=' + sid if sid else None),
        'localFile': source_file, 'uploadDate': info.get('upload_date'),
        'durationSeconds': info.get('duration'),
        'timestampBasis': 'original YouTube video' if sid else 'local source file; original timeline unverified',
        'ranges': [{'startSeconds': a, 'endSeconds': b, 'start': clock(a), 'end': clock(b)} for a, b in ranges],
        'timestampLink': ('https://www.youtube.com/watch?v=' + sid + '&t=' + str(int(ranges[0][0]))) if sid else None,
        'evidenceFiles': evidence + ([str(ROOT / 'sources/metadata' / (sid + '.json'))] if info else []),
    }
    clip['content'] = {
        'reference': spec.get('reference'),
        'summary': next(iter(clip['platforms'].values()))['description'].split('\n')[0],
        'spokenOpening': spoken_opening(spec.get('panels', [])),
        'contextReview': spec.get('context_review', spec.get('context')),
        'format': spec.get('visual_treatment') or ('audio with graphics' if sid == 'wZv9T8KzaOU' else 'speaker video'),
        'crop': spec.get('crop'), 'removedPauseSeconds': spec.get('removed_pause_seconds'),
        'qc': spec.get('qc'),
    }
    candidates = list((ROOT / 'exports').glob('*/' + slug + '.mp4'))
    if initial: candidates = [Path('/private/tmp/cfc-review-exports/what-god-did-for-you-in-christ.mp4')]
    if not candidates: candidates = [Path('/private/tmp/cfc-review-exports') / (slug + '.mp4')]
    export = next((p for p in candidates if p.exists()), None)
    file_hash = None
    if export:
        digest = hashlib.sha256()
        with export.open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''): digest.update(chunk)
        file_hash = digest.hexdigest()
    clip['export'] = {'localFile': str(export) if export else None, 'sha256': file_hash,
                      'durationSeconds': clip['durationMs'] / 1000}
    identity = sid or ('local:' + str(source_file))
    signature = identity + ':' + ';'.join(f'{a:.3f}-{b:.3f}' for a, b in ranges)
    clip['deduplication'] = {'sourceRangeKey': signature, 'exactFileSha256': file_hash,
                             'overlaps': [], 'status': 'no recorded overlap'}
    clip.setdefault('performanceReview', {'status': 'awaiting comparable performance data',
        'observations': [], 'hypotheses': [], 'similarClipSearches': [], 'lastReviewedAt': None})
    for service, post in clip['platforms'].items():
        post.setdefault('publishedUrl', None)
        post.setdefault('performance', {'latestMetrics': None, 'metricsUpdatedAt': None,
            'snapshots': [], 'reviewAtPostAgesHours': [24, 72, 168],
            'missingMetricsAreUnknown': True})

clips = data['clips']
for i, a in enumerate(clips):
    for b in clips[i + 1:]:
        sa, sb = a['source'], b['source']
        same_source = (sa['videoId'] and sa['videoId'] == sb['videoId']) or (sa['localFile'] and sa['localFile'] == sb['localFile'])
        if not same_source: continue
        seconds = sum(max(0, min(x['endSeconds'], y['endSeconds']) - max(x['startSeconds'], y['startSeconds'])) for x in sa['ranges'] for y in sb['ranges'])
        if seconds > 0:
            for x, y in [(a, b), (b, a)]:
                x['deduplication']['overlaps'].append({'clipId': y['clipId'], 'overlapSeconds': round(seconds, 3)})
                x['deduplication']['status'] = 'review source overlap before scheduling'

data['schemaVersion'] = 2
data['researchPolicy'] = {
    'duplicateCheck': 'Check post IDs, asset URLs, SHA-256 hashes, and overlapping ranges in the same source across all titles and exports. A re-edit of the same passage is a related variant, not a new discovery. Cross-platform copies belong to one clip.',
    'metrics': 'Keep platform-specific raw metrics and provider metricsUpdatedAt; append dated snapshots at approximately 24h, 72h and 7d after posting. Preserve null for unavailable data, never zero. Record public post URLs when supplied by the provider.',
    'evaluation': 'Compare clips on the same platform at similar post ages. Track views, reach, reactions, comments, shares, saves, average watch time, retention and completion only when available. Label hypotheses separately from observed results. No conclusion from the initial zero or stale values.',
    'followUp': 'For strong performers record evidence, hook, subject, Scripture, duration, speaker, framing, timing, and search ideas. Return to the linked source timestamp and examine adjacent unused passages. Preserve complete gospel context over views.',
}
data['metadataCoverage'] = {'clipsWithSourceRanges': sum(bool(c['source']['ranges']) for c in clips),
    'clipsWithCreator': sum(bool(c['creator']['sourceChannel']) for c in clips),
    'clipsWithUnknownPublishedSourceTitle': [c['clipId'] for c in clips if c['source']['titleStatus'] != 'cached YouTube metadata'],
    'sourceOverlapPairs': sum(len(c['deduplication']['overlaps']) for c in clips) // 2}
data['metadataUpdatedAt'] = datetime.now().astimezone().isoformat()
PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
print(json.dumps(data['metadataCoverage'], indent=2))
