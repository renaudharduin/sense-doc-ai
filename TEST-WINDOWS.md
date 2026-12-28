# Test SenseDoc AI on Windows

This procedure validates the delivered stories: the Python command produces searchable PDFs in an output folder and names them by date, people mentioned and keywords using a LangGraph workflow and Gemini. It includes automated tests on PDFs generated for the purpose and a manual trial with your files.

## 1. Install prerequisites

In PowerShell, check that Git and Python 3.11 or later are available.

```powershell
git --version
py -3 --version
```

If Tesseract OCR is missing, install it with `winget install --id UB-Mannheim.TesseractOCR --exact`. Then use a language folder under your profile. The following commands assume the English file is in Tesseract's default location. Adjust this path if necessary.

```powershell
$env:TESSDATA_PREFIX = Join-Path $env:LOCALAPPDATA 'SenseDocAI\tessdata'
New-Item -ItemType Directory -Force -Path $env:TESSDATA_PREFIX | Out-Null
if (-not (Test-Path (Join-Path $env:TESSDATA_PREFIX 'eng.traineddata'))) {
    Copy-Item 'C:\Program Files\Tesseract-OCR\tessdata\eng.traineddata' $env:TESSDATA_PREFIX
}
if (-not (Test-Path (Join-Path $env:TESSDATA_PREFIX 'fra.traineddata'))) {
    curl.exe --fail --location 'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/fra.traineddata' --output (Join-Path $env:TESSDATA_PREFIX 'fra.traineddata')
}
& 'C:\Program Files\Tesseract-OCR\tesseract.exe' --list-langs
```

Check that `eng` and `fra` appear. Keep this PowerShell window open for the following steps.

## 2. Obtain and install SenseDoc AI

The repository is cloned under `C:\git`, into `C:\git\sense-doc-ai`. For another location, change the first line. Subsequent steps start from this folder. If the repository already exists, the command updates its current branch and reinstalls the command.

```powershell
$racine = 'C:\git'
$repo = Join-Path $racine 'sense-doc-ai'
New-Item -ItemType Directory -Force -Path $racine | Out-Null
if (-not (Test-Path $repo)) {
    git clone '<URL_DU_DEPOT>' $repo
}
Set-Location $repo
git remote set-url origin '<URL_DU_DEPOT>'
git fetch origin
git pull --ff-only
Get-Location
if (-not (Test-Path .venv)) { py -3 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install --upgrade .
.\.venv\Scripts\python.exe -m sensedoc.cli --help
```

## 3. Run automated tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
$LASTEXITCODE
```

Expect `Ran 83 tests`, `OK` and code `0`. The tests replace Gemini with controlled responses: they use neither a network nor a key. Pacing and delay tests use a controlled clock: they do not actually wait. One test deliberately requests a nonexistent OCR language to verify both fallbacks. Tesseract messages about failing to load that language during this test are therefore expected. Service tests run without Windows or pywin32: only the `sensedoc.winservice` wrapper still needs manual testing (section 5).

## 4. Try your own PDFs

You need a Gemini API key, obtained from Google AI Studio. Enter it in the PowerShell window or write it in `gemini_api_key` in your local `config.toml`, ignored by Git; the environment variable takes priority.

```powershell
$env:GEMINI_API_KEY = Read-Host 'Clé API Gemini'
```

Create two separate folders in `C:\git\sense-doc-ai` (in-place renaming in a single folder is tested below). Copy a native PDF, a scan and, if possible, a mixed page with native text and text in an image into `test-input`. For files to process, use names without a leading date.

```powershell
New-Item -ItemType Directory -Force -Path test-input, test-output | Out-Null
@'
input_dir = "test-input"
output_dir = "test-output"
ocr_languages = "fra+eng"
names_file = "test-names.toml"
keywords_file = "test-keywords.toml"
prompts_file = "prompts.example.toml"
gemini_model = "gemini-2.5-flash"
gemini_base_url = "https://generativelanguage.googleapis.com/v1beta"
gemini_min_call_interval_seconds = 6
gemini_max_text_chars = 200000
'@ | Set-Content -Encoding ascii test-windows.toml
Copy-Item names.example.toml test-names.toml
Copy-Item keywords.example.toml test-keywords.toml
$motsClesAvant = Get-Content -Raw test-keywords.toml
```

Populate `test-names.toml` with the first names of people mentioned in your PDFs, one `[[name]]` table per first name. Examples contain the fictional first names Paul and Alice. For public corpus letters, adapt the list to people mentioned, for example Warren Buffett or Jamie Dimon.

If you have no scan handy, create one from a native PDF. The following script replaces each page with its image, without a text layer. Replace `mon-document.pdf` with your file's path.

```powershell
@'
import sys, pymupdf
src = pymupdf.open(sys.argv[1])
out = pymupdf.open()
for page in src:
    pix = page.get_pixmap(dpi=200)
    out.new_page(width=page.rect.width, height=page.rect.height).insert_image(page.rect, pixmap=pix)
