# SenseDoc AI

<a href="docs/media/sensedoc-pitch.mp4"><img src="docs/media/sensedoc-pitch.gif" width="480" alt="20-second overview: PDFs with unclear names are read by SenseDoc AI and renamed with their date, people and keywords"></a>

[Watch the 20-second video (MP4)](docs/media/sensedoc-pitch.mp4)

The command processes PDFs at the root of a folder. It produces searchable copies named by date, people mentioned and keywords, or renames PDFs in place when the output folder is the input folder, and writes a processing log in the output folder. Each PDF passes through a LangGraph workflow: Check name, Extract, OCR, Analyze (Gemini), Recompose (Gemini), Validate, Correct, Normalize (Gemini), Name, Delay, Publish, Close.

## See it work

![Six recent public PDFs before and after SenseDoc AI, with the processing steps for three of them](docs/media/sensedoc-demo.gif)

The animation replays a real run on six public documents from 2025 and 2026, under the filenames their publishers gave them. Names, keywords, dates and durations come from the run's log and Gemini's replies.

On the full [test corpus](sample/index.md), 71 of the 80 PDFs could be downloaded and all 71 were renamed with `gemini-2.5-flash`. Two failed on the API quota during the first run, which used a 1-second interval between calls, and succeeded in a second run at 16 seconds. Both runs together took 19 minutes.

**Known limit:** the date is the first full date found in the text, which is not always the document's own date. In 14 of the 68 names checked against the index, the year is off by more than one. The DeepSeek example in the animation shows such an error.

### Inside the LangGraph workflow

<img src="docs/media/langgraph-demo.gif" width="640" alt="NVIDIA's 2026 annual report travelling through the LangGraph nodes, with the state and the dictionaries updated below the graph">

This second animation replays the recorded state of a real run, node by node, from the original file to its new name. The panels below the graph show the state, with the fields each node returns, and the dictionaries. The yellow nodes call Gemini. Each node returns only the fields it adds or updates. `names.toml` is a closed list that you maintain: SenseDoc AI reads it, never changes it, and puts no other first name in the people part of the filename. `keywords.toml` is read by Normalize and Name, then extended by Publish: it grows from 15 to 24 keywords in two PDFs. The Correct node was not needed in this run.

## Try the command on Windows

