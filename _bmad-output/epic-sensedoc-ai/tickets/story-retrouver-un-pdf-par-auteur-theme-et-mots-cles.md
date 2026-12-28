---
id: 2
type: story
title: "Find a PDF by author, topic and keywords"
parent: epic-sensedoc-ai
covers: [R2, R5, R6, R7]
okrs: []
invariants: []
context:
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/tickets/story-traiter-les-pdf-natifs-et-scannes-en-ligne-de-commande.md
after: [1]
refined: true
hitl: false
risk: high
---

# Find a PDF by author, topic and keywords

## Description

The user runs the same command and obtains PDFs named by date, author, topics and keywords. LangGraph orchestrates story 1's processing and Gemini analysis in the console. The Windows service remains in story 3.

## Requirements

### Semantic name

- **R2 — Structure:** WHEN PDF analysis is validated, the command must publish the PDF as `YYYY MM DD Author Topic1 Topic2 word1 word2 word3.pdf`.
- **R2 — Separator:** The command must separate every filename element with a single space.
- **R2 — Date:** The command must determine the date using the precedence delivered by story 1.
- **R2 — Author:** WHEN a listed person's variant appears in the text, the command must write the reference form after the date.
- **R2 — Multiple authors:** WHEN several listed people appear in the text, the command must select the most frequent across all variants.
- **R2 — Tie:** WHEN two listed people have equal frequency, the command must select the one appearing first.
- **R2 — No author:** IF no listed person appears in the text, THEN the command must omit the author from the name.
- **R2 — Topics:** The command must write at most two topics, dominant first.
- **R2 — Synonyms:** WHEN Gemini returns a dictionary synonym, the command must write the reference term.
- **R2 — Known topics:** Analysis must send Gemini dictionary topics and their synonyms.
- **R2 — Mapping:** Analysis must ask Gemini to map a synonym of a known topic to that topic rather than create a new one.
- **R2 — New topic:** WHEN Gemini proposes a topic missing from the dictionary, the command must add it to the topics file.
- **R2 — Immediate use:** WHEN the command adds a new topic, it must use it in the current PDF's name.
- **R2 — Comparison:** The command must compare topics and synonyms without regard to case.
- **R2 — User entries:** The command must append new topics without modifying existing lines.
- **R2 — Empty dictionary:** WHEN the topics file is empty, the command must name the PDF using topics proposed by Gemini.
- **R2 — Keywords:** The command must write exactly three free keywords after topics.
- **R2 — Characters:** The command must replace any character forbidden in Windows filenames with a space.
- **R2 — Dictionaries:** WHEN the user changes the author list or topics file, the command must apply the new version on the next run.

### Analysis, validation and retry

- **R6 — Configuration:** The command must read the Gemini base URL and model from TOML configuration.
- **R6 — Key:** The command must read the API key from the `GEMINI_API_KEY` environment variable.
- **R6 — Validation:** WHEN Gemini responds, the Validate node must check format, at most two topics and three keywords.
- **R6 — Targeted correction:** IF a field is invalid or missing, THEN the graph must request only that field from Gemini again, once.
- **R6 — Preservation:** WHEN correction succeeds, the graph must preserve already valid fields from the first response.
- **R6 — Persistent failure:** IF the response remains invalid after correction, THEN the command must log the failure, produce no output and continue the batch.
- **R6 — Call error:** IF a Gemini call fails, THEN the command must log the error, produce no output and continue the batch.
- **R6 — Pacing:** The Gemini client must separate request starts by at least `gemini_min_call_interval_seconds`, including retries and subsequent PDFs.

### Graph and logging

- **R5 — Nodes:** The command must process each PDF through Check name, Extract, OCR, Analyze, Validate, Correct, Name, Publish, Close.
- **R5 — Prefix:** WHEN a name starts with `YYYY MM DD`, the graph must close this PDF without calling Gemini.
- **R5 — Insufficient text:** IF OCR fails and native text is insufficient, THEN the graph must close this PDF without calling Gemini.
- **R5 — Trace:** Each node must log its start and end with time, run identifier, PDF, node, duration and result.
- **R5 — Levels:** The graph must log retries or fallbacks at `WARNING` and failures at `ERROR`.
- **R5 — Confidentiality:** The command must write neither the API key nor extracted text in logs.

### Reproducibility and demonstration

- **R7 — Controlled responses:** Automated tests must replace Gemini with controlled responses, without a network or API key.
- **R7 — Regression protection:** WHEN the command uses LangGraph, story 1 scenarios must produce the same OCR, fallbacks and dates.
- **R7 — Demonstration:** WHEN the Gemini demonstration processes public corpus PDFs, the command must record call count, duration and quota refusals.

## Invariants & Boundaries

