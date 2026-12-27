import json, urllib.request
from datetime import datetime, timezone
from bs4 import BeautifulSoup

url='https://arcprize.org/leaderboard'
request=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
with urllib.request.urlopen(request,timeout=40) as response:
    soup=BeautifulSoup(response.read(),'html.parser')
rows=[]
for table in soup.select('table[aria-label$=" best result per benchmark"]'):
    row=table.select_one('tr[data-summary]')
    if not row: continue
    cells=[cell.get_text(' ',strip=True) for cell in row.select('td')]
    if len(cells)<5: continue
    score=cells[3]
    try: number=float(score.rstrip('%'))
    except ValueError: continue
    rows.append({'name':table['aria-label'].removesuffix(' best result per benchmark'),'score':number,'date':cells[1]})
if len(rows)<3: raise ValueError('ARC leaderboard structure changed or insufficient results')
rows.sort(key=lambda r:r['score'],reverse=True)
with open('arc-leaderboard.json','w') as f:
    json.dump({'source':url,'benchmark':'ARC-AGI-2 Semi-Private','fetched_at':datetime.now(timezone.utc).isoformat(),'rows':rows},f,ensure_ascii=False,indent=2)
