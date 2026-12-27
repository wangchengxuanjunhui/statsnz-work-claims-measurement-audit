# -*- coding: utf-8 -*-
import requests, json, time
from pathlib import Path
H = {'User-Agent': 'dsh-research/1.0 (mailto:research@example.org)'}
queries = [
    'work-related injury claims', 'occupational injury surveillance', 'workers compensation claims',
    'work-related injury statistics', 'occupational accident rate', 'injury reporting data quality',
    'work-related fatalities', 'occupational injury incidence', 'occupational health surveillance',
    'work-related injury underreporting', 'injury compensation data', 'occupational accidents trends',
]
out = {'journal': 'Safety and Health at Work', 'issn': '2093-7911', 'queries': [], 'candidates': {}}
for q in queries:
    url = 'https://api.crossref.org/journals/2093-7911/works'
    try:
        r = requests.get(url, params={'query.bibliographic': q, 'rows': 15, 'select': 'DOI,title,author,issued,container-title,volume,issue,page,type'}, headers=H, timeout=40)
        print(q, r.status_code)
        if r.status_code == 200:
            items = r.json()['message']['items']
            recs = []
            for it in items:
                doi = it.get('DOI')
                title = (it.get('title') or [''])[0]
                yr = None
                if it.get('issued', {}).get('date-parts'):
                    yr = it['issued']['date-parts'][0][0]
                auth = it.get('author') or []
                first = (auth[0].get('family', '') if auth else '')
                rec = {'query': q, 'doi': doi, 'title': title, 'year': yr, 'first_author': first, 'volume': it.get('volume'), 'issue': it.get('issue'), 'page': it.get('page'), 'type': it.get('type')}
                recs.append(rec)
                out['candidates'][doi] = rec
            out['queries'].append({'query': q, 'n': len(recs)})
        time.sleep(0.4)
    except Exception as e:
        print('ERR', q, repr(e)[:150])
        out['queries'].append({'query': q, 'error': repr(e)[:120]})
Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz\shaw_selfcite_candidates.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
cands = sorted(out['candidates'].values(), key=lambda x: (-(x.get('year') or 0), x.get('title', '')))
print('unique candidates', len(cands))
for c in cands[:80]:
    print(c['year'], '|', c['first_author'], '|', c['title'][:120], '|', c['doi'])
