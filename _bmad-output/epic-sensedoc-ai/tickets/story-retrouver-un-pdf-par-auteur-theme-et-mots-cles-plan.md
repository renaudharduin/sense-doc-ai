---
title: "Semantic naming orchestrated by LangGraph and Gemini"
type: feature
ticket: 2
created: '2026-12-05'
status: done
baseline_revision: 'redacted'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/tickets/story-traiter-les-pdf-natifs-et-scannes-en-ligne-de-commande.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R2, R5, R6, R7

**Problem:** The command still names PDFs `YYYY MM DD source name.pdf`. The user cannot find them by author, topic or keywords.

**Approach:** Route every PDF through a LangGraph workflow reusing story 1's extraction, OCR, date and publication, adding Gemini analysis validated and corrected once, then constructing the semantic name. Story 2 requirements and verification cases are authoritative.

## Boundaries & Constraints

**Always:** Originals intact; no output overwritten; occupied output preserved and logged. Neither API key nor extracted text in logs. Author detected by counting variants, never by Gemini. Learned topics appended, existing lines intact. Tests without network or real key.

**Never:** Windows service, arrival delay, “Wait and check” node, suffixes ` 2` ` 3` and retries (story 3). Graph/single-call comparison (later story). Date clues from Gemini. Writing to the author list. Any new dependency other than `langgraph`: Gemini API calls use `urllib`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R2 | Full name | “P.” mentioned, response `artificial intelligence`, `économie`, three keywords | `2026 03 15 Paul AI économie inflation taux zone euro.pdf` | — |
| R2 | Multiple authors / tie | Paul ×1, Alice ×3; then 2–2 tie | `Alice`; then first to appear | — |
| R2 | No author, one topic, no topic | No person; one topic; zero topics | Missing elements omitted, single space between elements | — |
| R2 | New topic, case, empty file | `énergie` missing; `ai` for `AI`; empty file | Append and use; `AI` without addition; two additions | — |
| R2 | Characters | Keyword `a:b/c` | `a b c` | — |
| R6 | Targeted correction | First response empty topic; second valid | Only `themes` requested again, keywords preserved, PDF published | WARNING |
| R6 | Persistent failure / call error | Two invalid responses; HTTP 429 | No output, original intact, batch continues | ERROR |
| R6 | Pacing | Three PDFs including a retry, interval 1 s then 2 s | Starts separated by at least the interval | — |
| R6 | Missing key | No `GEMINI_API_KEY` | Code 2 before processing | Console message |
| R5 | Prefix / insufficient text | `2026 03 15 x.pdf`; OCR failure without native text | Closed without Gemini call | INFO / ERROR |
| R7 | Regression protection | Story 1 tests through graph | Same OCR, fallbacks and dates | — |

</frozen-after-approval>

## Code Map

- `src/sensedoc/cli.py` -- `main` reads config and loops over PDFs; `process` chains opening, `read_pdf`, `document_date`, name, `publish`. Reuse `dated_name`, `publish` and the forbidden-character regex. `process` is replaced by the graph.
- `src/sensedoc/pdf.py` -- `read_pdf`, `add_ocr`, `document_date`, `find_tessdata`: unchanged.
- `tests/test_cli.py` -- `BatchTest.run_batch` writes config; expected names derive from source names and must switch to semantic names.
- `pyproject.toml`, `config.example.toml`, `README.md`, `TEST-WINDOWS.md` -- dependency and new keys.

## Tasks & Acceptance

