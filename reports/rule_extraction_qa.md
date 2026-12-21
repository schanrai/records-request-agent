# Rule extraction QA (milestone 1 gate)

**Date:** 2026-12-21  
**Question:** Is the current 164.524 rule table ready for milestone 2 (behavior contract)?  
**Verdict:** **PASS**

## What was run

```text
scripts/uv run pytest tests/unit -q
scripts/uv run ruff check .
scripts/uv run mypy src
```

(64 unit tests at sign-off.)

## Gate checklist (implementation plan §1)

| # | Gate | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Loader returns validated rows; empty table fails | Pass | `load_rule_tables` loads 17 + 2 cross-ref + 8 grounds; `test_tables_load_together_*`, `test_empty_rule_file_loads_no_rows`, `test_hipaa_access_table_loads_all_current_clauses` |
| 2 | Every `quote` verbatim in saved excerpt | Pass | `test_every_hipaa_access_quote_*`, `test_crossref_rule_quotes_*`, `test_every_denial_ground_quote_*` |
| 3 | `source_url` official sources only | Pass | `test_rule_row_rejects_unofficial_*`, `test_rule_row_accepts_an_ecfr_source`, denial ground URL test |
| 4 | Applies-on-this-day: `ACC-DEADLINE` through 2027-07-18; fixture 2026 row from compliance date | Pass | `test_current_deadline_row_stops_being_citable_on_2026_compliance_date`, `test_row_is_citable_from_the_compliance_date` (fixture). No production 15-day row (Decision 35). |
| 4a | Grounds, `grounds_listed`, `related_rows`, `cited_text` invariants | Pass | `test_denial_grounds_*`, `test_acc_right_*`, `test_every_related_row_id_exists_in_merged_rule_table`, `test_acc_right_grounds_not_listable_on_2026_rule_compliance_day`, review/process/denial-letter related_rows pins |
| 5 | pytest, Ruff, mypy | Pass | Commands above |
| 6 | This QA note | Pass | This file |

## Settlement docs

- Dates and eCFR amendment visibility: [rule_extraction.md](rule_extraction.md) (a)(b)(c)
- Excerpts: `ecfr_45_cfr_164.524.txt`, cross-ref 164.530 / 160.306, `federal_register_2026-23429_dates.txt`

## Deferred (not blocking milestone 2)

- **2026 rule row pass** (15-day deadline, 2026 extension, 164.525 fee notice, renumbered quotes): v2 before July 19, 2027 (Decision 35).
- **Local PRD section 8** schedule table sync with this plan (Claude Doc PRD sync separate).
- **Human sign-off** of every `requirement` is recorded in module 8 Decisions 28–34 and row review on 2026-12-20; no row reversals logged.

## Sign-off

**Accepted** by Sushi Chanrai on **2026-12-21**. Milestone 2 (behavior contract) may proceed.