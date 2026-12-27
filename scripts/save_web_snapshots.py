# -*- coding: utf-8 -*-
"""Save DataInfo+ read_page/web_fetch text snapshots into _cache and record SHA-256.
Text below is copied from the tool results fetched on 2026-12-27 (read_page/web_fetch through Firecrawl
when direct requests returned HTTP 403). Snapshots are stored for hash freezing, not re-typeset.
"""
import json, hashlib, time
from pathlib import Path
OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')
CACHE = OUT / '_cache'

snaps = {}

snaps['datainfo_wri_2025_datacollection.md'] = """# Work-related injury claims 2025 data collection (DataInfo+, fetched 2026-12-27 via web_fetch)
URL: https://datainfoplus.stats.govt.nz/item/nz.govt.stats/66423ce2-bc7b-434b-8989-1b5d5bdbcb7d/3

## Methodology

### Reference period

This release contains provisional statistics for work-related claims for injuries in the 2025 calendar year. It also includes final statistics for injuries in the 2024 calendar year. Both these are as reported by 28 July 2026.

### Data sources

Data on claims for work-related injuries is from the Accident Compensation Corporation (ACC). All claims are included under the calendar year when the injury occurred. 2025 figures are provisional; final figures for 2025 will be published in 2027. Claims for fatal work-related injuries can take up to two years to be finalised. Figures for the number of full-time equivalent (FTEs) are sourced from the Household Labour Force Survey (HLFS) and are used to calculate incidence rates. We also refer to figures from the 2023 Census and the HLFS within the release.

### Comparability with previous work-related claims releases

Due to various updates and revisions to the work-related claims data, we advise using the most recent publication.

#### Household labour force survey redevelopment

The Household Labour Force Survey (HLFS) was redeveloped in 2016. Due to the HLFS redevelopment, caution should be used when comparing rates from before the redevelopment with rates after the redevelopment. See the HLFS redevelopment effect on incidence rates item for more information.

## Information

Revision 3 | 2026-09-18T00:31:30.2230000Z
"""

