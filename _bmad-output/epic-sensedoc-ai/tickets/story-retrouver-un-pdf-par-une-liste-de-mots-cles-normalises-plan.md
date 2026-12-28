---
title: "A single list of normalized keywords"
type: feature
ticket: 5
created: '2026-12-06'
status: done
baseline_revision: 'redacted'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/epic-sensedoc-ai/tickets/story-retrouver-un-pdf-par-une-liste-de-mots-cles-normalises.md
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R2, R7

**Problem:** The filename combines two topics from one dictionary and three keywords from a second dictionary, a structure the user did not request; Gemini also copies known terms even when they do not describe the document.

**Approach:** Remove topics and keep only the `keywords_file` list: one to five keywords, from most to least important, normalized using this list, which is enriched with new keywords. Renegotiated by the user after the real trial: a first call selects keywords from the document alone, without the list; a “Normalize” node then maps them to the list through a second call without the document. Story 5's requirements and verification cases are authoritative.

## Boundaries & Constraints

**Always:** People mentioned, dates, OCR, validation and targeted correction, pacing, URL, model, key, prompts and configurable `gemini_max_text_chars` remain unchanged. Append new keywords, leaving existing lines intact; never write synonyms. Originals intact, no output overwritten. Tests without a network or key.

**Never:** Migrate learned topics into the keyword list; fail on a remaining `themes_file` or `themes` block (ignored); Windows service, collisions and recovery (story 3); long text chunking (story 6); in-place renaming and delay (story 7); date rule and repeated OCR (outside this story).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R2 | Full name, synonym, addition | List `inflation` (synonym `hausse des prix`); Paul mentioned; response `Hausse des prix`, `taux`, `zone euro`, `AI`, `économie` | `2026 03 15 Paul inflation taux zone euro AI économie.pdf`; `taux`, `zone euro`, `AI`, `économie` appended, no entry for `Hausse des prix` | — |
| R2 | Single keyword | Response `["seul"]` | Filename with date and `seul` | — |
| R2 | Out of bounds | Six keywords, then three | Only one field requested again; filename with all three | Two out-of-bounds responses: failure, original intact |
| R2 | Known keywords | Captured requests | Analysis without the list; normalization with list, synonyms and proposals, without the document | — |
| R2 | Bounded normalization | Proposals `hausse tarifaire`, `taux`, `cloud`; response `inflation`, `hausse des prix`, `GPU` | `inflation cloud`: a term outside the list does not replace the proposal | Invalid response: retain proposals |
| R2 | Missing key | No `keywords_file` | Code 2, no PDF processed | Console message |
| R2 | Prompt without `{known}` | `normalize` block without `{known}` | Code 2, no PDF processed | Console message |
| R2 | Remaining topics | `themes_file` and `themes` block present | Ignored, batch processed | — |
| R7 | Regression protection | Adapted story 1, 2 and 4 tests | All pass | — |

</frozen-after-approval>

## Code Map

- `src/sensedoc/graph.py` -- `FIELDS` (line 21) → `("keywords",)`; `PROMPT_VARIABLES` (line 23) without `themes`; `valid` (lines 92–95) → 1 to 5 nonempty strings; `build_graph` loses `themes`, `themes_path`; `name` node (lines 160–169) without topic resolution, log “; mots-clés ajoutés : …”. Reuse `prompt`, `listing`, `correct`, `step` unchanged.
- `src/sensedoc/naming.py` -- remove `load_themes`; `semantic_name(day, people, keywords)`; keep `load_entries`, `resolve_entries`, `load_keywords`. Correct the module docstring.
- `src/sensedoc/cli.py` -- remove `themes_file` and `load_themes`; `keywords_file` remains mandatory (KeyError → code 2).
- `prompts.example.toml` -- remove the `themes` block; `keywords` block: one to five keywords, prompt v2 wording (choose first from the document, then map only to a known keyword with the same meaning, never a known term that does not describe the document; “for spelling and synonyms only”).
- `themes.example.toml` -- delete.
- `config.example.toml` -- remove `themes_file`.
- `tests/test_naming.py` -- `ThemeTest` → tests on `load_keywords` / `keyword` table (appending, BOM and DEL, case, empty file); `semantic_name` with two lists.
- `tests/test_cli.py` -- remove `THEMES` and `themes_file`; responses without `themes`; matrix cases.
- `README.md`, `TEST-WINDOWS.md` -- filename structure, dictionaries, prompts, file examples.
- `sense-doc-active.toml` (local, ignored by Git) -- remove `themes_file` without displaying the key.

