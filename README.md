# ServiceNow Incident SLA Analysis

**Business question:** Is the service desk meeting SLA where it matters most —
on Critical and High priority incidents — and where does the process break?

**Answer in one line:** No. Overall 63.4% of incidents met SLA, but Critical
incidents met SLA only **1.9%** of the time and High only **0.5%**, while Low
priority met it 84.1% of the time. The SLA system is inverted against priority.

![SLA met by priority](sla_by_priority.png)

## Data
Incident management process enriched event log, UCI Machine Learning
Repository, dataset 498 (CC BY 4.0): 141,712 events covering 24,918 incidents
from a real, anonymized ServiceNow instance (opened Feb 2016–Feb 2017).
Categories and people are anonymized labels, so findings are about process
patterns, not named teams. The raw CSV (44 MB) is not committed;
`analysis.py` downloads it from UCI on first run.

Citation: Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident management
process enriched event log* [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C57S4H

## Method
- The source is an **event log** (one row per state change, ~5.7 rows per
  incident), so analysis uses the **final event per incident**
  (`ROW_NUMBER()` window, tie-broken by modification count).
- Cleaning: `?` missing-value markers converted to NULL; dates converted
  from `d/m/Y H:M` to ISO during load.
- Headline numbers are produced by SQL (`queries.sql`) over SQLite;
  medians are computed in Python (SQLite has no median function).

## Findings
1. **SLA attainment is inverted against priority.** Critical 1.9% (270
   incidents), High 0.5% (408), Moderate 64.5% (23,466), Low 84.1% (774).
   Either Critical/High SLA targets are unrealistic, triage/escalation is
   too slow, or priority is assigned after the SLA clock has effectively
   already been lost. Any of the three needs management attention.
2. **Resolution time is also inverted.** Median resolution: Critical 80.2
   hours, High 38.2h, Moderate 21.5h, Low 5.0h. The most urgent work waits
   longest — consistent with complex incidents needing specialist/vendor
   input, but the gap is large enough to question queue discipline.
3. **Priority is compressed.** 94.2% of incidents are "3 - Moderate," so
   priority barely differentiates work. With almost everything Moderate,
   SLA reporting by priority hides risk instead of surfacing it.
4. **Category risk is concentrated.** Among large categories, Category 46
   (2,432 incidents, 48.4% SLA) and Category 23 (1,063, 52.5%) drag the
   average down, while Category 42 (3,558, 80.6%) performs well. Improvement
   effort should start with the large, low-SLA categories.
5. **Data quality limits reporting.** 1,556 closed incidents (6.2%) have no
   `resolved_at`, 14,213 events have no assignment group, and 5 events carry
   an invalid state code (-100). 275 incidents were reopened; one incident
   was reassigned 27 times (mean 0.94).

## Recommendations
- Review Critical/High SLA targets and the escalation path; a target met
  <2% of the time is not managing anything.
- Audit how priority is assigned — if 94% is Moderate, recalibrate
  impact/urgency mapping or add a true expedite lane.
- Root-cause Category 46 and 23 (largest low-SLA categories) before
  desk-wide initiatives.
- Make `resolved_at` and assignment group required fields; backfill or
  exclude the 6.2% missing-resolution records from SLA reporting explicitly.

## Run it
```bash
python3 analysis.py            # downloads data on first run, prints findings
python3 -m unittest -v         # unit tests for cleaning/final-event logic
```

## Background
Personal portfolio project (Dec 2026) connecting my FSU ITS Service Desk /
Salesforce internship experience to data analysis: SQL, data cleaning,
data-quality checks, and SLA/KPI reporting. Companion QA project:
github.com/manavikotwani/service-desk-qa-tracker