- Must not change: originals remain intact in input and no existing output is overwritten (story 1, AD-4).
- Must not change: occupied output paths remain preserved and logged. Suffixes ` 2`, ` 3` arrive in story 3.
- Out of scope: comparing the graph with a single call (later story).
- Out of scope: Windows service, “Wait and check” node, arrival delay and retries (story 3).

First names in these scenarios are fictional.

## Verification

| Case | Input / condition | Expected observable output | Method |
| --- | --- | --- | --- |
| R2 full name | Text mentioning “P.” (Paul variant), controlled response `artificial intelligence`, `économie`, three keywords | `2026 03 15 Paul AI économie inflation taux zone euro.pdf` | Automated test |
| R2 multiple authors | Paul mentioned once, Alice three times | Author `Alice` | Automated test |
| R2 tie | Two people mentioned twice each | First to appear in the text | Automated test |
| R2 no author | No listed person | Name without author, topics immediately after date | Automated test |
| R2 single topic | Response with one topic | Name with one topic, then three keywords | Automated test |
| R2 characters | Keyword containing `:` or `/` | Character replaced by a space | Automated test |
| R2 dictionary | Add a variant, rerun | Variant yields reference form | Automated test |
| R2 new topic | Controlled response with missing topic, `énergie` | Name containing `énergie`; `énergie` appended; existing lines and comments unchanged | Automated test (before/after file comparison) |
| R2 case | Dictionary `AI`, response `ai` | Name containing `AI`, no file addition | Automated test |
| R2 empty dictionary | Empty topics file, two proposed topics | Name with both topics, both appended | Automated test |
| R2 mapping | Request sent to Gemini | Contains known topics, synonyms and mapping instruction | Automated test (captured request) |
| R6 correction | First response: topic outside dictionary; second: valid topic | Only one field requested again, first response's keywords preserved, PDF published | Automated test |
| R6 persistent failure | Two invalid responses | No output, original intact, next PDF processed, `ERROR` log | Automated test |
| R6 call error | Simulated client error (quota) | No output, batch continues, error logged | Automated test |
| R6 pacing | Three PDFs including a retry, interval 1 s then 2 s | Starts separated by at least 1 s, then 2 s | Automated test (measured clock) |
| R5 prefix | `2026 03 15 rapport.pdf` | Skipped, zero Gemini calls | Automated test |
| R5 trace | A success and retry followed by failure | Logs reconstruct nodes in order, without key or text | Automated test + log review |
| R7 regression protection | Story 1 tests | All pass through graph | `python -m unittest` |
| R7 demonstration | Three to five public corpus PDFs, real key | Report: calls, duration, quota refusals | Manual demonstration |

Verify: the user runs `sensedoc --config config.toml` with a Gemini key on a few public corpus PDFs, finds each in the file manager by author or topic, and reads executed nodes in `sensedoc.log`.

## References

- parent — _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md, Requirements section
- PRD — _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md, Rules and edge cases, Functional requirements sections (FR-2, FR-3, FR-4, FR-11)
- architecture — _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md, Technical workflow, Standard logging, Rate limiting, AD-2, AD-3 sections (draft)
- previous story — _bmad-output/epic-sensedoc-ai/tickets/story-traiter-les-pdf-natifs-et-scannes-en-ligne-de-commande.md

## Notes

- Decision: On December 5, 2026, the user confirms the author list and variants are in a user-maintained TOML file. The command detects the author by counting these variants in extracted text. Gemini does not select the author: the rule is objective and verifiable.
- Decision: On December 5, 2026, the user confirms that if no topic is relevant, both are omitted and the name retains date, optional author and three keywords.
- Decision: On December 5, 2026, the user confirms the author list and topic dictionary are TOML files whose paths appear in configuration.
- Decision: On December 5, 2026, the user clarifies that SenseDoc AI builds its own topic dictionary, which the user also populates for guidance. A Gemini-proposed topic missing from the dictionary is added and used immediately. Gemini receives known topics to map synonyms to existing topics. Learned and user topics share one TOML file; SenseDoc AI appends without modifying existing lines.
- Decision: The author list remains maintained by the user alone; SenseDoc AI does not extend it.
- Decision: On December 5, 2026, the user confirms Gemini is a prerequisite: if `GEMINI_API_KEY` is absent, the command stops with code 2 before any processing.
- Decision: On December 5, 2026, the user confirms the date remains determined by the command (story 1). Gemini date clues are out of scope.
- Decision: On December 5, 2026, the user defers comparison of the graph and a single Gemini call to a later story. This story delivers only the graph.
- Decision: On December 5, 2026, the user chooses not to limit name length for now. A limit will be added if a real PDF exceeds a Windows path's 260 characters.
- Check beyond criteria (high risk): manually review names produced by the Gemini demonstration and topics added to the file, noting misleading names or duplicates.
- Risk: high — a misleading name causes a document to be lost; a retry must never overwrite an already valid field.
