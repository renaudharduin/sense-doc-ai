---
id: 3
type: story
title: "Run processing as a Windows service"
parent: epic-sensedoc-ai
covers: [R1, R4, R5, R6, R7]
okrs: []
invariants: []
context:
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/tickets/story-renommer-sur-place-apres-une-temporisation.md
after: [7]
refined: true
hitl: false
risk: high
---

# Run processing as a Windows service

## Description

The user installs SenseDoc AI as a Windows service: each PDF placed at the root of the input directory is processed by the same graph as the console, after the arrival delay, even without an active session. An occupied name receives a ` 2`, ` 3` suffix, in both console and service, and a failed PDF is retried at regular intervals and on restart.

## Requirements

### Service lifecycle

- **R1 — Installation:** The service must support installation, startup, shutdown and uninstallation through standard Windows tools.
- **R1 — Configuration:** At startup, the service must read the configuration file specified during installation.
- **R6 — Invalid configuration:** IF configuration is incomplete or invalid, THEN the service must log the error and refuse to start.
- **R1 — Without session:** The service must process PDFs without an active user session.
- **R1 — PDFs present at startup:** WHEN the service starts, it must handle eligible PDFs already present at the root of the input directory.
- **R1 — Arrival:** WHEN an eligible PDF arrives at the root of the input directory, the service must handle it without user action.
- **R1 — Polling:** The service must rescan the input directory every `scan_interval_seconds` seconds, read from configuration.
- **R1 — Missing polling setting:** WHEN configuration does not contain `scan_interval_seconds`, the service must rescan the directory every 5 seconds.
- **R1 — Invalid polling setting:** IF `scan_interval_seconds` is negative, zero, infinite or not a number, THEN the service must refuse to start.
- **R1 — Subfolders:** The service must ignore PDFs in input directory subfolders.
- **R1 — Arrival delay:** The service must read the arrival delay, in seconds, from the configuration's `arrival_delay_seconds` key.
- **R1 — Missing delay:** WHEN configuration does not contain `arrival_delay_seconds`, the service must process a PDF as soon as it is detected.
- **R1 — Invalid delay:** IF `arrival_delay_seconds` is negative, infinite or not a number, THEN the service must refuse to start.
- **R1 — No early start:** The service must start processing a PDF only after `arrival_delay_seconds` have elapsed since detection.
- **R1 — One PDF at a time:** The service must start the next PDF only after the current PDF finishes, including its delay.
- **R1 — Changed delay:** WHEN the user changes `arrival_delay_seconds`, the service must apply the new delay at its next restart.
- **R1 — Same graph:** The service must process each PDF with the console's graph, including delay before creation and in-place renaming.
- **R1 — Stop:** WHEN Windows requests shutdown, the service must stop without publishing the current PDF.
- **R1 — Interrupted PDF:** WHEN the service restarts, it must resume the PDF interrupted by shutdown if still eligible.

### Collisions (console and service)

- **R4 — Suffix:** IF the generated name already exists, THEN SenseDoc AI must publish under the first available name with a ` 2`, ` 3`, etc. suffix.
- **R4 — Existing files intact:** SenseDoc AI must leave intact files already occupying the generated name or its suffixes.
- **R4 — In place:** WHEN input and output are the same directory, SenseDoc AI must apply the same suffix rule to renaming.
- **R4 — No partial PDF:** IF the service stops during writing, THEN no partial PDF must appear under a published name.

### Failures and recovery

- **R4 — Unreadable:** IF a PDF cannot be read when due, for example while being copied, THEN the service must treat it as a failure.
- **R4 — Continue:** IF PDF processing fails without output, THEN the service must keep the original and continue with other PDFs.
- **R4 — Retry interval:** The service must read the interval between attempts, in seconds, from the configuration's `retry_interval_seconds` key.
- **R4 — Periodic retry:** WHEN `retry_interval_seconds` has elapsed since a still-eligible PDF failed, the service must retry processing it.
- **R4 — Missing retry setting:** WHEN configuration does not contain `retry_interval_seconds`, the service must retry failed PDFs only on restart.
- **R4 — Invalid retry setting:** IF `retry_interval_seconds` is negative, zero, infinite or not a number, THEN the service must refuse to start.
- **R4 — Restart:** WHEN the service restarts, it must retry still-eligible failed PDFs.
- **R4 — PDF disappeared:** IF a failed PDF no longer exists or has a date prefix, THEN the service must stop retrying it.
- **R4 — No cap:** The service must retry a persistently failing PDF at each interval without limiting the number of attempts.
- **R6 — Gemini key:** The service must read the Gemini key from `gemini_api_key` in its configuration file.

### Log

- **R5 — File:** The service must write its log to the same file and format as the console.
- **R5 — Lifecycle:** The service must log startup, shutdown and every refusal to start, with the time.
- **R5 — Detection:** The service must log each PDF detection with its name and scheduled processing time.
- **R5 — Attempt:** The service must log every new attempt with the PDF's name and attempt number.

### Reproducibility and parity

- **R7 — Tests without Windows:** Service lifecycle tests must run with a controlled clock and controlled Gemini responses, without Windows, a network or API key.
- **R7 — Parity:** WHEN the same PDFs and Gemini responses pass through console and service, published PDFs must have the same filename and text.
- **R7 — Regression protection:** WHEN the story is delivered, existing story 1, 2, 4, 5, 6 and 7 tests must pass, except collisions.

## Invariants & Boundaries

- Must not change: selection, OCR, analysis, chunking, recomposition and naming rules from stories 1 to 6.
- Must not change: delay before creation and in-place renaming from story 7, except collisions.
- Must not change: interval between Gemini calls (`gemini_min_call_interval_seconds`), shared across all PDFs and retries.
- Must not change: the console command remains usable alone, without an installed service.
- To do: add `arrival_delay_seconds`, `scan_interval_seconds` and `retry_interval_seconds` to the example configuration; describe service installation in the README and Windows test guide.
- Out of scope: Linux support (P2), Rust version, PDFs in subfolders.

