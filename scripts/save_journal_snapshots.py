# -*- coding: utf-8 -*-
import json, hashlib, time
from pathlib import Path
CACHE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache')
SRC = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz')

files = {}
files['shaw_aims_scope_snapshot.md'] = """# Safety and Health at Work - Aims and scope (ScienceDirect, read_page snapshot 2026-12-27)
URL: https://www.sciencedirect.com/journal/safety-and-health-at-work/about/aims-and-scope

Official peer-reviewed journal of Occupational Safety and Health Research Institute, Korea Occupational Safety and Health Agency.

Safety and Health at Work (SH@W) is an international, peer-reviewed, interdisciplinary journal published quarterly in English beginning in 2010. The journal is aimed at providing grounds for the exchange of ideas and data developed through research experience in the broad field of occupational health and safety. Articles may deal with scientific research to improve workers' health and safety by eliminating occupational accidents and diseases, pursuing a better working life, and creating a safe and comfortable working environment. The journal focuses primarily on original articles across the whole scope of occupational health and safety, but also welcomes up-to-date review papers and short communications and commentaries on urgent issues and case studies on unique epidemiological survey, methods of accident investigation, and analysis. High priority will be given to articles on occupational epidemiology, medicine, hygiene, toxicology, nursing and health services, work safety, ergonomics, work organization, engineering of safety (mechanical, electrical, chemical, and construction), safety management and policy, and studies related to economic evaluation and its social policy and organizational aspects. Its abbreviated title is Saf Health Work.
"""

files['shaw_guide_snapshot.md'] = """# Safety and Health at Work - Guide for Authors (ScienceDirect, read_page snapshot 2026-12-27)
URL: https://www.sciencedirect.com/journal/safety-and-health-at-work/publish/guide-for-authors

Journal: Safety and Health at Work, ISSN 2093-7911. Published quarterly (end of March, June, September, December) in English, beginning 2010.
Submission: Editorial Manager (https://www.editorialmanager.com/E-SHAW/default.aspx). Double blind review; preliminary editorial screening; three referees; peer review about 4-8 weeks. ORCID iD mandatory for all authors.
Types of Articles: editorials, commentaries, original articles, review articles, special articles, short communications, case reports, letter to the editor.
Original Articles: section headings format: title page; abstract and keywords; introduction; materials and methods; results; discussion; conclusions (if any); acknowledgements; references; and tables and figures.
Typical length: Up to 5,000 words including all text, abstract, figures, tables and references. A maximum of 5 figures is allowed.
Review Articles: abstract max 200 words; max 6,500 words; max 100 references, 5 figures, 10 tables.
Short Communications: unstructured abstract max 150 words; max 3,000 words, 20 references, 3 figures, 2 tables.
Editorial Policy: manuscripts cannot have been published previously, and are not being considered for publication by other journals including preprint. Original raw data must be available for review by the editorial board when required.
"""

files['aweh_about_snapshot.md'] = """# Annals of Work Exposures and Health - About the Journal (Oxford Academic, read_page snapshot 2026-12-27)
URL: https://academic.oup.com/annweh/pages/About

Annals of Work Exposures and Health is dedicated to presenting advances in exposure science supporting the recognition, quantification, and control of exposures at work, and epidemiological studies on their effects on human health and well-being. Key question applied to submissions: "Is this paper going to help readers better understand, quantify, and control conditions at work that adversely or positively affect health and well-being?"
Interests: quantification of work exposures; exposure-health relationships; populations at special risk; effectiveness of interventions; policies and management approaches; methodologies and mechanisms that underlie the quantification and/or control of exposure and risk.
Note: "we do not usually publish papers that simply report local conditions without generalizable results. We are also unlikely to publish reports on human health and well-being without information on the work exposure characteristics giving rise to the effects."
Metrics: 2025 Impact Factor 2.1; 5-year 2.3; Public, Environmental & Occupational Health 231/443; JCI 0.63.
"""

files['ijomeh_about_snapshot.md'] = """# International Journal of Occupational Medicine and Environmental Health - About the Journal (official site snapshot 2026-12-27)
URL: https://ijomeh.eu/About-the-Journal,119.html

Published since 1988, established by the Nofer Institute of Occupational Medicine (Lodz) and the Polish Society of Occupational Medicine. ISSN 1232-1087, eISSN 1896-494X.
"The Journal is dedicated to present the contemporary research in occupational and environmental health from all over the world. It publishes works concerning: occupational and environmental: medicine, epidemiology, hygiene and toxicology; work physiology and ergonomics, musculoskeletal problems; psychosocial factors at work, work-related mental problems, aging, work ability and return to work; working hours, shift work; reproductive factors and endocrine disruptors; radiation, ionizing and non-ionizing health effects; agricultural hazards; work safety and injury and occupational health service; climate change and its effects on health; omics, genetics and epigenetics in occupational and environmental health; health effects of exposure to nanoparticles and nanotechnology products; human biomarkers in occupational and environmental health, intervention studies, clinical sciences achievements with potential to improve occupational and environmental health."
Indexed among others: Web of Science Clarivate, Europe PubMed Central, DOAJ, CABI (CAB Abstracts, Global Health), EBSCO, CNKI Scholar. Open access model CC BY 4.0 from issue 4/2024.
Instructions for Authors: publishes original papers, review papers, case reports and letters to the editor; special preference to industrial hygiene, preventive medicine, diagnosis and treatment of occupational diseases, physiology and psychology of work, toxicological research; double-blind external review; APC PLN 5,670 / EUR 1,894 / USD 1,973 incl. 23% VAT (registry note 2026-12-27); main text <=30,000 characters; abstract <=300 words with four headings (Objectives, Material and Methods, Results, Conclusions); 6 MeSH keywords; Highlights 3-5 items <=85 characters; running title <=50 characters; <=30 references; <=6 tables; <=5 figures.
"""

rec = []
for name, txt in files.items():
    p = CACHE / name
    data = txt.encode('utf-8')
    p.write_bytes(data)
    rec.append({'file': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
(CACHE / 'journal_snapshots_manifest.json').write_text(json.dumps({'fetched_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'items': rec}, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(rec, indent=1))