**Execution:**
- [x] `src/sensedoc/naming.py` -- create: author and topic loading, author detection, topic resolution and addition, name construction -- R2 rules testable without graph.
- [x] `src/sensedoc/gemini.py` -- create: `urllib` client to `{base_url}/models/{model}:generateContent`, enforced JSON response, global minimum interval, call and quota-refusal counters -- R6.
- [x] `src/sensedoc/graph.py` -- create: Check name → Extract → OCR → Analyze → Validate → Correct → Name → Publish → Close; shared logging wrapper; every error leads to Close -- R5, R6.
- [x] `src/sensedoc/cli.py` -- read new keys, require the key, invoke the graph, display and log calls, refusals and duration -- R6, R7.
- [x] `pyproject.toml`, `config.example.toml`, `authors.example.toml`, `themes.example.toml` -- `langgraph` dependency and examples.
- [x] `tests/test_cli.py`, `tests/test_naming.py` -- simulated Gemini; adapt story 1 tests; cover the matrix.
- [x] `README.md`, `TEST-WINDOWS.md` -- Gemini and dictionary configuration.

**Acceptance Criteria:**
- R5: WHEN a PDF is processed, the log shall contain the start and end of every executed node, in order.
- R7: WHEN the command finishes, the console shall display Gemini call count, quota-refusal count and elapsed time.

## Implementation Notes

- `dated_name` and the forbidden-character regex move to `naming.py`, `publish` to `graph.py`; `process` disappears. The regex reused from story 1 also converts hyphens and underscores to spaces, in keywords and topics alike.
- The Extract node opens the PDF and measures native text; the OCR node calls unchanged `read_pdf`, which rereads native text with OCR.
- A non-JSON response or wrongly typed field invalidates affected fields: Validate requests correction; if both fields are wrong, both are requested again. An empty topic list is valid.
- Author counting ignores case, matches whole words and handles longest variants first; the reference form counts as a variant.
- `authors_file`, `themes_file` and `gemini_model` are required (otherwise code 2); `gemini_base_url` defaults to the public API and `gemini_min_call_interval_seconds` to 0.
- The key is sent in the `x-goog-api-key` header, never in the URL or logs.

## Plan Change Log

## Review Triage Log

Pass 1, quick lens — high 0, medium 3, low 5, false 0, maybe-false 0; one rejected (journal, outside code).

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| BMAD journal not completed | — | rejected | Non-code file; completed by orchestrator (entry 51). |
| UTF-8 BOM in TOML edited on Windows | medium | patch | `tomllib` rejected BOM; read as `utf-8-sig`, test added. |
| PDF without text sent to Gemini | medium | patch | Without OCR warning, empty text → invented name; stop with “insufficient text” without a call, test added. |
| 200 response without text did not trigger correction | medium | patch | `generate` returns `""` → `{}` → correction. |
| DEL in learned topic made TOML invalid | low | patch | Escaped as `\u007f`, test added. |
| Empty `gemini_base_url`, `nan`/`inf` interval accepted | low | patch | Rejected with code 2. |
| Document not closed on extraction failure | low | patch | Close on this path. |
| Potentially unstable pacing test | low | patch | `last_start` taken immediately before `urlopen`. |
| “Non-JSON response” branch untested | low | patch | Raw response `Raw("pas du json")` in test. |

## Design Notes

- TOML formats: `[[author]] name = "Paul"`, `variants = ["P."]`; `[[theme]] name = "AI"`, `synonyms = ["artificial intelligence"]`. An addition writes `\n[[theme]]\nname = "énergie"\n` at the end of the file.
- Expected Gemini response: `{"themes": [...], "keywords": [...]}`. Correction requests only the faulty field and merges.
- Graph state keeps the PyMuPDF document open; no checkpointer.
- Shortcut: text sent to Gemini is truncated to 20,000 characters for the free offering.
- New keys: `authors_file`, `themes_file`, `gemini_model`, `gemini_base_url`, `gemini_min_call_interval_seconds`.

First names in these scenarios are fictional.

## Verification

**Commands:**
- `python -m unittest discover -s tests -v` -- expected: all tests pass without network.

**Manual checks (if no CLI):**
- Gemini demonstration on three to five public corpus PDFs with a real key: names reviewed, added topics reviewed, counters displayed.
