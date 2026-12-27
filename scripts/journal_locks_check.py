# -*- coding: utf-8 -*-
"""Read-only check of submission locks and ledger for candidate journals (B-36 stage 1)."""
import json, hashlib, time
from pathlib import Path

ROOT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork')
locks_p = ROOT / '_ops' / 'submission-locks.json'
ledger_p = ROOT / '投稿台账.md'
out = {'read_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'locks_file': str(locks_p), 'ledger_file': str(ledger_p)}

locks = json.loads(locks_p.read_text(encoding='utf-8'))
items = list(locks.get('locks', {}).values())
out['locks_total'] = len(items)
out['locks_updated'] = locks.get('updated')
out['sha256_locks'] = hashlib.sha256(locks_p.read_bytes()).hexdigest()
state_counts = {}
for it in items:
    st = str(it.get('state', '')).lower()
    state_counts[st] = state_counts.get(st, 0) + 1
out['state_counts'] = state_counts

targets = ['Safety and Health at Work', 'International Journal of Occupational Medicine and Environmental Health', 'Annals of Work Exposures and Health',
           'Journal of Occupational Medicine and Toxicology', 'BMC Public Health', 'Occupational and Environmental Medicine',
           'Occupational Medicine', 'Journal of Occupational Health', 'American Journal of Industrial Medicine', 'Industrial Health', 'Safety Science', 'Journal of Safety Research']
ledger_lines = ledger_p.read_text(encoding='utf-8').splitlines()
out['ledger_lines'] = len(ledger_lines)
out['sha256_ledger'] = hashlib.sha256(ledger_p.read_bytes()).hexdigest()

res = {}
for t in targets:
    hits = []
    for it in items:
        outlets = []
        tg = it.get('targets') or {}
        if isinstance(tg, dict):
            outlets.extend(tg.keys())
            for v in tg.values():
                if isinstance(v, dict):
                    outlets.append(str(v.get('outlet', '')))
        s = t.lower()
        if any(s in str(o).lower() for o in outlets):
            hits.append({'title': it.get('title'), 'state': it.get('state'), 'outlets': sorted(set(str(o) for o in outlets)),
                         'refs': [v.get('ref') for v in tg.values() if isinstance(v, dict)] if isinstance(tg, dict) else [],
                         'locked_at': it.get('locked_at'), 'note': str(it.get('note', ''))[:120]})
    lc = sum(1 for l in ledger_lines if t.lower() in l.lower())
    res[t] = {'locks_n': len(hits), 'locked_n': sum(1 for h in hits if str(h.get('state', '')).lower() == 'locked'),
              'released_n': sum(1 for h in hits if str(h.get('state', '')).lower() == 'released'),
              'locks': hits[:20], 'ledger_hits': lc}
out['journals'] = res
Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz\journal_locks_check.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
for t in targets:
    print(t, '| locks', res[t]['locks_n'], 'locked', res[t]['locked_n'], 'released', res[t]['released_n'], '| ledger hits', res[t]['ledger_hits'])
print('total locks', out['locks_total'], out['state_counts'], 'updated', out['locks_updated'])
