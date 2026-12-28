---
id: 5
type: story
title: "Find a PDF by a list of normalized keywords"
parent: epic-sensedoc-ai
covers: [R2, R7]
okrs: []
invariants: []
context:
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/tickets/story-retrouver-un-pdf-par-les-personnes-qu-il-cite.md
after: [4]
refined: true
hitl: false
risk: medium
---

# Find a PDF by a list of normalized keywords

## Description

Follow-up to stories 2 and 4: topics and free keywords give way to a single list of normalized keywords that grows as PDFs are processed. The user runs the same command and finds documents of the same kind under the same keywords.

## Requirements

### Keyword list

- **R2 — File:** The command must read the keyword list from the file specified by the configuration's `keywords_file` key.
- **R2 — Format:** The keyword file must describe each keyword with a `[[keyword]]` table containing the `name` key and an optional `synonyms` list.
- **R2 — Missing key:** IF the configuration does not contain `keywords_file`, THEN the command must exit with code 2 before processing.
- **R2 — Update:** WHEN the user modifies the keyword list, the command must apply the new version on the next run.

### Analysis and normalization

- **R2 — Count:** The command must request one to five keywords from Gemini based on the content, from most to least important.
- **R2 — Out of bounds:** IF Gemini's response contains no keywords or more than five, THEN the command must request that field again once, as for any invalid response.
- **R2 — Known keywords:** The command must send known keywords and their synonyms to Gemini in a second call, with proposed keywords and without the document; only a known keyword or synonym can replace a proposal.
- **R2 — Relevance:** The first call must request keywords from the document alone, without the known keyword list.
- **R2 — Synonym:** WHEN Gemini proposes a synonym of a known keyword, regardless of case, the command must write the known keyword without adding an entry.
- **R2 — New keyword:** WHEN Gemini proposes an unknown keyword, the command must append it to the file, without modifying existing lines, and use it immediately.
- **R2 — User-maintained synonyms:** The command must never add a synonym to the list.

### Removing topics

- **R2 — No topics:** The command must no longer read a topic dictionary or request topics from Gemini.
- **R2 — Prompts:** The prompt file must no longer contain a `themes` block; the `normalize` block must contain `{known}` and `{proposed}`.

### PDF filename

- **R2 — Structure:** WHEN a PDF's analysis is validated, the command must publish the PDF as `YYYY MM DD Firstname1 Firstname2 Firstname3 word1 word2 word3 word4 word5.pdf`.
- **R2 — Missing elements:** The command must omit every missing element from the filename.

### Reproducibility

- **R7 — Controlled responses:** Automated keyword tests must run with controlled Gemini responses, without a network or API key.
- **R7 — Regression protection:** WHEN the single list is delivered, existing tests for people mentioned, dates, OCR, prompts and the graph must pass.

## Invariants & Boundaries

- Must not change: people mentioned, delivered in story 4.
- Must not change: validation, targeted correction and Gemini call pacing; configurable URL, model, key and prompts.
- Must not change: date precedence, OCR and its fallbacks delivered in story 1.
- Must not change: originals remain intact and no existing output is overwritten.
- To do: remove `themes_file`, `themes.example.toml` and the prompts' `themes` block; keep `keywords_file` and `keywords.example.toml`.
- To do: update configuration and prompt examples, `.gitignore`, the README and Windows test guide.
- To do: adapt topic tests to keywords without losing coverage of synonyms, case and appending to the file.
- Out of scope: Windows service, collisions and recovery (story 3); coverage of text sent to Gemini, repeated OCR on a page already processed with OCR, and the date of quoted text (findings from journal entry 61, to be planned separately).

## Verification

| Case | Input / condition | Expected observable output | Method |
| --- | --- | --- | --- |
| R2 full name | List with `inflation` (synonym `hausse des prix`); text mentioning Paul; controlled response `Hausse des prix`, `taux`, `zone euro`, `AI`, `économie` | `2026 03 15 Paul inflation taux zone euro AI économie.pdf` | Automated test |
| R2 synonym and case | Same case | `inflation` written, no entry added for `Hausse des prix` | Automated test (file comparison) |
| R2 new keyword | Same case | `taux`, `zone euro`, `AI` and `économie` appended, existing lines intact | Automated test |
| R2 single keyword | Controlled response with one keyword | Filename with the date and that keyword | Automated test |
| R2 out of bounds | Response with six keywords, then three | Only one field requested again; filename with all three | Automated test |
| R2 known keywords | Captured requests | The first does not contain the list; the second contains the list, its synonyms and proposed keywords without the document; no topics requested | Automated test (captured requests) |
| R2 missing key | Configuration without `keywords_file` | Code 2, no PDF processed | Automated test |
| R2 prompt without `{known}` | `normalize` block without `{known}` | Code 2, no PDF processed | Automated test |
| R2 relevance | Test corpus (74 public PDFs), with real Gemini | Berkshire Hathaway annual letters share keywords; AI papers reuse none of them | Manual trial |
| R7 regression protection | Adapted story 1, 2 and 4 tests | All pass | `python -m unittest` |

Verify: the user runs `sensedoc --config config.toml` on two documents of the same kind and one on another subject, then finds the first two under the same keywords and checks that the third does not reuse them.

## References

- parent — _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md, Requirements section (R2, R7)
- PRD — _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md, sections Rules and edge cases, Functional requirements (FR-3, FR-4), Validation and parity (Normalized keywords)
- previous story — _bmad-output/epic-sensedoc-ai/tickets/story-retrouver-un-pdf-par-les-personnes-qu-il-cite.md
- [BMAD journal, milestone 11](../../../docs/journal-bmad.md#moment-11)

## Notes

- Decision: On December 6, 2026, the user replaces topics and free keywords with a single normalized keyword list: up to five in the filename, from most to least important. SenseDoc AI adds new keywords; the user alone maintains synonyms. The topic dictionary is removed without migration.
- Decision: On December 6, 2026, a follow-up story rather than a revision of stories 2 and 4, closed or under review, as with story 4.
- Assumption: An old `themes_file` still present in the configuration is ignored without error.
- Assumption: The uncommitted code from entry 60 (keyword dictionary alongside topics) is the starting point.
- Risk: medium — a poorly chosen keyword impairs search without losing the document; bias toward the known list is checked through a real trial.
- Decision: On December 6, 2026, after the real trial, the user chooses two calls: Gemini selects keywords without seeing the list, then a second call without the document maps them to the list. With the list in the same call as the document, Gemini returned only the keyword learned from the previous document, unrelated to the document being processed, regardless of model and wording.
