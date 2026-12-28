---
title: "PRD — SenseDoc AI, first version"
template: prd-epic
version: 2.1.0
status: final
created: "2026-12-02"
updated: "2026-12-06"
mode: freeform
sources:
  - _bmad-output/brief-sense-doc-ai.md
---

# PRD — SenseDoc AI, first version

## Contents

- [Context](#context)
- [Workflow](#workflow)
- [Rules and edge cases](#rules-and-edge-cases)
- [Functional requirements](#functional-requirements)
- [Validation and parity](#validation-and-parity)
- [Future developments](#future-developments)

## Context

The user wants to find incoming PDFs by searching for their subject, people mentioned or date in the file manager. The filename serves as a compact index. The expected result is a correctly named PDF whose text can be searched even after OCR. [Product brief](../../brief-sense-doc-ai.md)

The business specification applies to the Python and subsequent Rust versions. Windows has priority (P1), running as a Windows service. Linux support is planned for P2. Branches or versions will be used to compare results on the same corpus with the same dictionaries and acceptance criteria.

## Workflow

**UJ-1 — Find a received report.** The user specifies input and output directories in a configuration file. On Windows, SenseDoc AI runs in the background as a system service, even without an active user session. The service detects each PDF arriving in the input directory and automatically starts processing after a configurable delay in seconds, measured from detection. SenseDoc AI examines every PDF directly in this directory and skips names already starting with a date in `YYYY MM DD` format. SenseDoc AI reads the text, including through OCR when needed, then determines a date, people mentioned who appear in its first name list and filename keywords. The user obtains a properly named PDF and finds it in the file manager. In the PDF reader, the user can search native text and text recognized in images. SenseDoc AI saves the PDF directly under the generated name in the output directory, without prior approval. The original PDF remains intact in the input directory.

## Rules and edge cases

The name follows `YYYY MM DD Firstname1 Firstname2 Firstname3 word1 word2 word3 word4 word5.pdf`: up to five keywords, from most to least important. Missing elements are omitted. Spaces separate all elements, including date components and collision suffixes. Example: `2026 03 15 Paul John inflation rates euro area AI economy.pdf`.

| Case | Expected behavior |
|---|---|
| Report dated March 15, PDF created March 20 | The name bears March 15. |
| Content date unavailable | Use PDF metadata creation, then file creation on disk, then last modification, as available. |
| Name already used in the destination directory | Add a space and number before `.pdf`, trying ` 2`, ` 3` and so on until the first available name. Preserve existing files. |
| Name starting with a `YYYY MM DD` date | Skip the PDF before any extraction, even if the rest of the name is unrestricted. |
| Name dated with another separator, such as `2026-03-15_rapport.pdf` | Do not recognize it as already processed; reprocess the PDF. |
| Output directory identical to input directory | Rename the PDF in place: the searchable PDF replaces the original under the generated name. The date prefix prevents reprocessing. |
| Text longer than the configured limit | Split text into chunks below the limit, analyze each chunk through a Gemini call, then recompose a single keyword set before validation. |
| OCR failure, native text sufficient to generate the name | Save the PDF in the output directory, log the error and a warning that the OCR layer is incomplete, then continue processing other PDFs. |
| OCR failure, native text insufficient to generate the name | Log the error and identify the file, preserve the original, then continue processing other PDFs. No output file is produced for this PDF. |
| Listed first name detected in content | Put this first name after the date, as written in the list. Matching ignores case: “paul” counts as “Paul”. |
| Several listed first names detected | Retain them all, up to three, from most to least mentioned. For ties, first appearance takes precedence. |
| No listed first name detected | Omit people from the name, even if the document mentions other first names. |
| Document keywords | Select one to five keywords, from most to least important, from the document content alone. A known keyword is reused only when it has the same meaning as a proposed keyword; a known keyword that does not describe the document is never selected. |
| Incomplete model access or prompts in configuration | Stop before any processing, identifying the missing setting: key, API URL, model or prompt. A prompt losing its placeholder for document text, known keywords or requested fields is rejected. |
| Keyword missing from the list | Append it to the keyword list without modifying existing lines, and use it immediately in the name. A synonym of a known keyword maps to that keyword without a new entry. Comparison ignores case. |
| Native text and an image containing text on the same page | Preserve native text and the image, and embed recognized text in the saved PDF. |

## Functional requirements

These requirements come from the brief and will be reviewed after workflow approval.

| ID | Observable result |
|---|---|
| FR-1 | The user obtains a PDF name starting with a `YYYY MM DD` date determined according to the precedence above. |
| FR-2 | The name identifies people mentioned in the document. They come from a configurable first name list, without general first name analysis or Gemini. Listed first names found in the content, ignoring case, appear after the date: up to three, from most to least mentioned, ties broken by first appearance. Otherwise people are omitted. |
| FR-3 | The name contains one to five content-derived keywords, from most to least important, normalized by a single keyword list. Gemini receives known keywords and their synonyms; a synonym such as `artificial intelligence` maps to its keyword, such as `AI`. A new keyword is added to the list and used immediately. A known keyword is selected only if it describes the document. |
| FR-4 | The user can evolve the first name list (`names.toml`, one entry per first name, without variants) and keyword list with synonyms through configurable TOML files. SenseDoc AI extends the keyword list by appending new keywords without modifying existing lines; synonyms remain maintained by the user alone. The first name list remains maintained by the user alone; SenseDoc AI does not extend it. |
| FR-5 | For a native, scanned or mixed PDF, the saved PDF preserves images and available native text. Image text processed by OCR becomes searchable and selectable. |
| FR-6 | In P1, SenseDoc AI can be started and stopped as a Windows service and processes PDFs in the background. In P2, the business workflow is available on Linux. |
| FR-7 | Once the name is generated, SenseDoc AI automatically saves the PDF under that name without prior approval. |
| FR-8 | The user can configure the input directory. On startup and arrivals, SenseDoc AI examines PDFs directly in the configured directory and excludes names starting with a `YYYY MM DD` date. |
| FR-9 | On collision, SenseDoc AI automatically increments a numeric suffix separated by a space until finding an available name, and saves the PDF under it. |
| FR-10 | The service reads its configuration file on startup, particularly to determine input and output directories. |
| FR-11 | The service writes log files allowing its actions and errors to be traced. Entries are timestamped and identify the relevant PDF when an action or error concerns a file. |
| FR-12 | When a PDF arrives directly in the input directory, the service automatically schedules processing after the delay in seconds defined in configuration. Processing does not start before this delay expires. |
| FR-13 | The service saves processed PDFs in the configurable output directory and preserves originals intact in the input directory. |
| FR-14 | When OCR fails, the service logs the error and continues processing other PDFs. It saves the PDF with a warning if native text suffices for naming. Otherwise it leaves only the original. |
| FR-15 | If processing fails without producing an output PDF, the service logs the failure, preserves the original, continues with other PDFs and retries the file later, particularly on restart if still eligible. |
| FR-16 | The user configures model access (API URL, model, key) and prompts without modifying code: prompts in a dedicated file reread on every run, access in the configuration file. The URL and key may also come from environment variables, which take priority over the file. None of these values has a code default. |
| FR-17 | The user sets the maximum characters sent to Gemini per call in configuration. Longer text is split into several calls whose responses are recomposed into a single keyword set; all text is analyzed. |
| FR-18 | Once the name is generated, SenseDoc AI waits for a configurable delay in seconds before creating the output file or renaming the PDF. |
| FR-19 | The user can choose the same directory for input and output. SenseDoc AI then renames the PDF in place, as an exception to original preservation under FR-13. |

## Validation and parity

| Shared scenario | Result to verify |
|---|---|
| Saving after name generation | The PDF is saved under the generated name without user intervention. |
| Output directory and original preservation | Configure a destination, verify processed PDFs are written there and originals are intact in input. Change the destination and verify it is used on the next startup. |
| OCR failure with sufficient native text | Verify the PDF is saved and logs identify the file, error and incomplete OCR layer. Verify other PDFs are processed. |
| OCR failure with insufficient native text | Verify the original is intact, no output file is created, the error identifies the file and other PDFs are processed. |
| Date prefix | Place `2026 03 15.pdf`, `2026 03 15 rapport.pdf` and `rapport.pdf`. Verify the first two are skipped and the last is a processing candidate. Also place `2026-03-15_rapport.pdf` and verify it is reprocessed. |
| Retry on restart | Cause a failure without output on a PDF without a prefix, verify other PDFs are handled, then restart after resolving the error and verify the failed file is retried. |
| Name collision | If `rapport.pdf` and `rapport 2.pdf` already exist, the new PDF is saved as `rapport 3.pdf`. Verify both existing files remain intact. |
| Configurable input directory | Configure a first directory with several PDFs and verify each is processed. Also place a PDF in a subdirectory and verify it is skipped. Point to a second directory and verify the next run processes PDFs from that directory. |
| Conflicting dates or missing date source | The prefix matches the first applicable source in the agreed order. |
| People mentioned | A document mentioning no listed first name has no person in its name. A document mentioning four listed first names has the three most mentioned, from most to least mentioned. Ties are broken by first appearance. A lowercase first name is recognized. A first name absent from the list does not appear. The first name list remains unchanged. |
| Configurable model and prompts | Change the API URL through an environment variable and verify it overrides the file. Remove the URL and verify stopping before processing. Modify a prompt and verify it is sent unchanged on the next run. Remove a prompt's text placeholder and verify stopping before processing. |
| Normalized keywords | Process two documents of the same kind, for example two school reports: the second reuses keywords learned from the first without a new entry. Then process a document on another subject: it reuses no known keyword that does not describe it. A known keyword's synonym, regardless of case, is replaced by that keyword without a new entry. A new keyword is appended, with existing lines intact. The name has at most five keywords. |
| Long text | Process a PDF whose text exceeds the configured limit: several Gemini calls are logged, a term appearing only after the limit can yield a keyword, and the name has at most five keywords. Change the limit and verify the number of calls on the next run. |
| Delay before creation | With a delay of a few seconds, verify the output file does not appear before the delay measured from name generation expires, then appears. Repeat with another delay. |
| In-place renaming | Configure identical input and output directories: the PDF is renamed under the generated name, made searchable and not reprocessed on the next run. |
| Mixed PDF | Search finds a native-text term and a term present only in an original image. |
| Windows service and configuration (P1) | Start the service through Windows and verify it uses the configured directory and processes PDFs in the background. Verify it can be stopped through Windows. |
| PDF arrival and configurable delay | With the service already running, place a PDF in input and verify processing starts automatically after the configured delay, never early. Repeat with another delay to verify the parameter is applied. |
| Service logs | For processing with one success and one error, verify both results can be consulted in log files, with timestamps and the relevant PDF. |
| Python/Rust parity | Run the same business scenarios with identical corpus and dictionaries. Verify parity on Windows in P1, then Linux in P2. |
| Python/Rust performance | On the same machine, with the same corpus and controlled model responses, measure each version's total duration, per-PDF duration (native, scanned, mixed), peak memory and startup time. Measure OCR and orchestration separately, excluding Gemini calls. |

## Future developments

- Extend processing to PDFs in input subdirectories.
