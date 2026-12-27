# Corrections for `Latest_literature.pdf`

Checked on 2026-12-27 by an AI agent against the publishers' pages and arXiv, and against our code. The PDF was not edited.

## Fix
| Where | Now says | Should say |
|---|---|---|
| Sections 3.3 and 7 | The breaker halts on "a serious flag or a low trust score" | It halts on a serious detector flag. A trust floor is not yet set (D44) |
| Title and Section 6 | Trust score and breaker on/off test listed with no status | Add: the trust score is not yet evaluated; the breaker has been run on validation tables only |

## Better wording
- **Kumar's Gate (2.3).** "The Gate flagged every record violating a written rule, with no false positives (97.5% recall over all defects)." The misses were cases no rule can express. The labels came from the same rules.
- **AgentSpec (3.3).** Its example rules act before an action runs. Our breaker checks after a step and before saving.
- **Our rules (3.3).** They come from our oracle checks, so agreement with the oracle is partly by construction, and the answer key is not yet audited.

## Can be updated
- AgentSpec DOI 10.1145/3744916.3764546 and pages 2938-2950 are confirmed. Remove "to be confirmed".

## Still not verified
- Kumar's explanation that a baseline "went stale" (the fall to 22.2% is confirmed).
- AgentForesight's false-alarm rate: the paper text seen says 2.4%, press coverage 2.37%.
- That no journal paper exists on silent failures of LLM data-analysis agents.
- Whether the professor accepts an MDPI journal.
