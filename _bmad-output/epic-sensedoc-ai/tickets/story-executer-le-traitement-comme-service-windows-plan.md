---
title: "Run processing as a Windows service"
type: feature
ticket: 3
created: '2026-12-12'
status: built
baseline_revision: 'redacted'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/epic-sensedoc-ai/tickets/story-executer-le-traitement-comme-service-windows.md
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/tickets/story-renommer-sur-place-apres-une-temporisation.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R1, R4, R5, R6, R7

**Problem:** SenseDoc AI runs only in the console, launched manually: nothing processes a PDF on arrival without an active session, or retries a failure (FR-6, FR-8, FR-10 to FR-12, FR-15). An occupied name fails the PDF instead of receiving a suffix (FR-9).

**Approach:** A Windows-independent service core (polling, arrival and retry deadlines, one PDF at a time, shutdown) calls the same graph as the console; a thin pywin32 wrapper installs and controls it on Windows. Publish chooses the first available name ` 2`, ` 3`, in both console and service. Story 3's requirements and verification cases are authoritative.

**Decision:** On December 12, 2026, the user selects a registry of processed PDFs: with separate directories, each published original is recorded (name, size, modification date) in a file in the output directory, and console and service subsequently skip it; a modified original is processed again. Without this, an original remaining in input would be processed on every rerun or restart, creating a suffixed duplicate.

## Boundaries & Constraints

**Always:** Graph, selection, OCR, analysis, chunking, naming, delay and in-place renaming from stories 1 to 7 unchanged, except collisions. No existing file overwritten; writing through a temporary file then renaming, so never a partial PDF under a published name. `gemini_min_call_interval_seconds` shared across all PDFs and retries. Console usable without service or pywin32. Tests without Windows, a network, key or real wait.

