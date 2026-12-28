---
id: 7
type: story
title: "Rename in place after a delay"
parent: epic-sensedoc-ai
covers: [R1, R5, R7]
okrs: []
invariants: []
context:
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md
  - _bmad-output/epic-sensedoc-ai/tickets/story-analyser-tout-le-texte-dun-pdf-long.md
after: [6]
refined: true
hitl: false
risk: medium
---

# Rename in place after a delay

## Description

The user chooses the same input and output directory: after the configured delay, counted from the generated filename, the searchable PDF replaces the original under that name and is not reprocessed on the next run. The delay also applies when directories differ.

## Requirements

### Delay before creation

- **R1 — Key:** The command must read the delay before creation, in seconds, from the configuration's `publish_delay_seconds` key.
- **R1 — Missing key:** WHEN the configuration does not contain `publish_delay_seconds`, the command must publish without waiting.
- **R1 — Invalid value:** IF `publish_delay_seconds` is negative, infinite or not a number, THEN the command must exit with code 2 before processing.
- **R1 — Wait:** WHEN a PDF's filename is generated, the command must wait `publish_delay_seconds` before creating the output file or renaming the PDF.
- **R1 — One PDF at a time:** The command must start the next PDF only after the current PDF's delay has ended.
- **R1 — Original disappeared:** IF the original no longer exists when the delay ends, THEN the command must fail the PDF without creating output.
- **R1 — Changed delay:** WHEN the user changes `publish_delay_seconds`, the command must apply the new delay on the next run.
- **R5 — Log:** The command must log the start and end of the delay with the generated filename and delay.

### In-place renaming

- **R1 — Same directory:** The command must accept an output directory identical to the input directory.
- **R1 — Rename:** WHEN input and output are the same directory, the command must replace the original with the searchable PDF under the generated name.
- **R1 — Old name:** WHEN in-place renaming succeeds, the PDF's old name must no longer exist in the directory.
- **R1 — No reprocessing:** WHEN the command runs again on this directory, it must skip the renamed PDF thanks to its date prefix.
- **R1 — Name occupied:** IF the generated filename already exists in the directory, THEN the command must fail the PDF and keep the original under its name.
- **R1 — No partial PDF:** IF writing fails during in-place renaming, THEN the command must keep the original intact under its name.
- **R1 — Separate directories:** WHEN input and output differ, the command must preserve the original intact, as it does today.

### Reproducibility

- **R7 — Tests without real waiting:** Delay tests must run with a controlled clock and controlled Gemini responses, without a network or API key.
- **R7 — Regression protection:** WHEN the story is delivered, existing story 1, 2, 4, 5 and 6 tests must pass.

## Invariants & Boundaries

- Must not change: analysis, chunking, normalization and naming rules from stories 4 to 6.
- Must not change: the interval between Gemini calls (`gemini_min_call_interval_seconds`), separate from the delay.
- Must not change: no existing output is overwritten.
- To do: add `publish_delay_seconds` to the example configuration; update the README and Windows test guide (in-place renaming, delay).
- Out of scope: delay between PDF arrival and processing (FR-12), collision suffixes ` 2`, ` 3` (FR-9), Windows service and recovery (story 3).

## Verification

| Case | Input / condition | Expected observable output | Method |
| --- | --- | --- | --- |
| R1 delay | 5 s delay, separate directories, controlled clock | No output before 5 s after filename generation; output exists afterward | Automated test (controlled clock) |
| R1 two delays | Same PDF, 5 s then 10 s delay | Output appears after each delay, not before | Automated test |
| R1 zero or absent delay | Delay 0, then missing key | Immediate publication, as today | Automated test |
| R1 one PDF at a time | Two PDFs, 5 s delay, controlled clock | Second PDF starts after first is published | Automated test (captured log) |
| R1 original disappeared | Original deleted during delay | PDF failed, no output | Automated test |
| R1 invalid delay | Delay `-1`, then `"cinq"` | Code 2, no PDF processed | Automated test |
| R1 in place | Input = output, `rapport.pdf` | Searchable `YYYY MM DD … .pdf` present; `rapport.pdf` absent | Automated test |
| R1 no reprocessing | Rerun on same directory | Renamed PDF skipped: date prefix in log, no Gemini call | Automated test |
| R1 occupied name | Input = output, generated name already present | PDF failed; original and existing file intact | Automated test |
| R1 separate directories | Input ≠ output | Original intact in input, output in output | Automated test |
| R5 log | 5 s delay | One start line and one end line for the delay, with filename and delay | Automated test (captured log) |
| R1 real trial | One PDF, input = output, 10 s delay, real Gemini | File retains old name for 10 s after filename generation, then receives the new one; rerun without reprocessing | Manual trial |
| R7 regression protection | Story 1, 2, 4, 5 and 6 tests | All pass | `python -m unittest` |

Verify: the user sets the same input and output directory, sets a ten-second delay, runs `sensedoc --config config.toml`, sees the PDF retain its name for ten seconds after the generated-name line then receive the new name, and observes that a rerun does not reprocess it.

## References

- parent — _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md, Requirements section (R1, R5, R7) and Notes (December 6 decision on the three delays)
- PRD — _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md, sections Rules and edge cases (identical output directory), Functional requirements (FR-7, FR-13, FR-18, FR-19), Validation and parity (Delay before creation, In-place renaming)
- previous story — _bmad-output/epic-sensedoc-ai/tickets/story-analyser-tout-le-texte-dun-pdf-long.md
- [BMAD journal, milestone 12](../../../docs/journal-bmad.md#moment-12)

## Notes

- Decision: On December 6, 2026, the user makes `publish_delay_seconds` optional: absent, it defaults to 0, like `gemini_min_call_interval_seconds`.
- Decision: On December 6, 2026, the user decides that a PDF's command-line delay holds up the next PDF; parallel scheduling is left to the Windows service (story 3).
- Decision: On December 6, 2026, the user confirms that an original missing when the delay ends fails the PDF without output.
- Decision: On December 6, 2026, the user confirms that `sensedoc.log` stays in the output directory, therefore in input for in-place renaming; as it is not a PDF, it is not processed.
- Decision: On December 6, 2026, the user groups stories 6 and 7 into the same, fourth delivery (code walkthrough `epic-4`).
- Risk: medium — a failed in-place rename affects the original, the document's sole copy; the “occupied name” and “no partial PDF” cases protect it.
