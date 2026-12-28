---
title: "Analyze all the text of a long PDF"
type: feature
ticket: 6
created: '2026-12-10'
status: built
baseline_revision: 'redacted'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/epic-sensedoc-ai/tickets/story-analyser-tout-le-texte-dun-pdf-long.md
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R5, R6, R7

**Problem:** Beyond `gemini_max_text_chars`, text sent to Gemini is truncated: the end of a long document never influences its keywords (14 corpus PDFs truncated on December 6).

**Approach:** Split text into chunks of at most `gemini_max_text_chars` characters, without overlap or split words, and analyze each chunk in a separate call using the current prompts. A “Recompose” node between Analyze and Validate sends Gemini each chunk's keywords without the document and retains one to five; Validate, Correct, Normalize and Name follow unchanged. Story 6's requirements and verification cases are authoritative.

**Decision:** On December 10, 2026, the user chooses to ignore keywords from a chunk whose response has no valid keywords (unreadable JSON, empty list, more than five), with a log warning, and recompose from the other chunks; if no chunk is valid, no recomposition call, and Validate triggers correction on the first chunk.

**Decision:** On December 10, 2026, story 6 is built after story 7 (in-place renaming and delay, delivered); regression protection also covers story 7.

## Boundaries & Constraints

**Always:** Gemini client (transport, pacing) and existing prompt blocks unchanged; only the mandatory `recompose` block with `{proposed}` is added. Validation, targeted correction (one retry of invalid fields only), normalization, people mentioned and date (calculated from all text) unchanged. Text fitting the limit: one analysis call, no recomposition call. Originals intact, no output overwritten, story 7 delay and in-place renaming unchanged. Tests without a network, key or real wait.

