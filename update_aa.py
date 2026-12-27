import json, os, urllib.request
from datetime import datetime, timezone
from pathlib import Path
key = os.environ.get('ARTIFICIAL_ANALYSIS_API_KEY')
if not key:
    raise RuntimeError('ARTIFICIAL_ANALYSIS_API_KEY is not configured')
rows = []
page = 1
version = None
while True:
    url = f'https://artificialanalysis.ai/api/v2/language/models/free?page={page}'
    req = urllib.request.Request(url, headers={'x-api-key': key, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=45) as response:
        payload = json.load(response)
    version = payload.get('intelligence_index_version', version)
    for item in payload.get('data', []):
        score = (item.get('evaluations') or {}).get('artificial_analysis_intelligence_index')
        if isinstance(score, (int, float)) and isinstance(item.get('name'), str):
            rows.append({'id': item.get('id'), 'name': item['name'], 'score': score})
    if not (payload.get('pagination') or {}).get('has_more'):
        break
    page += 1
    if page > 100:
        raise RuntimeError('Unexpected pagination')
if len(rows) < 3:
    raise RuntimeError('Insufficient AA scores, retaining previous snapshot')
rows.sort(key=lambda x: (-x['score'], x['name']))
result = {'source': 'https://artificialanalysis.ai/', 'index_version': version,
          'fetched_at': datetime.now(timezone.utc).isoformat(), 'rows': rows}
path = Path('aa-leaderboard.json')
tmp = path.with_suffix('.tmp')
tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
tmp.replace(path)
