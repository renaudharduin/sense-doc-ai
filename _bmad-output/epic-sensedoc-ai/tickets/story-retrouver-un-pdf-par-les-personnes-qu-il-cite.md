---
id: 4
type: story
title: "Find a PDF by the people it mentions"
parent: epic-sensedoc-ai
covers: [R2, R7]
okrs: []
invariants: []
context:
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/tickets/story-retrouver-un-pdf-par-auteur-theme-et-mots-cles.md
after: [2]
refined: true
hitl: false
risk: medium
---

# Find a PDF by the people it mentions

## Description

Follow-up to story 2: the single author becomes a list of people mentioned. The user runs the same command and finds a PDF by searching for one of the first names on their list that the document mentions.

## Requirements

### First name list

- **R2 — File:** The command must read the first name list from the file specified by the configuration's `names_file` key.
- **R2 — Format:** The first name file must describe each first name with a `[[name]]` table containing the `name` key.
- **R2 — Missing key:** IF the configuration does not contain `names_file`, THEN the command must exit with code 2 before processing.
- **R2 — Read only:** The command must never modify the first name file.
- **R2 — Update:** WHEN the user modifies the first name list, the command must apply the new version on the next run.

### Detecting people mentioned

- **R2 — Listed first names:** The command must search the text only for first names on the list.
- **R2 — Without Gemini:** The command must detect people mentioned without calling Gemini.
- **R2 — Case:** The command must recognize a listed first name regardless of its case in the text.
- **R2 — Written form:** The command must write each selected person exactly as written in the list.
- **R2 — All people:** WHEN several listed first names appear in the text, the command must include all of them, up to three.
- **R2 — Order:** The command must order selected people from most to least mentioned.
- **R2 — Tie:** WHEN two first names have the same number of mentions, the command must put the one appearing earliest first.
- **R2 — More than three:** WHEN more than three listed first names appear in the text, the command must select the three most mentioned.
- **R2 — No person:** IF no listed first name appears in the text, THEN the command must omit people from the filename.

### PDF filename

- **R2 — Structure:** WHEN a PDF's analysis is validated, the command must publish the PDF as `YYYY MM DD Firstname1 Firstname2 Firstname3 Topic1 Topic2 word1 word2 word3.pdf`.
- **R2 — Missing elements:** The command must omit every missing element from the filename.

### Reproducibility

- **R7 — Controlled responses:** Automated tests for people mentioned must run with controlled Gemini responses, without a network or API key.
- **R7 — Regression protection:** WHEN the rule for people mentioned is delivered, existing tests for topics, keywords, dates, OCR and the graph must pass.

## Invariants & Boundaries

- Must not change: topics, their dictionary, its enrichment and the case-insensitive comparison delivered in story 2.
- Must not change: the three keywords, Gemini analysis, its validation, targeted correction and pacing.
- Must not change: date precedence, OCR and its fallbacks delivered in story 1.
- Must not change: a first name is counted only as a whole word, as for authors in story 2.
- Must not change: originals remain intact and no existing output is overwritten.
- To do: rename `authors.toml` to `names.toml`, `authors_file` to `names_file` and `[[author]]` to `[[name]]`, without a `variants` key.
- To do: update configuration and list examples, `.gitignore`, the README and the Windows test guide.
- To do: adapt existing author tests to the new rule without removing their coverage of topics, keywords and dates.
- Out of scope: Windows service, collisions and recovery (story 3); general first name analysis.

## Verification

| Case | Input / condition | Expected observable output | Method |
| --- | --- | --- | --- |
| R2 one person | List `Paul`, `John`; text mentioning Paul once; controlled response `AI`, `économie`, three keywords | `2026 03 15 Paul AI économie inflation taux zone euro.pdf` | Automated test |
| R2 order | Paul mentioned once, John three times | `… John Paul AI …` | Automated test |
| R2 tie | Paul and John each mentioned twice, John first | `… John Paul …` | Automated test |
| R2 more than three | Four listed first names mentioned 4, 3, 2 and 1 times | The three most mentioned, in that order; the fourth absent | Automated test |
| R2 case | Text containing “paul” | `Paul` in the filename, written as in the list | Automated test |
| R2 not listed | Text mentioning only “Pierre”, absent from the list | No person; topics immediately after the date | Automated test |
| R2 whole word | Text containing only “Johnson” | No person | Automated test |
| R2 read only | Batch processing | `names.toml` identical before and after | Automated test (file comparison) |
| R2 update | Add `Marie` to the list, rerun | `Marie` recognized on the next run | Automated test |
| R2 missing key | Configuration with `authors_file` and without `names_file` | Code 2, no PDF processed | Automated test |
| R2 without Gemini | Captured request sent to Gemini | No listed first name requested from Gemini | Automated test (captured request) |
| R7 regression protection | Story 1 and 2 tests, adapted terminology | All pass | `python -m unittest` |

Verify: the user enters a few first names in `names.toml`, runs `sensedoc --config config.toml` on PDFs mentioning them, and finds each PDF in the file manager by searching for one of those first names.

## References

- parent — _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md, Requirements section (R2, R7)
- PRD — _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md, sections Rules and edge cases, Functional requirements (FR-2, FR-4), Validation and parity (People mentioned and topic variants)
- previous story — _bmad-output/epic-sensedoc-ai/tickets/story-retrouver-un-pdf-par-auteur-theme-et-mots-cles.md

## Notes

- Decision: On December 5, 2026, the user replaces the author with people mentioned. The list becomes `names.toml` (`names_file` key, one `[[name]]` table per first name, without variants), maintained only by the user. Only these first names are searched for. All people found appear in the filename, up to three, from most to least mentioned; ties use first occurrence. Case is ignored.
- Decision: On December 5, 2026, the user chooses a follow-up story rather than a revision of story 2 to make the change of direction after coding visible. Story 2 remains a record of what was delivered.
- Decision: On December 5, 2026, the user accepts the risk of false positives: a first name that is also a common word (“pierre”, “rose”, “will”) is counted because case is ignored.
- Assumption: A `[[name]]` table contains only `name`; another key, such as a former `variants`, is ignored.
- Risk: medium — a missing or extra person impairs search without losing the document; topics, keywords and dates remain covered by existing tests.
