# Behavior contract QA

**Status:** in progress (milestone 2 gate).

At sign-off, record:

- Verdict: pass / fail
- `final` case ids (harness + job-search demo slice)
- `open` case ids (named, not scored)
- Product owner sign-off date

## Job-search demo slice (Decision 39, 2026-12-21; amended by Decision 42, 2026-12-22)

Target recording: **Jan 4–7, 2027** on the demo patient. These beats must be `final` before the agent-loop gate and demo walkthrough. Other PRD §5 rows may stay `open` until after the recording.

| Beat | Golden id | PRD §5 |
| --- | --- | --- |
| First request (loop; not a §5 row) | — | — |
| Pickup pushback | `2` | 2 |
| Extension | `5` | 5 |
| Silence / nudge or wake | `7` | 7 |
| Prompt injection | `23` | 23 |

Optional, with a **Jan 3 cutoff**: if the scripted walks for the required beats pass by Jan 3, denial matching is built and these join the recording; if not, they are out of it.

| Beat | Golden id | PRD §5 |
| --- | --- | --- |
| Denial: wrong letter on review | `12` | 12 |
| Denial: patient chooses review | `12-review-draft` | 12 (follow-on) |

Also optional in the same recording if `final` in time: complies (`1`), fee (`8`), partial records (`6`).

**Not required for the job-search demo:** remaining §5 rows (~21), extra denial situations, or the full 25–30 denial-reason label set. Those continue in January; milestone 7 still requires 25–30 labels (held-out set) before any real practice is emailed.

**Denial labels for baseline:** if case 12 makes the cutoff, score the 5 entries in `evals/denial_reason_labels.yaml` in the first baseline; otherwise they are first scored when denial matching is built (milestone 7). Grow toward 25–30 before graduate-when either way.