**Never:** Linux (P2), Rust, subfolders; parallel processing; attempt cap; avoiding repeated OCR on a page already processed with OCR (`_bmad-output/deferred-work.md`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R1 | Arrival delay | 5 s delay, controlled clock, PDF deposited | Nothing before detection + 5 s; published afterward | — |
| R1 | Two delays | 5 s then 10 s (two startups) | Processing after each delay | — |
| R1 | Missing delay | Key absent | Processed on detection | — |
| R1 | Polling | 2 s, then key absent | Detected at most 2 s, then 5 s after deposit | — |
| R1/R6 | Invalid configuration | `arrival_delay_seconds = -1`, `scan_interval_seconds = 0`, `retry_interval_seconds = "x"`, missing Gemini key | Refuses to start, no PDF processed | `service \| refus de démarrer : …` line |
| R1 | Existing PDFs | Two eligible + one dated at startup | Two published, dated skipped | — |
| R1 | Subfolder | PDF in `input/sub/` | Never processed | — |
| R1 | One PDF at a time | Two PDFs, 5 s publication delay | Second starts after first is published | — |
| R1 | Stop then resume | Stop during publication delay, restart | No output at shutdown; published after restart | — |
| R1 | In place | Input = output, `rapport.pdf` | Renamed with date, searchable; not reprocessed | — |
| R4 | Suffix | `nom.pdf`, `nom 2.pdf` present | Output `nom 3.pdf`, existing files intact (console and service) | — |
| R4 | Already processed | Separate directories, rerun or restart after publication | Original skipped, no Gemini call, no duplicate | `ignoré : déjà traité` |
| R4 | Modified original | Original replaced (different size or date) after publication | Processed again, suffixed output | — |
| R4 | In-place suffix | Input = output, occupied name | Original renamed `nom 2.pdf` | — |
| R4 | Interrupted write | `save` fails | No partial PDF, original intact | Failure logged |
| R4 | Periodic retry | A fails, B valid, retry 60 s | B published; A retried at 60 s | `A \| tentative 2` |
| R4 | Missing retry setting | Key absent | A retried only on restart | — |
| R4 | Unreadable | A unreadable then readable | Failure, then published on next attempt | — |
| R4 | PDF disappeared | A deleted or dated before retry | No further attempt | — |
| R5 | Log | Success, failure, retry | Startup, detection with scheduled time, failure, attempt 2, shutdown, timestamped | — |
| R7 | Parity | Same PDFs and responses, console then service | Same filenames, same text | — |

</frozen-after-approval>

## Code Map

- `src/sensedoc/cli.py` -- lines 22–61: extract configuration loading and validation into a reusable function (`load_settings(config_path)`), plus the three service keys validated like `publish_delay_seconds` (`scan` and `retry` strictly positive). Lines 74–80: extract single-PDF processing (`invoke` + error handling) shared with the service. Console output, code 2 and summary unchanged.
- `src/sensedoc/graph.py` -- `publish` (line 50) and `publish_in_place` (line 60): try `nom.pdf`, `nom 2.pdf`, `nom 3.pdf`… through `move` (which refuses to overwrite) and return the selected name; `publish_node` (line 247) updates `target` so Close logs the actual name; the “sortie déjà occupée” message disappears, as does `publish_in_place`'s `shortcut:`. `wait` (line 241): replace `time.sleep` with an injectable pause (`build_graph(..., pause=time.sleep)`) that the service makes interruptible.
- `src/sensedoc/graph.py` (registry) -- `sensedoc-traites.json` file in the output directory: `check_name` (line 138) skips an original whose name, size and modification date are recorded (“ignoré : déjà traité”); `publish_node` adds it after publication to separate directories (write through temporary file then `os.replace`). Unnecessary in place: the date prefix suffices.
- `src/sensedoc/service.py` (new) -- `Service(settings, graph)`: `tick(now)` scans the root (same filter as the console, line 72 of `cli.py`, plus date prefix through `naming.dated_name`), records detection, processes due PDFs one by one, schedules retry; `run(stop)` loops `tick` + `stop.wait(scan)`. Logging through the `sensedoc` logger and console's `sensedoc.log`.
- `src/sensedoc/winservice.py` (new) -- `win32serviceutil.ServiceFramework` class: `install --config <chemin>` stores the path (`SetServiceCustomOption`), `SvcDoRun` launches `run(stop)` in a thread, `SvcStop` sets the event. Imported only on Windows.
- `pyproject.toml` -- `pywin32; sys_platform == "win32"`.
- `tests/test_cli.py` -- lines 193 and 758: “occupied output” becomes a suffix. New `tests/test_service.py`: `tick` with controlled clock, fake Gemini and `test_cli.py` fixtures (`make_pdf`, fake Gemini).
- `config.example.toml`, `README.md`, `TEST-WINDOWS.md` -- three keys; installation, startup, shutdown, uninstallation; story's manual trial.

## Tasks & Acceptance

**Execution:**
- [x] `src/sensedoc/graph.py`, `tests/test_cli.py` -- collision suffixes, processed PDF registry, injectable pause -- R4 Suffix, Already processed, In place.
- [x] `src/sensedoc/cli.py` -- shared loading and single-PDF processing, three keys validated -- R1, R6.
- [x] `src/sensedoc/service.py`, `tests/test_service.py` -- service lifecycle, retry, log; every matrix row -- R1, R4, R5, R7.
- [x] `src/sensedoc/winservice.py`, `pyproject.toml` -- Windows wrapper -- R1 Installation, Stop.
- [x] `config.example.toml`, `README.md`, `TEST-WINDOWS.md` -- documentation -- story's “To do”.

**Acceptance Criteria:**
- R1: WHEN Windows requests shutdown, the system shall stop taking PDFs and interrupt the current delay without publishing.
- R1: The system shall run in the console without pywin32 installed.
- R5: IF configuration is invalid, THEN the system shall write the reason in `sensedoc.log` in the output directory if known, otherwise beside the configuration file, and in the Windows event log.
- R1 (manual trial): WHEN the user installs the service and closes their session, the system shall process a deposited PDF after the delay and allow stopping and restarting through `services.msc`.

## Implementation Notes

- `build_graph(..., pause=None)`: the pause is resolved at call time (`pause or time.sleep`) so existing tests replacing `sensedoc.graph.time` retain their controlled clock.
- `Service(settings, stop, pause)` builds the graph itself through `cli.build`, with an interruptible pause raising `Stopped` (“arrêt demandé”); `serve(config_path, stop)` loads configuration, logs a refusal then reraises the error, which `winservice` writes to the event log.
- Registry: the signature (size, `st_mtime_ns`) is taken in “Check name”, before reading, so an original still being copied is not recorded as processed. A registry write failure after publication is a warning, not a failure, to avoid triggering a retry and suffixed duplicate.
- `scan_interval_seconds`, `arrival_delay_seconds` and `retry_interval_seconds` are also checked by the console so the same configuration is valid or invalid for both.
- `winservice`: `install` requires `--config` (absolute path stored in `Parameters\config`), class registered as `sensedoc.winservice.SenseDocService`; pywin32 pinned at 312 like other dependencies. Not run outside Windows.

## Plan Change Log

## Review Triage Log

Pass 1 (quick) — high 0, medium 2, low 4, false 1, maybe-false 0; plus the BMAD journal.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| Retry dated from the start of `tick`, not failure: a long PDF may be retried on the next pass | medium | patch | Correct (`now` read before processing). `tick` reads the clock on failure; `test_retry_interval_counts_from_the_failure` test. |
| Damaged registry: obscure error on every PDF; `record` catches only `OSError`, published PDF counted as failed then duplicated | medium | patch | Correct. `read_registry` raises `ValueError` naming the file; `publish_node` catches `OSError` and `ValueError`; `test_damaged_registry_gives_a_clear_error` test. |
| Updating an existing installation: empty registry, previously published originals processed again with ` 2` duplicate | low | patch | Correct, once only. Warning in README and `TEST-WINDOWS.md`. |
| `refuse`: a log that cannot be opened masks the real reason | low | patch | Correct for a folder inaccessible to the service account. Ignore `OSError`, propagate the original error. |
| Service: `GEMINI_API_KEY` takes precedence over `gemini_api_key` | false | rejected | FR-16 gives environment variables precedence; story only says the user's account variable is invisible. |
| Forced stop during `publish_in_place`: searchable original not renamed, OCR repeated on restart | low | rejected | Requires stopping during the second between `os.replace` and renaming, after a 10 s grace period; substantial correction, nothing is lost. |
| BMAD journal not updated | low | patch | Entry written at presentation. |
| Registry never pruned, concurrent console + service writes unsafe, without `shortcut:` | low | patch | `shortcut:` comment added. |

## Design Notes

- Core testable without Windows: `tick(now)` receives time, tests advance it; only the pywin32 wrapper remains to be tested on Windows.
- Shutdown does not interrupt an in-flight Gemini call: the wrapper waits a few seconds then lets the process end; an interrupted PDF has published nothing (temporary only) and remains eligible.
- Failure memory in RAM: restarting clears it, providing retry on restart without a state file.

## Verification

**Commands:**
- `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests` -- expected: all tests pass (61 initially).

**Manual checks (if no CLI):**
- Story trial on Windows: installation, session closed, 10 s delay, deposit, stop and restart through `services.msc`, failed PDF retried, then the high-risk check (slow copy of a large PDF, computer restart during processing).
