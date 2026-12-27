import json
import os
import urllib.request
from pathlib import Path

key = os.environ.get('OPENROUTER_API_KEY')
if not key:
    raise RuntimeError('OPENROUTER_API_KEY is not configured')
url = 'https://openrouter.ai/api/v1/datasets/rankings-daily?period=day'
req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + key, 'Accept': 'application/json'})
with urllib.request.urlopen(req, timeout=45) as response:
    payload = json.load(response)
meta = payload.get('meta') or {}
data = payload.get('data') or []
if not meta.get('as_of') or not data:
    raise RuntimeError('Incomplete OpenRouter response; previous snapshot retained')
dates = [r.get('date') for r in data if r.get('date') and r.get('model_permaslug') != 'other']
if not dates:
    raise RuntimeError('No ranked models; previous snapshot retained')
day = max(dates)
rows = []
for item in data:
    if item.get('date') != day or item.get('model_permaslug') in (None, 'other'):
        continue
    try:
        total = int(item['total_tokens'])
    except (KeyError, TypeError, ValueError):
        continue
    rows.append({'name': item['model_permaslug'], 'tokens': str(total)})
rows.sort(key=lambda row: (-int(row['tokens']), row['name']))
if not rows:
    raise RuntimeError('No valid token totals; previous snapshot retained')
result = {'source': 'https://openrouter.ai/rankings', 'license': 'CC BY 4.0',
          'date': day, 'meta': meta, 'rows': rows}
path = Path('openrouter-leaderboard.json')
tmp = path.with_suffix('.tmp')
tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
tmp.replace(path)
