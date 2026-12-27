# -*- coding: utf-8 -*-
import json, hashlib, time
from pathlib import Path
import requests
OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')
CACHE = OUT / '_cache'
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36', 'Accept-Language': 'en-NZ,en;q=0.9'}
urls = {
    'datainfo_wri_2025_dataset.html': 'https://datainfoplus.stats.govt.nz/item/nz.govt.stats/038ee9fe-b021-4159-b67b-85539ff07c24',
    'datainfo_wri_2025_datacollection.html': 'https://datainfoplus.stats.govt.nz/item/nz.govt.stats/66423ce2-bc7b-434b-8989-1b5d5bdbcb7d/3',
    'datainfo_data_quality_general.html': 'https://datainfoplus.stats.govt.nz/item/nz.govt.stats/a13d3952-4d5c-4677-9908-3de016e99066/26',
    'datainfo_wri_concept.html': 'https://datainfoplus.stats.govt.nz/item/nz.govt.stats/efab8226-45b2-4484-8da6-ef420fcf26bd/77',
    'datainfo_home.html': 'https://datainfoplus.stats.govt.nz/',
}
res = {}
for name, url in urls.items():
    ok = False
    for i in range(2):
        try:
            r = requests.get(url, headers=H, timeout=45)
            print(name, r.status_code, len(r.content))
            if r.status_code == 200 and len(r.content) > 500:
                (CACHE / name).write_bytes(r.content)
                res[name] = {'url': url, 'http': r.status_code, 'bytes': len(r.content), 'sha256': hashlib.sha256(r.content).hexdigest()}
                ok = True
                break
        except Exception as e:
            print('ERR', name, repr(e)[:120])
        time.sleep(1)
    if not ok:
        res[name] = {'url': url, 'http': None, 'bytes': 0}
Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz\datainfo_fetch_result.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