## Tasks & Acceptance

**Execution:**
- [x] `src/sensedoc/naming.py`, `src/sensedoc/graph.py`, `src/sensedoc/cli.py` -- remove topics, bounds 1 to 5 -- core of R2.
- [x] `prompts.example.toml`, `config.example.toml`, `themes.example.toml` -- single-field prompt v2, remove topics -- R2 Relevance, Prompts.
- [x] `tests/test_naming.py`, `tests/test_cli.py` -- adapt and cover the matrix -- R7.
- [x] `README.md`, `TEST-WINDOWS.md`, `sense-doc-active.toml` -- documentation and local configuration -- story's “To do” invariants.

**Acceptance Criteria:**
- R2: WHEN the user modifies `keywords_file`, the system shall apply the new list on the next run.
- R2: The system shall never add synonyms to the keyword list.
- R2: The system shall no longer read a topic dictionary or request topics from Gemini.
- R2: The default prompt shall request keywords from the document alone and reuse a known keyword only if it has the same meaning.
- R2: WHEN a filename element is absent, the system shall omit it without double spaces.
- R2 (manual trial): WHEN the user processes the test corpus with real Gemini, the system shall give Berkshire Hathaway annual letters the same keywords and give AI papers none of those letters' keywords.

## Implementation Notes

- Files: `graph.py`, `naming.py`, `cli.py`, `prompts.example.toml`, `config.example.toml`, `themes.example.toml` (deleted), `tests/test_naming.py`, `tests/test_cli.py`, `README.md`, `TEST-WINDOWS.md`.
- `TEST-WINDOWS.md`: the test configuration also receives `gemini_max_text_chars`, mandatory since the baseline commit; without it the procedure exited with code 2.
- Local files ignored by Git: `themes_file` removed from `sense-doc-active.toml`; `prompts.toml`, an unchanged copy of the old example, replaced with the new one so the real trial uses prompt v2.
- `.gitignore` unchanged: the `keywords.toml` entry was added in the baseline commit; `themes.toml` remains ignored so a remaining local file cannot be committed (Design Notes).
- Verified: 40 tests pass; `git grep` finds “theme” only in the remaining-topics test. Real Gemini trial not run.

## Plan Change Log

- Real trial ([BMAD journal, milestone 13](../../../docs/journal-bmad.md#moment-13)): with the list sent alongside the document, Gemini returns only the unrelated keyword learned from the previous document (flash-lite and 2.5-flash, two wordings). The user chooses two calls. Amended: intent, matrix, prompts (`keywords` without a list, new `normalize` block), “Normalize” node between Validate and Name, skipped when the list is empty. KEEP: removal of topics, bounds 1 to 5, local synonym resolution and appending.

## Review Triage Log

Pass 1 (quick) — high 0, medium 0, low 3, false 0, maybe-false 0.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| BMAD journal not updated for this step | low | patch | Correct: the entry is written at presentation (entry 65). |
| `.gitignore` unchanged despite the story's “To do” | low | rejected | The `keywords.toml` entry is already in the baseline commit; keeping `themes.toml` ignored protects remaining local files without affecting behavior. Reported to the user. |
| Tasks unchecked, implementation notes empty | low | patch | Tasks checked and notes completed. |

## Design Notes

- Keep the generic field mechanism (`FIELDS`, `{fields}`, correction of faulty fields only) with a single field: removing it would rewrite validation and correction for no gain.
- `.gitignore` keeps `themes.toml` and `test-themes.toml`: local files remain on disk and must not appear as untracked.
- Duplicates after normalization remain merged by `resolve_entries`: a filename may contain fewer keywords than proposed, never zero.

## Verification

**Commands:**
- `PYTHONPATH=src .venv/Scripts/python.exe -m unittest discover -s tests` -- expected: all tests pass.
- `git grep -n -i "theme\|thème" -- src tests *.example.toml config.example.toml README.md` -- expected: no occurrence except historical mentions.

**Manual checks (if no CLI):**
- Real trial: empty `corpus/output` and start again from `keywords.example.toml`, run with `corpus/corpus.toml`; Berkshire Hathaway letters share keywords, AI papers reuse none of them.
