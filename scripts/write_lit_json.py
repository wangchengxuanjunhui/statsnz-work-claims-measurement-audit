# -*- coding: utf-8 -*-
"""Assemble Stage 1 literature search and reference verification records (from tool outputs on 2026-12-27)."""
import json
from pathlib import Path
OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')

lit = {
    'stage': '阶段1-B-工作相关索赔测量审计',
    'date': '2026-12-27',
    'note': 'Records returned by paper_search (arXiv/Crossref/PubMed/Europe PMC/Semantic Scholar), search_google_scholar and CNKI MCP on 2026-12-27. OpenAlex rate-limited throughout; Semantic Scholar intermittently rate-limited. Titles and identifiers copied from tool output; no fabricated records.',
    'queries': [
        {'tool': 'paper_search', 'query': 'New Zealand work-related injury claims Accident Compensation Corporation statistics trends', 'returned': 12, 'sources_answered': 'arXiv, Crossref, Europe PMC', 'not_answered': 'Semantic Scholar (rate limited), OpenAlex (rate limited)', 'key_hits': ['Duncan 2021 thesis doi:10.26686/wgtn.17139905', 'Theadom 2022 doi:10.26635/6965.5821', 'Cuthbertson-Moon 2024 doi:10.1186/s40798-024-00694-9', 'King 2009 doi:10.1136/bjsm.2009.061481']},
        {'tool': 'paper_search', 'query': 'New Zealand work-related injury surveillance ACC claims data quality underreporting', 'returned': 12, 'sources_answered': 'arXiv, Crossref, Semantic Scholar, PubMed, Europe PMC', 'not_answered': 'OpenAlex (fetch failed)', 'key_hits': ['Sultana 2007 PMID:18157189', 'Derrett 2009 doi:10.1136/ip.2009.022558a', 'Sampath & Nitschke 2025 doi:10.26635/6965.6878', 'Laird 2022 doi:10.1186/s12891-022-06094-y', 'Khieu 2019 doi:10.1136/OEM-2019-EPI.178', 'Driscoll & Hendrie 2002 doi:10.1111/j.1467-842x.2002.tb00183.x']},
        {'tool': 'paper_search', 'query': 'work-related fatal injury claims coroner New Zealand ACC statistics', 'returned': 10, 'sources_answered': 'arXiv, Crossref, Europe PMC', 'not_answered': 'Semantic Scholar and OpenAlex rate limited', 'key_hits': ['Lilley 2019 doi:10.1186/s40621-019-0193-z', 'Lilley 2021 abstract doi:10.1136/injuryprev-2021-safety.196', 'Akuhata 2025 doi:10.1136/jech-2024-222808']},
        {'tool': 'paper_search', 'query': 'workers compensation claims data provisional final revision reporting lag surveillance bias', 'returned': 12, 'sources_answered': 'arXiv, Crossref, Europe PMC', 'not_answered': 'Semantic Scholar and OpenAlex rate limited', 'key_hits': ['Lane 2021 preprint doi:10.21203/rs.3.rs-383505/v1 (collider bias in workers compensation claims data)', 'Ramaswamy thesis doi:10.31274/etd-180810-5027']},
        {'tool': 'paper_search', 'query': 'occupational injury surveillance administrative data quality coding changes measurement audit', 'returned': 12, 'sources_answered': 'arXiv, Crossref, Europe PMC', 'not_answered': 'Semantic Scholar and OpenAlex rate limited', 'key_hits': ['Oberski 2015 arXiv:1508.05502', 'Scott 2022 doi:10.1016/j.jsr.2022.09.006', 'Scott 2021 doi:10.1186/s40621-021-00300-6']},
        {'tool': 'paper_search', 'query': 'New Zealand work-related injury claims incidence rate full-time equivalent employees HLFS denominator', 'returned': 10, 'sources_answered': 'arXiv, Crossref', 'not_answered': 'Semantic Scholar and OpenAlex rate limited', 'key_hits': ['Almudevar 2026 arXiv:2603.00100']},
        {'tool': 'paper_search', 'query': "New Zealand work-related injury burden occupational disease estimates 't Mannetje Pearce", 'returned': 12, 'sources_answered': 'arXiv, Crossref, PubMed, Europe PMC', 'not_answered': 'Semantic Scholar and OpenAlex rate limited', 'key_hits': ["'t Mannetje & Pearce 2005 doi:10.5271/sjweh.882", 'Pega 2022 doi:10.1016/j.shaw.2021.12.713']},
        {'tool': 'paper_search', 'query': 'injury statistics work-related claims New Zealand trends 2002 2023 administrative data', 'returned': 12, 'sources_answered': 'arXiv, Crossref, Europe PMC', 'not_answered': 'Semantic Scholar and OpenAlex rate limited', 'key_hits': ['Sampath & Nitschke 2025 doi:10.26635/6965.6878', 'Lothian 2017 arXiv:1712.08522', 'Schober 2026 doi:10.23889/ipjds.v11i2.3364']},
        {'tool': 'search_google_scholar', 'query': 'New Zealand work-related injury claims Accident Compensation Corporation 2002 2025 statistics trends', 'returned': 10, 'key_hits': ['Sampath 2025 NZMJ', 'Kool 2017 Injury (work-related injury hospital admissions Midland region)', 'Di Donato 2023 doi:10.1177/20552076231176695', 'Lilley 2020 doi:10.3390/children8010004 (Work-Related Fatalities Involving Children in New Zealand, 1999-2014)']},
        {'tool': 'search_google_scholar', 'query': '"work-related" claims New Zealand ACC data quality accredited employers injury statistics', 'returned': 10, 'key_hits': ['Poland 2017 NZAE conference paper Safety in numbers? Firm size and injury risk', 'Urangia 2012 Massey thesis A study of work related injury reporting in New Zealand: reconciling serious harm notifications and ACC claims data', 'Poland 2018 Otago doctoral thesis The determinants of injury compensation claims in a universal claims environment', 'Tappin 2008 doi:10.1080/00140130802277570', 'Kemper 2026 NZJHSP (NIHL AEP)', 'Eng 2021 WorkSafe scoping report']},
        {'tool': 'mcp__cnki__search_cnki', 'query': '新西兰 工伤 索赔 事故补偿 统计', 'search_type': '主题', 'returned': 0},
    ],
    'closest_3': [
        {'rank': 1, 'citation': 'Sultana S, Robb G, Ameratunga S, Jackson RT. 2007. Non-fatal work-related motor vehicle traffic crash injuries in New Zealand: analysis of a national claims database. New Zealand Medical Journal. PMID:18157189', 'type': 'peer-reviewed article', 'why_close': 'ACC national claims database analysis; explicitly notes limitations: uncertainties in definition and coding of work-related crashes, under-reporting of claims, lack of reliable severity indicator; only 2004-2006 non-fatal motor vehicle traffic subset.', 'what_it_does_not_do': 'No audit of 2002-2025 Stats NZ WRC series, revisions, breakpoints, rounding or reporting cutoffs; no comparison of releases.'},
        {'rank': 2, 'citation': "'t Mannetje A, Pearce N. 2005. Quantitative estimates of work-related death, disease and injury in New Zealand. Scandinavian Journal of Work, Environment & Health. doi:10.5271/sjweh.882", 'type': 'peer-reviewed article', 'why_close': 'States New Zealand lacks comprehensive statistics on work-related injury and illness; estimates ~200,000 work-related accidents result in ACC claims annually; uses published reports and ACC figures.', 'what_it_does_not_do': 'Burden estimation using external extrapolation; does not audit the official published claims tables, provisional-final revisions or coding discontinuities.'},
        {'rank': 3, 'citation': 'Sampath KK, Nitschke T. 2025. Trends in thoracic spine injury rates in New Zealand: an eleven-year (2013-2023) analysis of ACC claims. New Zealand Medical Journal. doi:10.26635/6965.6878', 'type': 'peer-reviewed article', 'why_close': 'Recent descriptive trend analysis of 1,003,713 ACC claims 2013-2023 with population denominators and Poisson/negative binomial APC.', 'what_it_does_not_do': 'Single-injury-type trend analysis using Statistics NZ population denominators; does not audit the official WRC aggregate series, its revisions, HLFS redevelopment, AEP coding breaks, random rounding or the 2024 release withdrawal.'},
    ],
    'other_nearby': [
        {'citation': 'Wangupadcha P et al. 2026. Occupational Morbidity and Fatal Injuries in Thailand, 2007-2024: A Nationwide Time-trend Study Using Workers Compensation Records. Safety and Health at Work. doi:10.1016/j.shaw.2026.07.005', 'note': 'SH@W self-citation; national workers compensation time trend over 18 years; reports decline in rates (24.57 to 7.29 per 1,000 workers) without release-revision or breakpoint audit.'},
        {'citation': 'Poland MA. 2018. The determinants of injury compensation claims in a universal claims environment. PhD thesis, University of Otago', 'note': 'Google Scholar result; thesis (non-peer-reviewed) using ACC claims and IDI to study claim determinants including accredited employers; not an audit of the published aggregate series.'},
        {'citation': 'Urangia R. 2012. A study of work related injury reporting in New Zealand: reconciling serious harm notifications and ACC claims data. Massey University thesis', 'note': 'Google Scholar result; compares serious harm notifications and ACC claims reporting; older period; not an audit of WRC releases.'},
        {'citation': 'Di Donato MF et al. 2023. Development and initial application of a harmonised multi-jurisdiction work injury compensation database. Digital Health. doi:10.1177/20552076231176695', 'note': 'Harmonisation of Australian workers compensation data across jurisdictions; shows comparability methods for compensation data, not official release auditing.'},
        {'citation': 'Kyung M et al. 2023. Underreporting of workers injuries or illnesses and contributing factors: a systematic review. BMC Public Health. doi:10.1186/s12889-023-15487-0', 'note': 'Background on worker-level underreporting; used for framing claims-vs-injuries distinction.'},
        {'citation': 'Lilley R et al. 2019. Identifying opportunities to prevent work-related fatal injury in New Zealand using 40 years of coronial records: protocol. Injury Epidemiology. doi:10.1186/s40621-019-0193-z', 'note': 'Coronial record study noting existing routine official data are unable to reliably inform occupational safety policy in New Zealand.'},
        {'citation': 'Akuhata T, Davie G, Lilley R. 2025. Maori work-related fatal injury in Aotearoa-New Zealand, 2005-2014. J Epidemiol Community Health. doi:10.1136/jech-2024-222808', 'note': 'Coronial WRFI study; not a claims-series audit.'},
        {'citation': 'Laird I et al. 2022. A New Zealand regional work-related sprains and strains surveillance... BMC Musculoskeletal Disorders. doi:10.1186/s12891-022-06094-y', 'note': 'Regional surveillance protocol; not national claims series audit.'},
    ],
    'search_gaps': [
        'OpenAlex rate-limited (retry after ~31,000 s) for all paper_search queries; not answered.',
        'Semantic Scholar intermittently rate-limited (queries 1, 3, 4, 5, 6, 7, 8).',
        'Scopus, Web of Science, Embase, CINAHL not searched.',
        'CNKI query returned 0 records (Chinese literature not covered by this search).',
        'Google Scholar results are search-page snippets, not full text; two NZ theses identified only via Google Scholar and not verified in Crossref/OpenAlex.',
        'Full texts not read except open-access abstracts/metadata returned by paper_get; Sultana 2007 and Wangupadcha 2026 abstracts read in full.',
        'No record of a peer-reviewed measurement audit of the Stats NZ work-related injury claims 2002-2025 release series was found in the searched indexes; this is worded as not found in searched indexes, not non-existence.'
    ],
    'notes': 'Web search on 2026-12-27 also returned the Stats NZ SIOI 2000-2025 correction notice (25 November 2026) reporting 2023 work-related fatalities undercounted by 12 and 2024 by 17 and removal of 2023 and 2024 SIOI releases; recorded in cache as context, not as a literature item.'
}