snaps['datainfo_data_quality_general.md'] = """# Injury Statistics - Data Quality General Information (DataInfo+, fetched 2026-12-27 via web_fetch)
URL: https://datainfoplus.stats.govt.nz/item/nz.govt.stats/a13d3952-4d5c-4677-9908-3de016e99066/26
Revision 26 | 2026-01-14T06:13:16.3470000Z

## Data sources
Data on claims for work-related injuries is from the Accident Compensation Corporation (ACC). All claims are included under the calendar year when the injury occurred. The most recent year's figures are provisional at the time of release and may be updated in later releases. Claims for fatal work-related injuries can take up to two years to be finalised. Figures for the number of full-time equivalent (FTEs) are sourced from the Household Labour Force Survey (HLFS) and are used to calculate incidence rates. We also refer to figures from the 2023 Census and the HLFS within the release.

## Accuracy of the data
### Accredited Employers Programme (AEP) claims
To increase the accuracy of work-related injury statistics, we include AEP claims in this release. Before 2015 we excluded them because of data quality issues. However, this resulted in undercounting, as AEP claims are a substantial proportion of work-related claims.
There are known data quality issues with these types of claims and we are working with ACC to review this to improve future submissions from accredited employers.

### Age
Age specifies an injured person's age at date of injury. We group data on work-related injuries for people aged 14 years and under into 'other and unspecified'. In previous years, claims by people aged 14 and under were less than 1 percent of total claims.

### Body site of injury reporting
The body site of the injury for claims submitted through AEP is categorised as 'Unobtainable' for 2012-15 due to data quality issues.

### Claims involving treatment at hospital emergency departments
Treatment lasting less than three hours, and provided at a hospital emergency department (ED), is bulk funded by ACC directly to the district health boards and is not recorded as individual claims. As a result, claims involving treatment at the ED for less than three hours are not included in this release.

### Ethnic group reporting
Ethnic group reporting uses 'total response' for both the number of claims and the number of FTEs. Up to three separate ethnic groups can be reported for each claim. Any further ethnic groups reported are put in the 'other' ethnicity category. The ethnicity of people who submitted a claim through AEP is categorised as 'Not specified' due to data quality issues.

### Fatal claims
Fatal accidents are referred to Coronial Services. The cause of death is official only when the coroner publishes their finding, which can take up to two years. A fatal claim in 2019 may therefore only be finalised in 2021; it will only be included in the 2019 statistics if the claim was finalised in time for reporting to Stats NZ.

### Full-time equivalent employees (FTEs)
Because we derive FTE numbers from a sample survey (the HLFS), they are subject to both sampling and non-sampling error, and should therefore be seen as indicative rather than definitive.

### 2023 Census of Population and Dwellings and 2023 post-enumeration survey and incidence rates
On 30 June 2023, population estimates based on the 2023 Census were released. National population estimates were revised for the years ended 2018-23.

### HLFS population rebase and incidence rates
In 2016, the HLFS was redeveloped. In 2016, we backdated incidence rates for 2002 to 2015 to capture improvements made to FTE estimates from the HLFS redevelopment. In 2017, the 2016 FTE number was affected by the redeveloped questionnaire being in the field for the first time (for the June 2016 quarter). In 2018, the 2017 FTE number was affected by the redeveloped questionnaire being in the field for the full year.
On 2 July 2025, the HLFS underwent a population rebase based on the 2023 Census of Population and Dwellings and 2023 post-enumeration survey. Estimates for the years ended 2018-2025 have been revised. The new FTE estimates from the HLFS resulted in revisions to incidence rates back to 2018 for the release in December 2025. Rates of work-related injuries during this period may have changed as a result of this rebase.

### Industry incidence rates
Due to variation within the data, we do not currently recommend using HLFS industry estimates below Level 1 ANZSIC. This is why we do not currently produce rates for agriculture, forestry, and fishing as separate industries. Estimates of employment by industry are not benchmarked against any other real-world population estimates.

### Type of injury reporting
The type of injury for claims submitted through AEP has been categorised as 'Other and undefined' for 2012-14 due to data quality issues.

### Percentages
All percentages are calculated from unrounded data with the exception of percentages for fatal claims, which are calculated from rounded data.

### Rounding
All fatal claim counts in the tables are randomly rounded using the standard Stats NZ random rounding to base 3 method. Non-fatal claim counts are rounded to the nearest hundred. Rounding may result in totals disagreeing slightly with the total of individual items shown in the tables.

### Final figures
In this release, claims are included in the tables under the calendar year in which the injury occurred. For final figures, claims are only included if they were accepted by 20 June 2025. Claims for fatal work-related injuries can take up to two years to be finalised.

## Consistency with other periods or datasets
### Error in previously released data
ACC Accredited Employers Programme claim information was added into the injury data - work-related claims releases from 2015. In 2018, an error was found where claims made under the AEP incorrectly included non-accepted claims. The inclusion of these non-accepted claims caused the total number of claims made per year to be over counted by approximately 2.6% on average each year. This impacted the previous releases: Injury statistics - work-related claims: 2016 (published 31 August 2017), 2015 (28 November 2016), and 2014 (15 October 2015).
The data has been revised and corrected for the injury data - work related claims: 2017 release. Consequently, the trend data reported in these tables have been updated and are now different to data previously published. As a result, we do not recommend comparing the results from Injury statistics - work-related claims: 2017 release with any previous releases.

### Comparability with previous work-related claims releases
Due to including AEP claims, introduced in 2015, and the HLFS rebase and HLFS restructure, we do not recommend comparing the results from this release with any work-related claims releases published before October 2015. Comparisons between this release and the 2016 release are meaningful. However, please consider that injury type and body site of injury data is now available in 2002-11 for accredited employers and may affect comparisons of these estimates. Caution also needs to be used when comparing 2016 rates backwards due to the HLFS development.

### Comparability with the serious injury outcome indicators
The work-related fatalities published in the SIOI release include work-related fatalities notified to WorkSafe New Zealand or those for which an ACC claim was made. This release publishes fatal data for single years, but uses random rounding on all numbers.

## Interpreting the data
### Counting claims vs counting injuries
The data in this release is for claims for work-related injuries, and is not a definitive count of all work-related injuries. This is because not all work-related injuries result in a claim to ACC. As for fatal injuries, the statistics in this release are not a definitive count of work-related fatalities. Firstly, not all fatal work-related injuries are the subject of claims to ACC. Secondly, in this release fatal work-related injuries are counted in the year that the injury took place and are not included in the count of work-related fatalities for the year of death of the injured person.

## Period-specific information
### Reference period
This release contains provisional statistics for work-related claims for injuries in the 2024 calendar year. It also includes final statistics for injuries in the 2023 calendar year. Both of these are as reported by 20 June 2025.

### Changes since the last release
### Improved data quality for type of injury and body site of injury
In 2018, there is improved data quality for Accredited Employers Programme (AEP) claims in two measures: type of injury and body site of the injury. Previously, all AEP data was recorded as 'Other and undefined' for type of injury and 'Unobtainable' for body site of the injury, due to data quality issues. Now AEP data is included in the breakdowns for type of injury and body site of injury for 2002-11 and 2015-2017. For 2012-14, this data is still not available and claims from AEP are recorded as 'Other and undefined' and 'Unobtainable', respectively.

### Change in age category
The category of '65 years and older' has been split into two categories: '65-74 years old' and '75 years and older'.

### Experimental industry tables
Previous releases have only reported industry data in trend tables from 2009 onwards. This is because in 2008 ACC changed its industry classification codes from ANZSIC 1996 to ANZSIC 2006. As a result, industry data was not comparable between these time periods. In 2018, an experimental series for work-related claims by industry for the Injury statistics - work-related claims: 2017 - trends tables for 2002-17 has been introduced. Industry Classification Unit (CU) is used by ACC for insurance purposes. A concordance was used to approximate ANZSIC06 industry codes from industry classification units for years 2002-2008. This concordance was developed by ACC in 2017. Using this approach industry could be mapped to ANZSIC 2006 V1. This was deemed to be the most appropriate, as it was the most consistent with current industry codes: one industry varied by 9%, five by +/- 1%, and figures were the same for thirteen of the nineteen industries. While this table provides a more complete time-series of work-related claims by industry, Stats NZ advise not to compare this experimental table to the original industry data presented.
"""

