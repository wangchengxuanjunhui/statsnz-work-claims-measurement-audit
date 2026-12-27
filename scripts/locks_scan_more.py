# -*- coding: utf-8 -*-
import json
from pathlib import Path
ROOT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork')
locks = json.loads((ROOT / '_ops' / 'submission-locks.json').read_text(encoding='utf-8'))['locks']
names = ['Injury', 'Injury Epidemiology', 'PLOS ONE', 'PLoS', 'BMJ Open', 'Scientific Reports', 'Public Health',
         'Journal of Occupational Rehabilitation', 'Work', 'International Journal of Injury', 'Accident Analysis',
         'American Journal of Preventive Medicine', 'Preventive Medicine', 'Health & Place', 'Ergonomics',
         'Journal of Epidemiology', 'Epidemiology', 'Lancet', 'BMC Research Notes', 'Journal of Occupational Medicine',
         'International Journal of Environmental Research and Public Health', 'IJERPH', 'Safety', 'Healthcare', 'Workplace Health']
for nm in names:
    hits = []
    for k, it in locks.items():
        outlets = []
        tg = it.get('targets') or {}
        if isinstance(tg, dict):
            outlets.extend(tg.keys())
            for v in tg.values():
                if isinstance(v, dict):
                    outlets.append(str(v.get('outlet', '')))
        if any(nm.lower() in str(o).lower() for o in outlets):
            hits.append((it.get('title'), it.get('state'), sorted(set(str(o) for o in outlets))))
    print(nm, '->', len(hits), hits[:6])
