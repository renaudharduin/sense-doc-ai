---
title: "Rename in place after a delay"
type: feature
ticket: 7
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
  - _bmad-output/epic-sensedoc-ai/tickets/story-renommer-sur-place-apres-une-temporisation.md
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R1, R5, R7

**Problem:** The command rejects an output directory identical to input and publishes as soon as the filename is generated; the user cannot rename PDFs in place or allow a delay before file creation (FR-18, FR-19).

**Approach:** Read an optional `publish_delay_seconds` key; a “Delay” node between Name and Publish waits this delay then checks that the original still exists. When input and output are the same directory, Publish updates the original with searchable text, then renames it to the generated filename. Story 7's requirements and verification cases are authoritative.

**Decision:** On December 10, 2026, the user chooses, for in-place renaming, to update the original then rename it, rather than create a new file then delete the original; a simple rename without an OCR layer is rejected.

**Decision:** On December 10, 2026, the user starts story 7 before story 6 despite the plan order (`after: [6]`): story 7 does not use chunking. Regression protection therefore covers stories 1, 2, 4 and 5.

## Boundaries & Constraints

**Always:** Analysis, normalization and naming rules from stories 4 and 5 unchanged; `gemini_min_call_interval_seconds` separate from the delay; no existing output overwritten; with separate directories, original intact; in-place, replace the original only once the searchable version is fully written, and never touch it if the generated name is already occupied. Tests without a network, key or real wait.

