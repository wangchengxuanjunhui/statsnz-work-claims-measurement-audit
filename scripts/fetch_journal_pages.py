# -*- coding: utf-8 -*-
import requests, json, hashlib, time
from pathlib import Path
CACHE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache')
paths = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36', 'Accept-Language': 'en-US,en;q=0.9'}
urls = {
    'shaw_home.html': 'https://www.sciencedirect.com/journal/safety-and-health-at-work',
    'shaw_aims_scope.html': 'https://www.sciencedirect.com/journal/safety-and-health-at-work/about/aims-and-scope',
    'shaw_guide_for_authors.html': 'https://www.sciencedirect.com/journal/safety-and-health-at-work/publish/guide-for-authors',
    'shaw_elsevier_home.html': 'https://www.elsevier.com/journals/safety-and-health-at-work/2093-7911',
    'ijomeh_home.html': 'https://ijomeh.eu/',
    'ijomeh_about.html': 'https://ijomeh.eu/about/',
    'ijomeh_instructions.html': 'https://ijomeh.eu/instructions-for-authors/',
    'aweh_about.html': 'https://academic.oup.com/annweh/pages/About',
    'aweh_general_instructions.html': 'https://academic.oup.com/annweh/pages/General_Instructions',
}
res = {}
for name, url in urls.items():
    rec = {'url': url, 'http': None, 'bytes': 0}
    try:
        r = requests.get(url, headers=H, timeout=40, allow_redirects=True)
        rec['http'] = r.status_code; rec['bytes'] = len(r.content); rec['final_url'] = r.url
        if r.status_code == 200 and len(r.content) > 2000:
            (CACHE / name).write_bytes(r.content)
            rec['sha256'] = hashlib.sha256(r.content).hexdigest()
            rec['saved'] = name
    except Exception as e:
        rec['error'] = repr(e)[:150]
    print(name, rec['http'], rec['bytes'], rec.get('error', ''))
    res[name] = rec
    time.sleep(1)
(paths / 'journal_pages_probe.json').write_text(json.dumps({'fetched_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'items': res}, ensure_ascii=False, indent=1), encoding='utf-8')
