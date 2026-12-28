---
title: "People mentioned instead of the author"
type: feature
ticket: 4
created: '2026-12-05'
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
  - _bmad-output/epic-sensedoc-ai/tickets/story-retrouver-un-pdf-par-les-personnes-qu-il-cite.md
  - _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R2, R7

**Problem:** The filename contains a single “author”, the most mentioned listed person. The user wants to find a PDF by all the people on their list it mentions.

**Approach:** Replace the author list with variants with a first name list, `names.toml`, and include up to three listed first names found in the text in the filename, from most to least mentioned. Story 4's requirements and verification cases are authoritative.

## Boundaries & Constraints

**Always:** Search only for listed first names, as whole words, ignoring case, without Gemini. Write each first name as listed. Never write the first name file. Topics, keywords, Gemini, pacing, dates, OCR, publication and logs remain unchanged. Tests without a network or key.

**Never:** First name variants; general first name analysis; backward compatibility with `authors_file` or `[[author]]`; Windows service, collisions and recovery (story 3); modification of story 2 or its plan.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R2 | One person | List Paul, John; Paul ×1; response `AI`, `économie`, 3 keywords | `2026 03 15 Paul AI économie inflation taux zone euro.pdf` | — |
| R2 | Order / tie | Paul ×1, John ×3; then 2–2, John first | `John Paul` in both cases | — |
| R2 | More than three | Four first names ×4, ×3, ×2, ×1 | The first three in that order | — |
| R2 | Case / whole word / not listed | “paul”; only “Johnson”; unlisted “Pierre” | `Paul`; no person; no person | — |
| R2 | Read only / update | Process batch; add `Marie`, rerun | Identical file; `Marie` recognized | — |
| R2 | Missing key | `authors_file` without `names_file` | Code 2, no PDF processed | Console message |
| R2 | Without Gemini | Captured request | No listed first name requested from Gemini | — |
| R7 | Regression protection | Adapted story 1 and 2 tests | All pass | — |

</frozen-after-approval>

## Code Map

- `src/sensedoc/naming.py` -- `load_authors` (→ `load_names`, `name` table, read only the `name` key, ignore other keys); `detect_author` (→ list of at most 3 first names, sorted by (-mentions, first position)); `semantic_name` (takes a list of people). Keep `load_entries` for topics, the whole-word regex `(?<!\w)…(?!\w)` and `re.IGNORECASE`.
- `src/sensedoc/graph.py` -- rename the `name` node and `authors` parameter of `build_graph`; change nothing else.
- `src/sensedoc/cli.py` -- `authors_file` → `names_file`, `load_authors` → `load_names`.
- `tests/test_naming.py`, `tests/test_cli.py` -- convert author tests; replace `[[author]]` fixtures.
- `authors.example.toml` (→ `names.example.toml`), `config.example.toml`, `.gitignore` (`authors.toml`, `test-authors.toml` → `names.toml`, `test-names.toml`), `README.md`, `TEST-WINDOWS.md`.

## Tasks & Acceptance

**Execution:**
- [x] `src/sensedoc/naming.py` -- first name list and detection of people mentioned -- R2.
- [x] `src/sensedoc/graph.py`, `src/sensedoc/cli.py` -- renames and `names_file` key -- R2.
- [x] `names.example.toml`, `config.example.toml`, `.gitignore` -- replace author files (delete `authors.example.toml`).
- [x] `tests/test_naming.py`, `tests/test_cli.py` -- cover the matrix, adapt existing tests -- R2, R7.
- [x] `README.md`, `TEST-WINDOWS.md` -- “people mentioned” terminology, `names.toml`, test count.

**Acceptance Criteria:**
- R2: WHEN the repository is reviewed, the code, configuration and documentation shall no longer mention an author or person `variants`.

## Implementation Notes

- `load_names` does not reuse `load_entries`: only the `name` key is read; another key (former `variants`) is ignored.
- The `grep` check keeps two intentional test occurrences: `authors_file` (matrix's “missing key” case, `tests/test_cli.py`) and `variants` (ignored key, `tests/test_naming.py`).
- Suite: 28 tests (previously 23).

## Plan Change Log

## Review Triage Log

Pass 1, quick lens — high 0, medium 1, low 2, false 1, maybe-false 0; 1 rejected (journal, outside code). One finding added by the orchestrator.

| Finding | Verdict | Route | Evidence / action |
|---|---|---|---|
| “author” remains in `code-walkthrough/epic-1_code-wt.md` | false | rejected | Dated epic 1 walkthrough, historical record; outside code, configuration and usage documentation. |
| Grep check inconsistent with its two intentional test lines | low | patch | Expected result reworded in `## Verification`. |
| Old `[[author]]` file silently accepted, people lost without a message | medium | patch | `load_names` rejects this format with a message (code 2), test added. |
| Test name claiming an untested limit | low | patch | Renamed `test_people_order_and_case_in_name`; the limit remains tested in `test_naming`. |
| BMAD journal not updated | — | rejected | Outside code; completed by the orchestrator (entry 55). |
| Rare case match (ß/SS) could raise `KeyError` | low | patch | Ignore the mention instead of failing the PDF. |

## Design Notes

```toml
# names.toml
[[name]]
name = "Paul"
[[name]]
name = "John"
```

`detect_names(text, names) -> list[str]`: count mentions of each first name, keep those with mentions, sort by (-mentions, first position), truncate to three.

## Verification

**Commands:**
- `python -m unittest discover -s tests -v` -- expected: all tests pass without a network.
- `grep -rni "author\|auteur" src tests README.md TEST-WINDOWS.md *.toml .gitignore` -- expected: only the two intentional test lines (`authors_file` from the “missing key” case, ignored `variants`).