out.save(sys.argv[2])
'@ | Set-Content -Encoding utf8 (Join-Path $env:TEMP 'scan.py')
.\.venv\Scripts\python.exe (Join-Path $env:TEMP 'scan.py') .\mon-document.pdf .\test-input\scan-copie.pdf
```

For a larger volume, the `sample\corpus_80_pdfs_kit.zip` kit downloads 80 public PDFs in English. These are native PDFs: they validate naming and batch handling, not OCR.

```powershell
Expand-Archive .\sample\corpus_80_pdfs_kit.zip -DestinationPath .\corpus -Force
powershell -ExecutionPolicy Bypass -File .\corpus\download.ps1
Get-ChildItem .\corpus\pdfs -Recurse -Filter *.pdf | Select-Object -First 10 | Copy-Item -Destination .\test-input
```

Only PDFs at the root of `test-input` are processed, hence the flat copy.

After placing the PDFs there, record file hashes, run the command and inspect the results.

```powershell
$avant = Get-ChildItem .\test-input -File -Filter *.pdf | Get-FileHash
.\.venv\Scripts\python.exe -m sensedoc.cli --config .\test-windows.toml
$code = $LASTEXITCODE
$apres = Get-ChildItem .\test-input -File -Filter *.pdf | Get-FileHash
Compare-Object $avant $apres -Property Path, Hash
Get-ChildItem .\test-output
Get-Content .\test-output\sensedoc.log -Tail 30
"Code de sortie : $code"
Compare-Object ($motsClesAvant -split "`n") ((Get-Content -Raw test-keywords.toml) -split "`n")
```

| Check | Expected result |
|---|---|
| Original integrity | `Compare-Object` displays no differences. |
| Name and date | The copy follows `YYYY MM DD Firstname1 Firstname2 Firstname3 word1 word2 word3 word4 word5.pdf`, with spaces as the only separators. If the report states March 15 in the content and March 20 in its metadata, the 15th takes precedence. |
| People mentioned | A Warren Buffett letter has `Warren` after the date, followed by other listed first names it mentions, up to three, from most to least mentioned. A PDF mentioning no first name from `test-names.toml` has no person in its name. `test-names.toml` remains unchanged. |
| Keywords | One to five keywords, from most to least important. Review names: note any misleading names or duplicates. Two documents of the same kind, such as two public reports on the same subject, share keywords; a document on another subject reuses no keyword that does not describe it. `Compare-Object` shows only additions at the end of the file, in `[[keyword]]` followed by `name = "…"` format, never a synonym. |
| Graph and summary | For each PDF, the log lists each node's start and end in order, including Recompose (`un seul morceau` for short text). It contains neither the key nor PDF text. The console displays Gemini calls, quota refusals and elapsed time. |
| Scan and mixed PDF | In the **copy**, use Ctrl+F to find a word that appeared only in an image. On the mixed page, also search for a word in native text and verify that the image is still visible. |
| Filtering | Repeat with a PDF such as `2026 03 15 rapport.pdf` at the root and another in a subfolder. They produce no new output. A PDF dated with hyphens, such as `2026-03-15_rapport.pdf`, is processed again. |
| Delay and in-place renaming | In a `test-inplace` folder containing a single undated PDF, run a configuration where both `input_dir` and `output_dir` are `test-inplace`, with `publish_delay_seconds = 10`. In the file manager, the PDF keeps its old name for 10 seconds after the `Nommer \| fin` line in `test-inplace\sensedoc.log`, between `Temporiser \| début` and `Temporiser \| fin`, then receives the generated name; the old name disappears and Ctrl+F finds scan text. A rerun skips it (`ignoré : préfixe de date`) without a Gemini call. |
| Long text | In a separate folder, place the 14 corpus PDFs whose text was truncated on December 6 (the longest ones) and run with `gemini_max_text_chars = 200000`. The log contains no `texte tronqué`; for each it shows several `Analyser \| morceau i/n` lines, followed by `Recomposer \| fin \| … \| retenus : …`, and the name has at most five keywords. For a quick trial, set a small limit, such as `gemini_max_text_chars = 2000`, on a PDF with a subject appearing only near the end: the log shows several numbered calls and that subject may appear in the name. With `gemini_min_call_interval_seconds = 6`, each chunk adds 6 seconds. |
| Already processed and collision | Rerun without changing anything: each published original is skipped (`ignoré : déjà traité` in the log), without a Gemini call or new copy. Then open an original, save it (its modification date changes) and rerun: it is processed again; if Gemini returns the same keywords, the new copy has suffix ` 2` and the first stays intact. For in-place renaming, place a copy of an already renamed PDF under its old name: it receives the name with suffix ` 2`. The command returns `1` when at least one file fails. |

To report the trial, record the Windows and Python versions, automated suite result, console summary line (calls, quota refusals, elapsed time), generated names, added keywords and the first divergent manual case, with corresponding log lines.

## 5. Try the Windows service

Follow [the service installation and configuration guide](INSTALL-SERVICE-WINDOWS.md): it installs and configures the service and lists the trials to perform. Do not install the service from this repository's `.venv`: it would not start.

## 6. Troubleshooting

| Symptom | Possible remedy |
|---|---|
| `py` not found | Install Python from python.org with the `py` launcher selected, or `winget install Python.Python.3.12`, then reopen PowerShell. |
| `Dossier tessdata introuvable` | Add `tessdata_dir = 'C:\SenseDoc\tessdata'` to `test-windows.toml`, or redefine `TESSDATA_PREFIX` in the current window. |
| Failure loading `fra` | Check that `fra.traineddata` is in the `tessdata` folder, or switch to `ocr_languages = "eng"`. |
| Exit code `2` | Configuration is invalid (missing paths or dictionaries, nonexistent input folder, negative, infinite or non-numeric `publish_delay_seconds` or `arrival_delay_seconds`, zero or negative `scan_interval_seconds` or `retry_interval_seconds`) or no Gemini key is found in either `GEMINI_API_KEY` or `gemini_api_key` in `config.toml`. The message appears in the console. |
| `refus de quota (HTTP 429)` in the log | The free quota has been reached. Increase `gemini_min_call_interval_seconds` or try later; originals remain eligible. |
| No output | PDFs are in a subfolder, their names already start with `YYYY MM DD`, or they were already processed (`ignoré : déjà traité`: delete `sensedoc-traites.json` from the output folder to process them again). |

To start from scratch, empty `test-output`, including `sensedoc-traites.json`, before rerunning: otherwise each published original is skipped. When upgrading to this version, the list is empty: move or remove previously processed originals from the input folder before the first run, otherwise they are processed again and their copies receive a ` 2` suffix.