snaps['datainfo_wri_2025_dataset.md'] = """# Work-related injury claims 2025 (DataInfo+ dataset page, fetched 2026-12-27 via read_page)
URL: https://datainfoplus.stats.govt.nz/item/nz.govt.stats/038ee9fe-b021-4159-b67b-85539ff07c24

Study Title: Work-related injury claims 2025
Creator: Accident Compensation Corporation (ACC)
Publisher: Statistics New Zealand
Universe: Work-related injury claims population
Subjects: Injury, Health
Keywords: Injuries, Work-related injury, Serious, Fatal, Occupational Accidents, Injury prevention
Metadata Packages: Work-related injury claims metadata package; Work-related injury claims 2025 metadata
Series: Work-related injury claims (efab8226-45b2-4484-8da6-ef420fcf26bd)
History: Revision 12 | 2026-09-21T00:21:18Z; Revision 10 | 2026-09-17T20:40:29Z
"""

snaps['datainfo_wri_concept.md'] = """# Work-related injury claims (DataInfo+ series page, fetched 2026-12-27 via read_page)
URL: https://datainfoplus.stats.govt.nz/item/nz.govt.stats/efab8226-45b2-4484-8da6-ef420fcf26bd/77

Title: Work-related injury claims
Creator: Accident Compensation Corporation (ACC); Publisher: Statistics New Zealand
Abstract: The work-related injury claims information release provide annual statistics of work-related injury claims. Each report provides provisional figures for the current year, and final figures for the previous year. The figures presented are for claims that are accepted by the Accident Compensation Corporation (ACC) for work-related injury. The statistics are based on one claim for each person for each injury event. The information in each release covers all claims for work-related injury, including claims involving entitlement payments and claims for fatal injuries. Each annual release provides commentary on the number and incidence rate (measured as the number of claims per 1,000 full-time equivalent employees (FTEs)) of injuries. The data in the information release is not a definitive count of all work-related injury because not all injuries result in a claim to ACC.
Purpose: provides detailed information about work-related injury claims in New Zealand on an annual basis. Used for research purposes, to inform policy and also to monitor injury prevention initiatives at a national level.
Frequency: Annual
Studies: 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025
Data sources: ACC claims; all claims included under the calendar year when the injury occurred; figures provisional for one year, becoming final after two years (e.g. 2019 figures provisional in 2020 release, final in 2021). Fatal claims up to two years to finalise. AEP claims included from 2015. FTEs from HLFS.
Accuracy: Age -> 14 and under grouped into 'other and unspecified'. ED treatment <3 hours bulk funded and not recorded as individual claims. Ethnicity total response, AEP ethnicity 'Not specified'. Fatal claims referred to Coroners Court up to two years. FTE from sample survey. Industry rates below Level 1 ANZSIC not recommended. Occupation incidence rates are not available (ACC NZSCO 1998 vs Stats NZ ANZSCO 2006). Percentages from unrounded data except fatal claims. Fatal counts random rounded to base 3; non-fatal rounded to nearest 100.
History: Revision 77 | 2026-09-21T00:21:18Z; 75 | 2026-09-17T20:40:29Z; 65 | 2025-10-05T22:44:53Z; 61 | 2024-09-23T19:55:52Z; 60 | 2023-09-24T18:04:31Z; 56 | 2022-08-17T18:53:58Z; 52 | 2022-02-13T21:46:30Z; 45 | 2021-11-29T22:34:15Z
"""

rec = []
for name, txt in snaps.items():
    p = CACHE / name
    data = txt.encode('utf-8')
    p.write_bytes(data)
    rec.append({'file': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'source': 'web_fetch/read_page snapshot (Firecrawl), direct requests HTTP 403'})
(CACHE / 'datainfo_snapshots_manifest.json').write_text(json.dumps({'fetched_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'items': rec}, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(rec, indent=1))