## Verification

| Case | Input / condition | Expected observable output | Method |
| --- | --- | --- | --- |
| R1 arrival delay | Service started, 5 s delay, controlled clock, one PDF deposited | No processing before 5 s after detection; output published afterward | Automated test |
| R1 two delays | Same PDF, 5 s then 10 s delay | Processing starts after each delay, not before | Automated test |
| R1 missing delay | `arrival_delay_seconds` key absent | Process on detection | Automated test |
| R1 existing PDFs | Two eligible PDFs and a dated PDF present at startup | Both eligible PDFs published; dated PDF skipped | Automated test |
| R1 polling | `scan_interval_seconds` 2 s, then key absent, controlled clock | PDF detected at most 2 s, then 5 s after deposit | Automated test |
| R1 invalid polling | `scan_interval_seconds` 0, then `"vite"` | Refusal to start logged | Automated test |
| R1 one PDF at a time | Two PDFs deposited, 5 s publication delay | Second starts after first is published | Automated test (captured log) |
| R1 stop then resume | Stop during publication delay, then restart | No output at shutdown; PDF published after restart | Automated test |
| R1 subfolder | PDF deposited in a subfolder | No processing | Automated test |
| R1/R6 invalid configuration | Delay `-1`, `"cinq"`, missing Gemini key | Refusal to start logged; no PDF processed | Automated test |
| R1 in place | Service, input = output, `rapport.pdf` deposited | Searchable `YYYY MM DD … .pdf`; `rapport.pdf` absent; no reprocessing | Automated test |
| R4 console suffix | `nom.pdf` and `nom 2.pdf` present, generated name `nom.pdf` | Output `nom 3.pdf`; existing files intact | Automated test |
| R4 in-place suffix | Input = output, generated name occupied | Original renamed `nom 2.pdf`; existing file intact | Automated test |
| R4 stop during write | Simulated stop during saving | No partial PDF under a published name; original intact | Automated test |
| R4 periodic retry | PDF A fails, PDF B valid, interval 60 s, controlled clock | B published; A retried at 60 s, published if Gemini responds | Automated test |
| R4 missing retry | `retry_interval_seconds` key absent | A retried only on restart | Automated test |
| R4 unreadable | PDF unreadable when due, readable later | Failure logged; PDF published on next attempt | Automated test |
| R4 PDF disappeared | A deleted before its next attempt | No further attempt for A | Automated test |
| R5 log | One success, one failure, one retry | Startup, detection, failure, attempt 2 and shutdown logged, timestamped, with PDF | Automated test (captured log) |
| R7 parity | Same PDFs and responses through console then service | Same filenames, same text | Automated test |
| R1 Windows trial | Service installed, session closed, 10 s delay, real Gemini | Deposited PDF processed after 10 s; stop and restart through `services.msc`; failure retried | Manual trial |
| R7 regression protection | Story 1, 2, 4, 5, 6 and 7 tests | All pass, “occupied name” test replaced with suffix | `python -m unittest` |

Verify: the user installs the service, closes their session, deposits a PDF in input, sees its detection then processing after the configured delay in `sensedoc.log`, finds the named PDF, then stops and restarts the service through `services.msc`.

## References

- parent — _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md, Requirements section (R1, R4, R5, R6, R7) and Notes (December 6 decision on the three delays)
- PRD — _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md, sections Functional requirements (FR-6 to FR-13, FR-15) and Validation and parity (Retry on restart, Filename collision, Windows service and configuration, PDF arrival and configurable delay, Service logs)
- architecture — _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md, AD-1 (Windows service), AD-4 (preserve files), Logging section
- previous story — _bmad-output/epic-sensedoc-ai/tickets/story-renommer-sur-place-apres-une-temporisation.md

## Notes

- Decision: On December 12, 2026, the user applies ` 2`, ` 3` suffixes (FR-9) in console and service, including in-place renaming. Story 7's “occupied name → failure” rule is replaced.
- Decision: On December 12, 2026, the user makes `arrival_delay_seconds` optional: absent, it defaults to 0, like `publish_delay_seconds`.
- Decision: On December 12, 2026, the user sets retry pacing through `retry_interval_seconds`; absent, recovery occurs only on restart. This closes the epic's open question.
- Decision: On December 12, 2026, the user selects a native Windows service (pywin32). Their computer blocks unknown executables: the service host will probably require an administrator exception.
- Decision: On December 12, 2026, the user confirms that the service processes one PDF at a time; a PDF's publication delay holds up the next, as in the console.
- Decision: On December 12, 2026, the user makes input directory polling configurable (`scan_interval_seconds`). Arrival delay starts at detection. Default of 5 s proposed by Sofia.
- Decision: On December 12, 2026, the user confirms that a PDF unreadable when due, for example during copying, is a failure subject to periodic retry.
- Decision: On December 12, 2026, the user confirms no attempt cap; every attempt is logged and may consume Gemini calls.
- Decision: On December 12, 2026, the user confirms that the service reads the Gemini key from `gemini_api_key` in configuration; their account's `GEMINI_API_KEY` variable is not visible to the service account.
- Decision: On December 12, 2026, the user confirms that stopping during the publication delay or a Gemini call interrupts the current PDF; it remains eligible and resumes on restart.
- Risk: high — the service runs unattended on the user's originals; a suffix or recovery defect can overwrite or loop without being noticed. Additional risk check: on Windows, slowly copy a large PDF into input and restart the computer during processing, then check originals, outputs and log.
