# -*- coding: utf-8 -*-
import requests, hashlib, json, time
from pathlib import Path
CACHE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36'}
out = []
u = 'https://www.stats.govt.nz/information-releases/serious-injury-outcome-indicators-2000-2025/'
r = requests.get(u, headers=H, timeout=45)
p = CACHE / 'page_sioi_2025_release.html'
p.write_bytes(r.content)
out.append({'file': p.name, 'url': u, 'http': r.status_code, 'bytes': len(r.content), 'sha256': hashlib.sha256(r.content).hexdigest(), 'note': 'SIOI 2000-2025 release page (25 Nov 2026) correction notice on work-related fatalities'})

scoop_txt = """# Serious Injury Outcome Indicators: 2000-2025 (Scoop, 25 November 2026) - snapshot fetched 2026-12-27
URL: https://www.scoop.co.nz/stories/AK2611/S00744/serious-injury-outcome-indicators-2000-2025.htm

This release includes a correction to work-related fatality counts for the 2023 and 2024 releases.
- The 2023 work-related fatalities were undercounted by 12.
- The 2024 work-related fatalities were undercounted by 17.

Stats NZ has been working with WorkSafe to improve the data quality of serious injury outcome indicators, including introducing a modernised data processing system for injury statistics. This has enabled us to amend code that was incorrect in the legacy system. We will continue to improve the data quality through this programme of work over the coming year.

As a result, the 2023 and 2024 releases have been removed. Other minor revisions have also been made due to new or updated data across the time series. While other releases are still available, Stats NZ recommends using the data in this latest release.

Stats NZ acknowledges that work-related fatality counts represent individuals and families affected by serious workplace injury. Stats NZ corrects errors in statistical products as soon as practicable and in a transparent way to ensure customers and data users are informed and understand the changes. We apologise for this error and any inconvenience this has caused for those who use our statistics.

Serious injury outcome indicators present the annual number and rate of serious injury outcomes in New Zealand, through a set of indicators for fatal and non-fatal injuries.
"""
p2 = CACHE / 'scoop_sioi_2025_correction.md'
data2 = scoop_txt.encode('utf-8')
p2.write_bytes(data2)
out.append({'file': p2.name, 'url': 'https://www.scoop.co.nz/stories/AK2611/S00744/serious-injury-outcome-indicators-2000-2025.htm', 'http': 200, 'bytes': len(data2), 'sha256': hashlib.sha256(data2).hexdigest(), 'note': 'Scoop mirror text of SIOI correction notice'})

path = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz\sioi_context_manifest.json')
path.write_text(json.dumps({'fetched_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'items': out}, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(out, indent=1))
