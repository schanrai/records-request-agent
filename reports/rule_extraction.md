# Rule extraction

Settlement notes for milestone 1 (Decision 27). QA verdict:
[rule_extraction_qa.md](rule_extraction_qa.md).

## (a) Effective date vs compliance date (2026 final rule)

**Checked:** 2026-12-19  
**Source:** [federal_register_2026-23429_dates.txt](federal_register_2026-23429_dates.txt)

The Federal Register DATES section for document 2026-23429 (91 FR 74848,
published 2026-11-19) states: effective **January 19, 2027**; compliance
**July 19, 2027**.

v1 emails and evals use **current** 164.524 until compliance. Successor rows for
the 15-day deadline and related 2026 text are **v2** (Decision 35).

## (b) Which 164.524 text eCFR shows

**Checked:** 2026-12-19  
**eCFR compilation used:** Title 45, up to date as of 2026-12-17  
**Source excerpt:** [ecfr_45_cfr_164.524.txt](ecfr_45_cfr_164.524.txt)  
**Page:** https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-E/section-164.524

On 2026-12-19, eCFR showed the current 45 CFR 164.524 paragraph text. Under the section heading it printed: "Link to an amendment published at 91 FR 74965, Nov. 19, 2026." The paragraphs beneath that line were still the current rule, including the 30-day deadline in 164.524(b)(2) and the current numbering, such as the review paragraph at (d)(4). The 2026-11-19 and 2026-12-17 eCFR responses for this section were identical.

eCFR has not folded the 2026 amendment into the section text. Until it does, emails cite the current paragraph numbers.

This finding is dated. It can change when eCFR incorporates the amendment. Recheck the eCFR page before treating these paragraph numbers as still current.

## (c) Which deadline row applies on a given day

**Recorded:** 2026-12-19 (Decision 27); code in `RuleRow.may_be_cited_on` and
`cited_text` / `load_rule_tables`.

Each row has `compliance_date` (first day a draft may cite it) and optional
`citable_until` (last day). Current access and denial-ground rows use
`citable_until: 2027-07-18`. On **2027-07-19** and later, `cited_text` refuses
those rows until v2 adds successor rows with `compliance_date: 2027-07-19`.

The agent must choose row IDs for the request's era; deadline arithmetic uses
the row that was citable when the practice received the request (frozen on the
request in v2).

## Rule table files (current 164.524 pass)

| File | Rows |
| --- | --- |
| `rules/hipaa_access.yaml` | 17 (`ACC-*` for 164.524) |
| `rules/hipaa_rule_crossrefs.yaml` | 2 (164.530(d)(1), 160.306) |
| `rules/denial_grounds.yaml` | 8 (164.524(a)(2)-(3) grounds) |

Excerpts under `reports/ecfr_45_cfr_*.txt` and FR dates above.
