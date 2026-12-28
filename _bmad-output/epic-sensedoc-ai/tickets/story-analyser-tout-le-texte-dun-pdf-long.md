---
id: 6
type: story
title: "Analyze all the text of a long PDF"
parent: epic-sensedoc-ai
covers: [R5, R6, R7]
okrs: []
invariants: []
context:
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/tickets/story-retrouver-un-pdf-par-une-liste-de-mots-cles-normalises.md
after: [5]
refined: true
hitl: false
risk: medium
---

# Analyze all the text of a long PDF

## Description

The user runs the same command on a long document: text beyond the configured limit is no longer truncated. It is analyzed in several Gemini calls whose keywords are recomposed into a single set before validation.

## Requirements

### Chunking

- **R6 — Short text:** WHEN a PDF's text fits within `gemini_max_text_chars`, the command must analyze it in a single call, as it does today.
- **R6 — Chunks:** WHEN text exceeds `gemini_max_text_chars`, the command must split it into chunks of at most `gemini_max_text_chars` characters.
- **R6 — All text:** The command must send every text character in a chunk, without truncation.
- **R6 — Split point:** The command must split a chunk at a space or line break, never in the middle of a word, except a word longer than the limit.
- **R6 — One call per chunk:** The command must send each chunk to Gemini in a separate analysis call, using the current prompts.
- **R6 — Changed limit:** WHEN the user changes `gemini_max_text_chars`, the command must apply the new limit on the next run.

### Recomposition

- **R6 — Single set:** WHEN all chunks have been analyzed, the command must recompose their keywords into a single list of one to five keywords.
- **R6 — Before validation:** The command must recompose keywords before validation, normalization and naming, which remain unchanged.
- **R6 — Recomposition call:** WHEN text has several chunks, the command must send Gemini the proposed keywords for each chunk, without the document, in a separate call.
- **R6 — Keyword selection:** The recomposition call must request one to five keywords representative of the whole document, from most to least important.
- **R6 — Short text without recomposition:** WHEN text fits into a single chunk, the command must not make a recomposition call.
- **R6 — Prompt:** The command must read the recomposition prompt from a `recompose` block in the prompt file containing `{proposed}`.
- **R6 — Missing prompt:** IF the `recompose` block is missing or does not contain `{proposed}`, THEN the command must exit with code 2 before processing.
- **R6 — Invalid recomposition:** IF the recomposition response is invalid, THEN targeted correction must request the field again using the first chunk, once only.

### Pacing, errors and log

- **R6 — Interval:** The command must respect `gemini_min_call_interval_seconds` between Gemini calls, including between two chunks of the same PDF.
- **R6 — Chunk failure:** IF a chunk analysis call or the recomposition call fails, THEN the command must mark the PDF as failed without publishing output.
- **R5 — Log:** The command must log each analysis call with its chunk number and the number of chunks.
- **R5 — Recomposition log:** The command must log the keywords retained by recomposition.
- **R5 — No more truncation:** The command must no longer write the “texte tronqué” warning.

### Reproducibility

- **R7 — Controlled responses:** Chunking and recomposition tests must run with controlled Gemini responses, without a network or API key.
- **R7 — Regression protection:** WHEN chunking is delivered, existing tests for dates, OCR, people mentioned, keywords and the graph must pass.

## Invariants & Boundaries

- Must not change: the Gemini client (transport and pacing) and existing prompt block contents; only the `recompose` block is added.
- Must not change: validation, targeted correction (one retry of invalid fields only) and the normalization call from story 5.
- Must not change: people mentioned and date, calculated by the command using all text.
- Must not change: originals remain intact and no existing output is overwritten.
- To do: add the `recompose` block to `prompts.example.toml`; update the README, Windows test guide and `gemini_max_text_chars` comment in the example configuration.
- Out of scope: in-place renaming and delay before creation (story 7); Windows service, collisions and recovery (story 3); quota refusal on a large request (finding from the [BMAD journal, milestone 14](../../../docs/journal-bmad.md#moment-14)).

## Verification

| Case | Input / condition | Expected observable output | Method |
| --- | --- | --- | --- |
| R6 short text | 100-character text, limit 1,000 | One analysis call, no recomposition call; filename unchanged from today | Automated test (captured requests) |
| R6 call count | 2,500-character text, limit 1,000 | Three analysis calls, one recomposition call, then normalization | Automated test (captured requests) |
| R6 recomposition without document | Same case | Recomposition request contains keywords from the three chunks and no text excerpt | Automated test (captured requests) |
| R6 all text | Same case | Concatenating sent chunks reproduces all text; no chunk exceeds 1,000 characters | Automated test |
| R6 split point | Chunk whose limit falls within a word | Word remains whole within one chunk | Automated test |
| R6 keyword from the end | Term present only in the final chunk; controlled responses: final chunk proposes it, recomposition retains it | Term appears in filename | Automated test |
| R6 at most five | Three chunks each proposing four distinct keywords; controlled recomposition with five | Filename carries those five keywords | Automated test |
| R6 missing prompt | Prompt file without `recompose` block | Code 2, no PDF processed | Automated test |
| R6 changed limit | Same text, limit 1,000 then 3,000 | Three calls, then one | Automated test |
| R6 interval | Three chunks, controlled interval | Each call waits the interval since the preceding call | Automated test (controlled clock) |
| R6 targeted correction | Invalid recomposition (no keyword) | A single field retry, using the first chunk | Automated test (captured requests) |
| R6 chunk failure | Second analysis call raises an error | PDF failed, no output, original intact | Automated test |
| R5 log | Text in three chunks | Three lines “morceau 1/3”, “2/3”, “3/3”, one recomposition line; no “texte tronqué” line | Automated test (captured log) |
| R6 corpus | The 14 test corpus PDFs truncated on December 6, with real Gemini | No truncation warning; log shows several calls per PDF | Manual trial |
| R7 regression protection | Story 1, 2, 4 and 5 tests | All pass | `python -m unittest` |

Verify: the user sets a small limit, runs `sensedoc --config config.toml` on a PDF whose topic appears only at the end, sees several numbered calls in the log and finds that topic in the filename.

## References

- parent — _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md, Requirements section (R5, R6, R7) and Notes (December 6 decision on truncation)
- PRD — _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md, sections Rules and edge cases (text longer than the limit), Functional requirements (FR-16, FR-17), Validation and parity (Long text)
- architecture — _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md, section Limiting Gemini call pacing
- previous story — _bmad-output/epic-sensedoc-ai/tickets/story-retrouver-un-pdf-par-une-liste-de-mots-cles-normalises.md
- [BMAD journal, milestone 12](../../../docs/journal-bmad.md#moment-12)

## Notes

- Decision: On December 6, 2026, the user selects a Gemini recomposition call without the document: it receives each chunk's keywords and chooses one to five keywords for the whole document. A local frequency rule is rejected. This call supplements analysis calls and normalization only for text with multiple chunks.
- Decision: On December 6, 2026, the user confirms that targeted correction, if recomposition is invalid, requests the field again using the first chunk without reanalyzing everything.
- Decision: On December 6, 2026, the user confirms that chunks are consecutive without overlap.
- Decision: On December 6, 2026, the user confirms that failure of a single chunk fails the entire PDF; no partial analysis is published.
- Risk: medium — poor recomposition produces a less precise filename without losing the document; the entire text remains searchable in the PDF.
