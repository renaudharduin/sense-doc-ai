---
type: epic
title: "Find incoming PDFs through usable names and text"
refined: false
risk: high
sources:
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
---

# Find incoming PDFs through usable names and text

## Outcome

A PDF placed in the input directory is automatically handled by the Windows service. The result is published under a name usable in the file manager and its text remains searchable within the PDF.

## Requirements

- R1 (FR-1, FR-6, FR-7, FR-8, FR-10, FR-12, FR-13, FR-18, FR-19) — Automatically process an eligible native PDF, after the specified delay, from a configurable Windows service. Apply date precedence and the delay before creation. Preserve the source except for in-place renaming.
- R2 (FR-2, FR-3, FR-4) — Build a name combining people mentioned from the configurable first name list (at most three, from most to least mentioned) and up to five content-derived keywords, normalized by a single list that SenseDoc AI extends.
- R3 (FR-5, FR-14) — Make scan text searchable, including on mixed pages, and apply the OCR fallback specified in the PRD.
- R4 (FR-9, FR-15) — Publish without overwriting and retry eligible failed files, including on restart.
- R5 (FR-11 and architecture, logging) — Trace each node, its result and errors per PDF using standard Python logging.
- R6 (FR-16, FR-17, architecture, pacing and analysis) — Respect the configurable interval between Gemini calls, including retries, and verify targeted graph recovery. Configure model access, prompts and call sizes without changing code; analyze all text, using multiple calls if needed. Incomplete configuration stops processing before any PDF.
- R7 (PRD, validation and parity) — Prepare business scenarios and reference data for reproducible execution, then reuse in Rust on Windows and, in P2, on Linux.

## Done when

- A native PDF, a scan and a mixed page pass applicable PRD scenarios on Windows.
- Scenarios cover compliant names, date precedence, collisions, failures and recovery, and logs trace executed nodes.
- Reproducible tests use controlled model responses. The Gemini demonstration on the public corpus allows observation of the graph and its actual pacing.

## Boundaries

The first batch covers Python on Windows (P1), at the input folder's root. The Rust implementation, actual comparison of both versions (parity and measured performance) and Linux support (P2) are separate follow-ups.

## References

- PRD — [Approved PRD](prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md)
- Architecture — [Winston's note](arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md), draft.

## Notes

- Decision: On December 2, 2026, the user approved a breakdown into three stories, ordered as native PDF, semantic naming, then OCR and recovery.
- Decision: On December 12, 2026, the user sets runtime retry pacing through `retry_interval_seconds`, without a limit; when absent, recovery occurs only on restart (story 3). This closes the open question from December 2.

- Decision: On December 2, 2026, the user reordered implementation: console and OCR, then LangGraph and Gemini in the console, then the Windows service. Revised criteria are submitted for review.
- Decision: On December 5, 2026, the user clarified naming. The author is a person from a configurable list, added to the name when detected. Spaces separate every filename element, including the date (`AAAA MM JJ`) and collision suffix (` 2`, ` 3`).
- Decision: On December 5, 2026, the user completed these rules. If several listed people are detected, the most frequent is selected. A name dated with hyphens is no longer recognized and the PDF is processed again. The user also wants to compare actual performance of the Python and Rust versions.
- Decision: On December 5, 2026, the user decides that SenseDoc AI extends the topic dictionary itself: a topic proposed by Gemini and missing from the TOML file is added, also maintained by the user, and used immediately. Gemini receives known topics to map synonyms. The author list remains maintained by the user alone. PRD 1.4.0 incorporates this change in FR-3, FR-4 and the rules.
- Decision: On December 5, 2026, the user replaces authors with people mentioned (PRD 1.5.0, FR-2 and FR-4). The author list becomes a first name list (`names.toml`, without variants). Every listed person found appears in the name, up to three, from most to least mentioned, ties broken by first appearance, ignoring case. R2 retains its identifier. Story 2 is closed as delivered; follow-up story 4 adapts the code and precedes story 3.
- Decision: On December 6, 2026, the user allows the Gemini key in `gemini_api_key` in local configuration, ignored by Git. The `GEMINI_API_KEY` variable retains priority; the key stays out of logs and examples. This relaxes architecture AD-3 and story 2's “Key” requirement.
- Decision: On December 6, 2026, the user makes the Gemini API URL and prompts configurable (PRD 1.6.0, FR-16). The URL no longer has a code default: `GEMINI_BASE_URL`, otherwise `gemini_base_url`. Prompts live in a file designated by `prompts_file`; each block retains the placeholder for text, known topics or requested fields. R6 retains its identifier and covers FR-16. The change is already delivered and tested on the development branch; closed story 2 is unchanged and no follow-up story is needed. This clarifies architecture AD-3, to be reflected by Winston.
- Decision: On December 6, 2026, the user rejects the OpenAI-compatible Gemini URL: the client speaks the native API. The user tries `gemini-flash-lite-latest` and will pin a model version before measuring Python/Rust parity, since the alias target can change.
- Decision: On December 6, 2026, the user wants consistent keywords across PDFs (PRD 1.7.0, FR-3 and FR-4). A keyword dictionary (`keywords_file`), modeled on topics, is sent to Gemini and extended with each PDF; a synonym maps back to its keyword. Keywords retain importance order, risking a different filename from run to run, which closes the open question about ordering. The default prompt no longer permits an empty topic list: a new topic is proposed when none fits, closing the open question about topics never being learned. R2 retains its identifier. The change is delivered and tested on the development branch, without a follow-up story.
- Decision: On December 6, 2026, the user observes that topics plus free keywords, inferred from the brief, do not meet the need: the user wants a single normalized keyword list, extended incrementally (PRD 2.0.0, FR-3 and FR-4). Up to five keywords in the name, from most to least important; SenseDoc AI adds new keywords and the user alone maintains synonyms; the topic dictionary is removed without migration. R2 retains its identifier and supersedes the PRD 1.7.0 decision. Follow-up story 5 adapts the code and precedes story 3.
- Source conflict: The code on the development branch still handles topics (`themes_file`) alongside keywords; story 5 aligns it with R2.
- Decision: On December 6, 2026, the user considers truncation of text sent to Gemini excessive, a limit BMAD added without being asked (PRD 2.1.0, FR-17). The limit becomes a parameter (`gemini_max_text_chars`, delivered on the development branch). Beyond it, text will be split into several graph calls, then a node will recompose keywords before validation; the Gemini client and prompts remain unchanged.
- Decision: On December 6, 2026, the user recalls the specification's two delays: the interval between Gemini calls (FR-16, delivered) and the delay between PDF detection and processing (FR-12, story 3). The user adds a delay between the generated name and file creation (FR-18). This is particularly useful when input and output share a directory: SenseDoc AI then renames the PDF in place (FR-19), as an exception to FR-13.
- Assumption: For in-place renaming, the searchable PDF replaces the original under the generated name; the old name disappears.
- Source conflict: The code on the development branch still rejects an output directory identical to input and truncates text beyond `gemini_max_text_chars`; stories 6 and 7 align it with FR-17 to FR-19.
- Decision: On December 12, 2026, the user applies suffixes ` 2`, ` 3` (FR-9) in both console and service, including in-place renaming. Story 7's “occupied name → failure” rule is superseded by story 3.
- Decision: On December 12, 2026, the user makes the arrival delay (`arrival_delay_seconds`, default 0) and directory polling interval (`scan_interval_seconds`, default 5 s) optional.
- Decision: On December 12, 2026, the user selects a native Windows service (pywin32) for AD-1. The workstation blocks unknown executables: the service host will probably need an exception, to be reflected by Winston in the architecture.