**Never:** Long text chunking and removal of the “texte tronqué” warning (story 6); delay between PDF arrival and processing (FR-12), collision suffixes ` 2`, ` 3` (FR-9), Windows service and recovery (story 3); parallel processing during a delay; avoiding repeated OCR on a page already processed with OCR (story to create with Sofia, see `_bmad-output/deferred-work.md`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R1 | Delay | 5 s delay, separate directories, controlled clock | No output during the 5 s wait after Name; output present afterward; original intact | — |
| R1 | Two delays | Same PDF, delay 5 then 10 | Wait 5 then 10 s, output after each | — |
| R1 | Zero or absent delay | 0, then missing key | No wait, publication as today | — |
| R1 | One PDF at a time | Two PDFs, 5 s delay | Second starts after first is published | — |
| R1 | Original disappeared | Original deleted during wait | PDF failed, no output | Log: original disappeared |
| R1 | Invalid delay | `-1`, `"cinq"`, `inf`, `true` | Code 2, no PDF processed, no Gemini call | Console message |
| R1 | In place | Input = output, `rapport.pdf` | `rapport.pdf` updated (searchable OCR text) then renamed `2026 03 15 rapport … .pdf`; `rapport.pdf` absent | — |
| R1 | No reprocessing | Rerun on this directory | Renamed PDF skipped (date prefix), no Gemini call | — |
| R1 | Occupied name | Input = output, generated name already present | Failure before any write; original and existing file intact | `sortie déjà occupée` |
| R1 | No partial PDF | Input = output, write fails | Original intact under its name, no partial file | Failure logged |
| R5 | Log | 5 s delay | One start and one end line for the delay, each with generated filename and delay | — |
| R7 | Regression protection | Story 1, 2, 4 and 5 tests | All pass | — |

</frozen-after-approval>

## Code Map

- `src/sensedoc/cli.py` -- lines 44–53: read `publish_delay_seconds` (default 0) and validate it like `interval` (line 48: not boolean, numeric, `0 <= x < inf`); line 52: require only that input exists, remove `source == output`. Line 64: pass `float(delay)` to `build_graph`. The `files` list is fixed before processing: a PDF renamed during the batch is not revisited.
- `src/sensedoc/graph.py` -- `build_graph` (line 93) receives `delay`; new `wait` node (“Delay”) between “Name” and “Publish” in `nodes` and edges (lines 215–228); `publish_node` (line 176): if `state["source"].parent == output`, reject an already-present generated filename, save the searchable version in a temporary file in the same folder, close the document (Windows refuses to replace an open file), replace the original with this temporary file (`os.replace`), then rename without overwriting (same mechanism as `publish`: `os.rename` on Windows, link then delete elsewhere); `close` (line 183): close only if `not document.is_closed`. `publish` (line 40) keeps atomic writing (temporary then link, `FileExistsError` if the name exists): no change.
- `config.example.toml` -- add commented `publish_delay_seconds`, with its effect on in-place renaming.
- `tests/test_cli.py` -- `run_batch` (line 109): `output_dir` parameter; a controlled clock replaces the node's `time.sleep`; `test_trace_lists_nodes_in_order_without_key_or_text` (line 357): add “Delay” between “Name” and “Publish”.
- `README.md` (lines 3, 21, 29, 33), `TEST-WINDOWS.md` (lines 66, 148, trial table) -- graph, identical directories allowed, key, log in input for in-place renaming, real trial.

## Tasks & Acceptance

**Execution:**
- [x] `src/sensedoc/cli.py` -- `publish_delay_seconds` key, identical directories accepted -- R1 Key, Invalid value, Same directory.
- [x] `src/sensedoc/graph.py` -- Delay node, update then in-place rename in Publish, tolerant closing in Close -- R1, R5.
- [x] `tests/test_cli.py` -- cover every matrix row with a controlled clock -- R7.
- [x] `config.example.toml`, `README.md`, `TEST-WINDOWS.md` -- documentation -- story's “To do”.

**Acceptance Criteria:**
- R1: WHEN the user changes `publish_delay_seconds`, the system shall apply the new delay on the next run.
- R1: WHILE a PDF is waiting through its delay, the system shall not call Gemini for any other PDF.
- R1: WHEN input and output differ, the system shall preserve the original intact.
- R5: The system shall write `sensedoc.log` in the output directory, therefore in input for in-place renaming, without processing it.
- R1 (manual trial): WHEN the user processes a PDF with input = output and a 10 s delay, the system shall retain the old name for 10 s after the generated-name line, then replace it, and not reprocess it on rerun.

## Implementation Notes

- The Delay start line is written by `step`, enriched with the delay and generated filename (`starts` table), rather than by the node itself: one `début` line per node, the graph trace remains paired.
- Renaming without overwriting is factored into `move` (`os.rename` on Windows, link then delete elsewhere), shared by `publish` and `publish_in_place`; `publish` behavior is unchanged.
- Tests replace the `time` module seen by `sensedoc.graph` (not global `time.sleep`): the Gemini pacing test keeps its real waits.
- 51 tests pass (43 + 8).

## Plan Change Log

## Review Triage Log

Pass 1 (quick) — high 0, medium 0, low 5, false 2, maybe-false 0.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| BMAD journal lacks implementation step | low | patch | Correct: entry written at presentation (step 5). |
| `publish_in_place`: a name appearing between the check and `move`, or a failed `move`, leaves the updated original under its old name, “sortie déjà occupée” message | low | patch | Real, but assumes a file created during publication; no loss (no overwrite, searchable file). Accepted by Design Notes; `shortcut:` comment added. |
| Huge finite delay (`1e300`) accepted then `OverflowError` in Delay | low | rejected | Real, but nobody sets a delay of that magnitude and correction adds a bound; each PDF fails cleanly, originals intact. |
| Design Notes contradict code (start line written by `step`) | false | rejected | Plan only, no code defect; note nevertheless aligned with code. |
| `starts` table for a single node | low | patch | Replaced by a one-line condition. |
| `TEST-WINDOWS.md` does not list “infinite” among invalid delays | low | patch | Added. |
| Story still lists story 6 in regression protection | false | rejected | Frozen plan decision (story 7 before 6); a build never writes the story: Sofia realigns it. |

## Design Notes

- A node rather than a hidden wait in Publish: delay appears in the graph trace, and the “original disappeared” failure has its own node. The `step` `début` line receives the delay and generated name for this node only, keeping a single start line per node; the `fin` line carries the result.
- In-place renaming = atomic original update (temporary then `os.replace`), then rename without overwriting. An interrupted write touches only the temporary file. If renaming fails after updating, the PDF fails under its old name, already searchable: nothing is lost; a rerun reprocesses it (unverified: OCR on a scan might then add a second text layer).
- Tests replace `time.sleep` with a function recording duration and folder state at wait time; only positive waits count (the Gemini client also calls `sleep(0)`).

## Verification

**Commands:**
- `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests` -- expected: all tests pass (43 initially, Tesseract installed).

**Manual checks (if no CLI):**
- Real Windows trial with Gemini: one PDF, input = output, `publish_delay_seconds = 10`; old name remains for 10 s after the generated-name line, then the new name appears; a rerun skips it.