**Never:** Overlapping chunks; local frequency-based recomposition rule; published partial analysis; quota refusal on a large request (finding from the [BMAD journal, milestone 14](../../../docs/journal-bmad.md#moment-14)); OCR of pages already processed with OCR (`_bmad-output/deferred-work.md`); Windows service, collisions, recovery (story 3).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R6 | Short text | 100 characters, limit 1,000 | One analysis call, no recomposition call; filename identical to today | — |
| R6 | Call count | 2,500 characters, limit 1,000 | Three analysis calls, one recomposition call, then normalization | — |
| R6 | Recomposition without document | Same case | Recomposition request contains keywords from all three chunks, no text excerpt | — |
| R6 | All text | Same case | Sent chunks concatenated reproduce all text; none exceeds 1,000 characters | — |
| R6 | Split point | Limit falling within a word | Word remains whole within one chunk; a word longer than the limit is split at the limit | — |
| R6 | Keyword from the end | Term only in the final chunk, proposed by it and retained by recomposition | Term appears in filename | — |
| R6 | At most five | Three chunks with four distinct keywords; recomposition with five | Filename carries those five keywords | — |
| R6 | Missing prompt | Prompt file without `recompose`, or without `{proposed}` | Code 2, no PDF processed | Console message |
| R6 | Changed limit | Same text, limit 1,000 then 3,000 | Three analysis calls, then one | — |
| R6 | Interval | Three chunks, controlled interval | Each call waits the interval since the preceding call | — |
| R6 | Targeted correction | Invalid recomposition (no keyword) | A single field retry, using the first chunk | Still invalid: failure |
| R6 | Invalid chunk | Second of three chunks without valid keywords | Recomposition using keywords from chunks 1 and 3 only; “morceau 2/3” warning in log | No valid chunk: no recomposition, correction using the first chunk |
| R6 | Chunk failure | Second analysis call raises an error | PDF failed, no output, original intact | Log: error |
| R5 | Log | Text in three chunks | Lines “morceau 1/3”, “2/3”, “3/3”, one recomposition line with retained keywords; no “texte tronqué” line | — |
| R7 | Regression protection | Story 1, 2, 4, 5 and 7 tests | All pass | — |

</frozen-after-approval>

## Code Map

- `src/sensedoc/graph.py`
  - `PROMPT_VARIABLES` (line 23): add `"recompose": ("{proposed}",)`; `load_prompts` (line 76) already raises `ValueError` → code 2.
  - New module-level function `chunks(text, limit) -> list[str]`: split immediately after the final space or line break before the limit, otherwise at the limit; `"".join(chunks(...)) == text`.
  - `State` (line 26): `proposals: list` field (keywords for each chunk).
  - `analyse` (lines 152–157): one call per chunk; one log line per call (`morceau i/n`) written in the node; single chunk → `analysis` as today; multiple chunks → `proposals` (valid lists only, possibly empty) and empty `analysis` until recomposition; a chunk whose response is invalid (`valid`) is discarded with a warning in its log line. Remove `shortcut:` and the “texte tronqué” warning.
  - New “Recompose” node (`recompose`) between “Analyze” and “Validate” in `nodes` and edges (lines 249–264): without `proposals`, “un seul morceau” and no call; otherwise one call using `prompts["recompose"]`, using only valid lists (`valid`), no call if none is valid, and `{proposed}` replaced with the JSON of per-chunk lists; `analysis` = parsed response; log “retenus : …”.
  - `correct` (lines 167–172): `prompt(chunks(text, max_text)[0], invalid, prompts)` instead of `text[:max_text]`.
  - `step`, `then`, `after_validation`, `normalise`, `name`, `wait`, `publish_node`: unchanged.
- `prompts.example.toml` -- `recompose` block: JSON object `{"keywords": [...]}`, one to five keywords representative of the whole document, from most to least important, chosen from proposed keywords per chunk; header comment updated.
- `config.example.toml` (line 15) -- `gemini_max_text_chars` comment: chunk size, no more truncation.
- `tests/test_cli.py` -- replace `test_text_beyond_max_text_chars_is_not_sent` (line 447); `test_trace_lists_nodes_in_order_without_key_or_text`: “Recompose” after “Analyze”; handwritten test prompts (lines 496–497, 507+): add a `recompose` block; controlled clock for the interval by replacing `time` in `sensedoc.gemini`, as in `sensedoc.graph` for story 7.
- `README.md` (lines 3, 29), `TEST-WINDOWS.md` -- graph, `recompose` block, chunking, trial on the corpus's 14 truncated PDFs.

## Tasks & Acceptance

**Execution:**
- [x] `src/sensedoc/graph.py` -- `chunks`, per-chunk analysis, Recompose node, correction using the first chunk, mandatory `recompose` block -- R6, R5.
- [x] `prompts.example.toml`, `config.example.toml` -- `recompose` block, limit comment -- R6 Prompt.
- [x] `tests/test_cli.py` -- cover each matrix row -- R7.
- [x] `README.md`, `TEST-WINDOWS.md` -- documentation -- story's “To do”.

**Acceptance Criteria:**
- R6: The system shall send every text character in exactly one chunk.
- R6: WHERE text has several chunks, the system shall recompose keywords before validation, normalization and naming.
- R6: The system shall calculate people mentioned and date from all text, regardless of chunk count.
- R6 (manual trial): WHEN the user processes the 14 corpus PDFs truncated on December 6 using real Gemini, the system shall write no truncation warnings and log several calls per PDF.

## Implementation Notes

- Analyze writes one `morceau i/n` line per call, including `morceau 1/1` for short text; a discarded chunk is logged as WARNING (`mots-clés invalides : écartés`). Recompose logs `un seul morceau`, `aucun morceau valide : rien à recomposer` (WARNING), `réponse invalide` (WARNING) or `retenus : …`.
- A controlled `sensedoc.gemini` clock is installed in `run_batch` for all tests: the former pacing test no longer actually waits (the suite drops from about 20 s to 2 s), its assertions are unchanged.
- Whitespace chunks: `read_pdf` joins pages with a line break, so the final chunk sometimes consists only of separators; Analyze sends and counts only non-whitespace chunks (`chunks` unchanged). A failing chunk call writes `morceau i/n | erreur : …` before the node fails.

## Plan Change Log

## Review Triage Log

Pass 1 (quick) — high 0, medium 1, low 4, false 0, maybe-false 0.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| BMAD journal lacks implementation step | low | patch | Correct: entry written at presentation (step 5). |
| Failed chunk call without a `morceau i/n` line | low | patch | Real: exception propagates before the line is written; log does not identify which chunk failed (R5). Numbered error line added, test extended. |
| Final chunk containing only spaces or line breaks sent to Gemini | medium | patch | Real and common: `read_pdf` joins pages with `\n` and page text often ends with a line break; an extra call and interval, misleading warning, possible keywords without text. Only nonempty chunks are analyzed; test added. |
| Recomposition may return a term no chunk proposed | low | patch | Possible if Gemini deviates from the prompt; the story only requests a choice “from” proposals and normalization follows. No filter added; `shortcut:` comment on this limitation. |
| “Changed limit” test ordered 3,000 then 1,000 | low | rejected | Same behavior verified (one call, then three); order makes no difference. |

## Design Notes

- Split point: `cut = max(text.rfind(" ", 0, limit), text.rfind("\n", 0, limit)) + 1`, or `limit` if there is no separator; the separator remains at the end of the chunk, enabling exact text reconstruction.
- “Recompose” is an always-present node that does nothing for a single chunk, like “Normalize” with an empty list: the graph trace remains the same for all PDFs.
- The log line per call is written by the node itself: a node has a single start/end pair, while Analyze makes several calls.

## Verification

**Commands:**
- `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests` -- expected: all tests pass (51 initially).
- `git grep -n "tronqué" -- src tests README.md config.example.toml` -- expected: no occurrence.

**Manual checks (if no CLI):**
- Real Gemini trial on the 14 corpus PDFs truncated on December 6: no truncation warning, several numbered calls per PDF.