OUT.joinpath('stage1_statsnz_lit_search.json').write_text(json.dumps(lit, ensure_ascii=False, indent=1), encoding='utf-8')

rv = {
    'stage': '阶段1-B-工作相关索赔测量审计',
    'date': '2026-12-27',
    'journal_self_citations_SHAW': [
        {'doi': '10.1016/j.shaw.2026.07.005', 'first_author': 'Wangupadcha', 'year': 2026, 'title': 'Occupational Morbidity and Fatal Injuries in Thailand, 2007–2024: A Nationwide Time-trend Study Using Workers’ Compensation Records', 'reference_verify': 'VERIFIED', 'retraction_check': 'clear'},
        {'doi': '10.1016/j.shaw.2023.10.003', 'first_author': 'Kaur', 'year': 2023, 'title': 'Occupational Injuries Among Construction Workers by Age and Related Economic Loss: Findings From Ohio Workers\' Compensation, USA: 2007–2017', 'reference_verify': 'VERIFIED', 'retraction_check': 'clear'},
        {'doi': '10.1016/j.shaw.2020.01.004', 'first_author': 'Lucas', 'year': 2020, 'title': 'Using Workers\' Compensation Claims Data to Describe Nonfatal Injuries among Workers in Alaska', 'reference_verify': 'VERIFIED', 'retraction_check': 'clear'},
        {'doi': '10.1016/j.shaw.2026.05.002', 'first_author': 'Lee', 'year': 2026, 'title': 'Impact of the Serious Accidents Punishment Act on Occupational Injury Rates in Korea’s Manufacturing Sector: An Interrupted Time-Series Analysis', 'reference_verify': 'VERIFIED', 'retraction_check': 'clear'},
        {'doi': '10.1016/j.shaw.2022.09.003', 'first_author': 'Hauke', 'year': 2022, 'title': 'Trend Analysis by Risk Observation: How the German Statutory Accident Insurance Prepares for the Future in Occupational Safety and Health', 'reference_verify': 'VERIFIED', 'retraction_check': 'clear'},
        {'doi': '10.5491/shaw.2011.2.1.52', 'first_author': 'Kang', 'year': 2011, 'title': 'Occupational Injury Statistics in Korea', 'reference_verify': 'VERIFIED', 'retraction_check': 'clear'},
        {'doi': '10.5491/shaw.2011.2.2.148', 'first_author': 'Shin', 'year': 2011, 'title': 'Workers’ Compensation Insurance and Occupational Injuries', 'reference_verify': 'VERIFIED', 'retraction_check': 'clear'},
        {'doi': '10.1016/j.shaw.2020.05.003', 'first_author': 'Lee', 'year': 2020, 'title': 'Developing Concentration Index of Industrial and Occupational Accidents: The Case of European Countries', 'reference_verify': 'VERIFIED', 'retraction_check': 'clear'},
    ],
    'core_references': [
        {'id': 'PMID:18157189', 'first_author': 'Sultana', 'year': 2007, 'title': 'Non-fatal work-related motor vehicle traffic crash injuries in New Zealand: analysis of a national claims database', 'venue': 'New Zealand Medical Journal', 'status': 'verified via paper_get (Europe PMC, OpenAlex) and paper_search (PMID 18157189); reference_verify could not find title in Crossref/OpenAlex (NZMJ item lacks Crossref record) — not treated as fabricated; verified through PubMed/Europe PMC record'},
        {'doi': '10.5271/sjweh.882', 'first_author': "'t Mannetje", 'year': 2005, 'title': 'Quantitative estimates of work-related death, disease and injury in New Zealand', 'reference_verify': 'VERIFIED'},
        {'doi': '10.26635/6965.6878', 'first_author': 'Sampath', 'year': 2025, 'title': 'Trends in thoracic spine injury rates in New Zealand: an eleven-year (2013– 2023) analysis of ACC claims', 'reference_verify': 'VERIFIED'},
        {'doi': '10.1186/s40621-019-0193-z', 'first_author': 'Lilley', 'year': 2019, 'reference_verify': 'VERIFIED'},
        {'doi': '10.1136/jech-2024-222808', 'first_author': 'Akuhata', 'year': 2025, 'reference_verify': 'VERIFIED'},
        {'doi': '10.1186/s12891-022-06094-y', 'first_author': 'Laird', 'year': 2022, 'reference_verify': 'VERIFIED'},
        {'doi': '10.26635/6965.5821', 'first_author': 'Theadom', 'year': 2022, 'reference_verify': 'VERIFIED'},
        {'doi': '10.1177/20552076231176695', 'first_author': 'Di Donato', 'year': 2023, 'reference_verify': 'VERIFIED'},
        {'doi': '10.1186/s12889-023-15487-0', 'first_author': 'Kyung', 'year': 2023, 'reference_verify': 'VERIFIED'},
        {'doi': '10.26686/wgtn.17139905', 'first_author': 'Duncan', 'year': 2021, 'reference_verify': 'VERIFIED'},
        {'doi': '10.1136/OEM-2019-EPI.178', 'first_author': 'Khieu', 'year': 2019, 'reference_verify': 'VERIFIED'},
    ],
    'retraction_watch': {'dois': ['10.1016/j.shaw.2026.07.005', '10.1016/j.shaw.2023.10.003', '10.1016/j.shaw.2020.01.004', '10.1016/j.shaw.2026.05.002', '10.1016/j.shaw.2022.09.003', '10.5491/shaw.2011.2.1.52', '10.5491/shaw.2011.2.2.148', '10.1016/j.shaw.2020.05.003'], 'result': '0 changed', 'individual_checks': 'all 8 clear (Crossref has no registered update notice; clear is absence of evidence)'},
}
OUT.joinpath('stage1_statsnz_ref_verify.json').write_text(json.dumps(rv, ensure_ascii=False, indent=1), encoding='utf-8')
# fix the placeholder line
lit['other_nearby'] = [x for x in lit['other_nearby'] if 'placeholder removed' not in x.get('note', '')]
OUT.joinpath('stage1_statsnz_lit_search.json').write_text(json.dumps(lit, ensure_ascii=False, indent=1), encoding='utf-8')
print('written lit', len(lit['queries']), 'refs', len(rv['journal_self_citations_SHAW']), len(rv['core_references']))
