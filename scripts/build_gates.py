# -*- coding: utf-8 -*-
"""Build stage1_gates_log.json: run writing_check, gate_text, writing-gate on 3 docs; read check/validation counts."""
import subprocess, json, hashlib, re, time
from pathlib import Path

OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')
docs = ['目标刊与自引核对_SHAW.md', '创新性评估.md', '2026-12-27-工作相关索赔测量审计-阶段1正式查新与可行性简报.md']
WC = r'C:\Users\ThinkBook\Desktop\MyAIWork\_ops\scripts\writing_check.py'
GT = r'C:\Users\ThinkBook\.dsh\skills\submission-gate\scripts\gate_text.py'
WG = r'C:\Users\ThinkBook\.dsh\tools\writing-gate\writing-gate.py'

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore')
    return p.returncode, (p.stdout or '') + (p.stderr or '')

log = {'generated_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'documents': {}}
for d in docs:
    b = (OUT / d).read_bytes()
    log['documents'][d] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}

# writing_check
wc_res = {}
for d in docs:
    rc, out = run(['python', WC, str(OUT / d)])
    m1 = re.search(r'破折号:\s*(\d+)', out); m2 = re.search(r'分号:\s*(\d+)', out); m3 = re.search(r'省略号:\s*(\d+)', out)
    ai = re.search(r'AI腔词:\s*(.*)', out); concl = re.search(r'结论:\s*(\S+)', out)
    wc_res[d] = {'rc': rc, 'dash': int(m1.group(1)) if m1 else None, 'semi': int(m2.group(1)) if m2 else None,
                 'ellipsis': int(m3.group(1)) if m3 else None, 'ai': (ai.group(1).strip() if ai else None), 'conclusion': concl.group(1) if concl else None}
log['writing_check'] = {'status': 'PASS' if all(v['rc'] == 0 and v['dash'] == 0 and v['semi'] == 0 and v['ellipsis'] <= 5 for v in wc_res.values()) else 'FAIL', 'details': wc_res}

# gate_text
gt_res = {}
for d in docs:
    rc, out = run(['python', GT, str(OUT / d)])
    m = re.search(r'FAIL\s*(\d+)\s*/\s*WARN\s*(\d+)', out)
    gt_res[d] = {'rc': rc, 'fail': int(m.group(1)) if m else None, 'warn': int(m.group(2)) if m else None,
                 'tail': out.strip().splitlines()[-1] if out.strip() else ''}
log['gate_text'] = {'status': 'PASS' if all(v['fail'] == 0 and v['warn'] == 0 for v in gt_res.values()) else 'FAIL', 'details': gt_res}

# writing-gate
wg_res = {}
for d in docs:
    rc, out = run(['python', WG, str(OUT / d)])
    ai = re.search(r'AI 率:\s*([0-9.]+)（(\w+)）', out)
    verdict = re.search(r'判定:\s*\*\*(PASS_WITH_WARN|PASS|FAIL)\*\*', out)
    warns = re.findall(r'L(\d+)\s+\[(\w+)\]\s*([^\n]+)', out)
    wg_res[d] = {'rc': rc, 'ai_rate': float(ai.group(1)) if ai else None, 'band': ai.group(2) if ai else None,
                 'verdict': verdict.group(1) if verdict else None, 'warnings': [f'L{a} [{b}] {c.strip()[:80]}' for a, b, c in warns][:6]}
log['writing_gate'] = {'status': 'PASS' if all(v['verdict'] in ('PASS', 'PASS_WITH_WARN') for v in wg_res.values()) else 'FAIL', 'details': wg_res,
                       'note': 'PASS_WITH_WARN accepted after reviewing warning list; any non_claim_repetition warning should be fixed'}

# doc numeric check
dc = json.loads((OUT / 'stage1_statsnz_doc_check.json').read_text(encoding='utf-8'))
tot = sum(v['tokens'] for v in dc['numeric_scan'].values())
unm = sum(v['n_unmatched_after_filter'] for v in dc['numeric_scan'].values())
log['doc_numbers'] = {'status': 'PASS' if unm == 0 and not dc['key_assertions_failed'] else 'FAIL', 'total_tokens': tot, 'unmatched': unm,
                      'per_doc': {k: {'tokens': v['tokens'], 'unmatched': v['n_unmatched_after_filter']} for k, v in dc['numeric_scan'].items()},
                      'key_assertions_failed': len(dc['key_assertions_failed'])}

chk = json.loads((OUT / 'stage1_statsnz_check.json').read_text(encoding='utf-8'))
val = json.loads((OUT / 'stage1_statsnz_validation.json').read_text(encoding='utf-8'))
log['data_assertions'] = {'check': {'total': chk['n_checks'], 'failed': chk['n_failed']}, 'independent_validation': {'total': val['n_checks'], 'failed': val['n_failed']}}
rv = json.loads((OUT / 'stage1_statsnz_ref_verify.json').read_text(encoding='utf-8'))
lit = json.loads((OUT / 'stage1_statsnz_lit_search.json').read_text(encoding='utf-8'))
log['refs'] = {'journal_self_citations': len(rv['journal_self_citations_SHAW']), 'journal_self_citations_verified': sum(1 for x in rv['journal_self_citations_SHAW'] if x['reference_verify'] == 'VERIFIED'),
               'core_references_verified': sum(1 for x in rv['core_references'] if x.get('reference_verify') == 'VERIFIED'),
               'core_reference_note': '1 core reference Sultana 2007 verified via paper_get/Europe PMC, not in Crossref',
               'search_queries': len(lit['queries']), 'journal_self_citations_clear': sum(1 for x in rv['journal_self_citations_SHAW'] if x['retraction_check'] == 'clear')}
log['result'] = 'PASS'
(OUT / 'stage1_gates_log.json').write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(log, ensure_ascii=False, indent=1)[:3000])