Install Python 3.11 or later and the required Tesseract language data. For the English demonstration PDFs, install `eng.traineddata`. On Windows, specify the `tessdata` folder path in the configuration if needed.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
Copy-Item config.example.toml config.toml
Copy-Item names.example.toml names.toml
Copy-Item keywords.example.toml keywords.toml
Copy-Item prompts.example.toml prompts.toml
# Renseigner les dossiers d’entrée et de sortie dans config.toml
$env:GEMINI_API_KEY = '<votre clé API Gemini>'
.\.venv\Scripts\python.exe -m sensedoc.cli --config config.toml
```

Relative paths are resolved from the TOML file's folder. With separate input and output folders, originals remain intact; each published original is recorded (name, size, modification date) in `sensedoc-traites.json` in the output folder, and subsequent runs skip it (`ignoré : déjà traité`, without a Gemini call). An original that has since been replaced or modified is processed again. Delete this file to reprocess everything. When upgrading to this version, the list is empty: move or remove previously processed originals from the input folder before the first run, otherwise they are processed again and their copies receive a ` 2` suffix. With the same folder, each PDF is renamed in place: the original is first replaced with its fully written searchable version, then receives the generated name. If the original was modified since it was read, it is left untouched and the PDF fails. The date prefix prevents reprocessing on the next run. Use `ocr_languages = "fra+eng"` if both datasets are installed and the corpus is bilingual.

The name follows `YYYY MM DD Firstname1 Firstname2 Firstname3 word1 word2 word3 word4 word5.pdf`, separated only by spaces; missing elements are omitted. If that name is already taken, the output or original renamed in place receives the first available name with a ` 2`, ` 3`, etc. suffix; existing files are never overwritten. Hyphens, underscores and forbidden characters become spaces.

- **Date** — The first date in the content: ISO, textual in French or English (`1er mars 2026`, `March 15th, 2026`) or numeric (`15/03/2026`, `15.03.2026`, `15-03-2026`). Numeric dates are read day first, or month first when the second number cannot be a month (`03/15/2026`). Dates introduced as a birth date (`Né le`, `Date de naissance`, `Born on`, `DOB`) are skipped; otherwise the metadata creation date, then the file creation or modification date.
- **People mentioned** — Up to three first names from `names_file` found in the text, matching whole words without regard to case, ordered from most to least mentioned; ties are broken by first occurrence. Each first name is written as listed. Only these first names are searched for, without Gemini; when none is found, people are omitted. The command never modifies this file.
- **Keywords** — One to five, from most to least important, chosen by Gemini from the document alone, without seeing the list. Text longer than `gemini_max_text_chars` is split into consecutive, non-overlapping chunks at a space or line break (a word longer than the limit is split at the limit); each chunk is analyzed in a separate call, then a recomposition call, without the document, receives the valid keywords from each chunk and selects one to five for the entire document. A chunk whose response has no valid keywords is discarded with a log warning; if none is valid, recomposition does not occur and correction uses the first chunk. Text within the limit is analyzed in a single call, without recomposition. People and dates are always searched for throughout the text. A normalization call, without the document, maps each proposed keyword to a keyword with the same meaning in `keywords_file` (one `[[keyword]]` table per keyword, with `name` and an optional `synonyms` list); only a listed keyword or synonym can replace a proposal, and an invalid response leaves proposals unchanged. Without known keywords, this normalization call does not occur. A synonym, regardless of case, is replaced by its keyword; an unknown keyword is used immediately and appended to the file once the PDF is published, leaving existing lines untouched; a PDF that fails adds nothing. A keyword proposed by Gemini may have up to 50 characters; a longer one makes the response invalid. The command never adds synonyms: you maintain them yourself.

Both dictionaries are TOML files reread on every run; see `names.example.toml` and `keywords.example.toml`. Without `names_file` or `keywords_file`, the command exits with code 2 before processing. The API key is read from the `GEMINI_API_KEY` environment variable, otherwise from `gemini_api_key` in the local configuration file, which Git ignores; without a key, the command exits with code 2 before processing. Remove the key before sharing your `config.toml`. Prompts sent to Gemini are read from `prompts_file`, reread on every run; see `prompts.example.toml`. Each block must retain its variable: `{fields}` in `intro`, `{text}` in `document`, `{proposed}` and `{known}` in `normalize`, `{proposed}` in `recompose`; otherwise, or without `prompts_file`, the command exits with code 2 before processing. `gemini_model` specifies the model. The API URL is read from the `GEMINI_BASE_URL` environment variable, otherwise from `gemini_base_url`; without a URL, the command exits with code 2 before processing. `gemini_min_call_interval_seconds` sets the minimum interval between requests, including retries and subsequent PDFs. `gemini_max_text_chars` sets the maximum number of text characters sent to Gemini per call, and therefore the chunk size; without this key, the command exits with code 2 before processing. Optional `publish_delay_seconds` (default 0) sets the delay in seconds between generating the name and creating the output or renaming; no other PDF is processed during this delay; if the original has disappeared when the delay ends, the PDF fails without output. A negative, infinite or non-numeric delay stops the command with code 2 before processing.

If Gemini's response is invalid, only the faulty fields are requested again, once, using the first text chunk; valid fields are retained. A temporary error (HTTP 429, 500, 502, 503 or 504, network failure or timeout) is retried twice, after 5 then 30 seconds; other HTTP errors fail at once. If the response remains invalid, a call still fails (even for a single chunk), or OCR fails without sufficient native text, no output is produced, the original remains intact and the batch continues. Names already starting with a valid date in `YYYY MM DD` format are skipped without a Gemini call; a dated name with hyphens, such as `2026-03-15_rapport.pdf`, is processed again.

The `sensedoc.log` log in the output folder (therefore in the input folder for in-place renaming, where it is not processed) records the start and end of each node with the run identifier, PDF, duration and result, without the key or extracted text; Analyze writes one line per call (`morceau 2/3`) and Recompose records the selected keywords; the start and end of Delay include the delay and generated name. At the end of the batch, the console displays the number of failures, Gemini calls, quota refusals and elapsed time. The exit code is 0 if the batch completes without failure, 1 if one or more PDFs failed, and 2 if the configuration is invalid or the key is missing.

## Windows service

The service processes each PDF placed at the root of the input folder, without an active user session, using the same workflow as the command. It rescans the folder every `scan_interval_seconds` seconds (default 5) and starts a PDF `arrival_delay_seconds` after detection (default 0), one PDF at a time. A failed PDF, unreadable because it is being copied for example, is retried every `retry_interval_seconds` seconds, indefinitely, as long as it remains at the root without a date prefix; without this key, it is retried only when the service restarts. The log is the same `sensedoc.log`: startup, detection with scheduled time, each PDF's nodes, `tentative 2`, shutdown. Invalid configuration (negative delay, zero interval, non-numeric value, missing Gemini key, etc.) prevents startup: the reason is written to `sensedoc.log` in the output folder if known, otherwise beside the configuration file, and to the Windows Application event log. Stopping during the delay produces no output; the PDF is picked up again on restart.

To install, configure and verify it, follow [INSTALL-SERVICE-WINDOWS.md](INSTALL-SERVICE-WINDOWS.md). The service requires a dedicated full Python installation; it does not start from a `.venv`. By default it runs under the Local System account, which cannot see your session's `GEMINI_API_KEY` variable: set `gemini_api_key` in the configuration. The command remains usable on its own, without the service or pywin32.

## Verification

Run from the Python environment where the package is installed, with `eng` OCR data available. Tests replace Gemini with controlled responses: no network or key is required.

```sh
python -m unittest discover -s tests -v
```

PDF processing uses PyMuPDF 1.26.6 (AGPL or commercial license) and its Tesseract integration. Orchestration uses LangGraph 1.2.25; the Gemini API is called using the standard library.

On December 25, 2026, 82 of 83 tests passed on Windows, with one pre-existing failure involving deletion of a PDF that was still open. The suite has since been extended; it has not been rerun on Windows.

## Documentation and project history

The [condensed BMAD journal](docs/journal-bmad.md) traces twenty project milestones, including dates, failures and observed limitations. The [code walkthroughs](code-walkthrough/modele.md) describe historical stages; their excerpts and line counts do not all reflect the current version. The [epic 1 OCR walkthrough](code-walkthrough/epic-1_code-wt.md) uses synthetic test PDFs. Epics 3 and 4 use public documents whose authors remain named.

The example configuration contains fictional first names. Adapt your local list to the documents being processed. Extracted text is sent to the Gemini API for analysis: choose documents you may send to this service. The [public corpus](sample/index.md) and its kit contain links and download scripts; no corpus PDF is included here.

## Install BMAD to contribute

BMAD is a preparation and development tool; it is not required to run SenseDoc AI or its tests. Its local skills and configurations are not included in this folder.

For a project-local installation, provide a development tool compatible with skills, `uv`, Node.js 22 or later with npm, and Git. From the project folder, run the installer:

```sh
npx bmad-method install
```

Choose the **Method** module and your development tool; **Core Tools** is included by the installer. In the development assistant, then run `/bmad setup` and ask BMAD for help resuming from the brief, PRD and tickets already in `_bmad-output/`. Check the proposed paths before regenerating existing deliverables. The historical journal reports BMAD 7.1.0; the command above uses the version available at installation time.

These instructions follow the [official BMAD installation documentation](https://docs.bmad-method.org/start/install-bmad/), consulted on December 25, 2026. Installation may create files specific to the selected tool; they remain local and are ignored by the supplied `.gitignore`. BMAD was not installed while preparing this folder.

## License

Copyright (C) 2026 SenseDoc AI contributors.

SenseDoc AI is distributed under **AGPL-3.0-only**, version 3 of the GNU Affero General Public License; the full text is in [LICENSE](LICENSE). Dependencies retain their own licenses. Public documents referenced in `sample/` remain subject to the rights of their authors and publishers; inclusion in the index does not place them under the project's license.

The repository address in the guides is deliberately `<URL_DU_DEPOT>`: replace it with the chosen address after creating the future repository.
