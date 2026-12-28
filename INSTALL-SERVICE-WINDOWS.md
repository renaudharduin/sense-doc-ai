# Install and configure the Windows service

The “SenseDoc AI” service monitors a folder and processes every PDF arriving there, even without an active user session. This guide installs, configures and verifies it.

| Location | Contents |
|---|---|
| `C:\git\sense-doc-ai` | The repository containing the code |
| `C:\Program Files\sense-doc\python` | Python 3.12 dedicated to the service, with SenseDoc AI |
| `C:\ProgramData\SenseDoc` | Configuration, lists, prompts and OCR languages |
| `C:\SenseDoc\entree` and `C:\SenseDoc\sortie` | Incoming and generated PDFs |

These paths and settings are examples: adapt them to your workstation without copying your values into the repository.

You need Git, a Gemini API key and administrator rights. Installing Tesseract is unnecessary: its language files are sufficient.

> **Do not install the service from a `.venv`.** The service host, `pythonservice.exe`, cannot find the Python DLL there: installation succeeds, but startup times out without writing anything to the log.

## 1. Obtain the code

Enter the Git repository link here, in `$depot`. It is only used to retrieve the code: the service does not use it and `service.toml` does not contain it. In a **normal** PowerShell window:

```powershell
$depot   = '<URL_DU_DEPOT>'
$repo    = 'C:\git\sense-doc-ai'

if (Test-Path "$repo\.git") {
    git -C $repo remote set-url origin $depot
} else {
    git clone $depot $repo
}
git -C $repo fetch origin
git -C $repo pull --ff-only
Test-Path "$repo\src\sensedoc\winservice.py"
```

Replace `<URL_DU_DEPOT>` with the chosen public URL. The same block handles initial installation and updates to the current branch.

The last line should display `True`. Otherwise, read the Git message above: the service code was not retrieved. If you change `$repo`, also replace `C:\git\sense-doc-ai` in subsequent steps.

## 2. Install the program

All remaining steps use an **administrator** PowerShell window. Commands reuse three shortcuts, `$app`, `$data` and `$py`, which disappear when the window closes. **Rerun this block in every new window**, including for configuration and updates:

```powershell
$app  = 'C:\Program Files\sense-doc'
$data = 'C:\ProgramData\SenseDoc'
$py   = "$app\python\python.exe"
```

If a previous trial left a service installed, remove it:

```powershell
if (Get-Service SenseDocAI -ErrorAction SilentlyContinue) {
    Stop-Service SenseDocAI -ErrorAction SilentlyContinue
    sc.exe delete SenseDocAI
}
```

Download Python from its official NuGet package. It is not added to `PATH` and does not change the existing Python installation:

```powershell
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'
Invoke-WebRequest https://www.nuget.org/api/v2/package/python/3.12.10 -OutFile "$env:TEMP\sensedoc-python.zip" -UseBasicParsing
Expand-Archive "$env:TEMP\sensedoc-python.zip" "$env:TEMP\sensedoc-python" -Force
New-Item -ItemType Directory -Force $app | Out-Null
if (-not (Test-Path $py)) { Copy-Item "$env:TEMP\sensedoc-python\tools" "$app\python" -Recurse }
Get-AuthenticodeSignature $py | Format-List Status, SignerCertificate
```

Keep `&` before `$py` in every command: it tells PowerShell to launch the program.

The signature should be `Valid`, in the name of the Python Software Foundation. Then install SenseDoc AI:

```powershell
& $py -m pip install --upgrade C:\git\sense-doc-ai
& $py -c "import sensedoc.winservice; print('ok')"
```

The last command should display `ok`.

## 3. Prepare the data

```powershell
New-Item -ItemType Directory -Force "$data\tessdata", C:\SenseDoc\entree, C:\SenseDoc\sortie | Out-Null
foreach ($langue in 'eng', 'fra') {
    Invoke-WebRequest "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/$langue.traineddata" -OutFile "$data\tessdata\$langue.traineddata" -UseBasicParsing
}
foreach ($nom in 'names', 'keywords', 'prompts') {
    if (-not (Test-Path "$data\$nom.toml")) { Copy-Item "C:\git\sense-doc-ai\$nom.example.toml" "$data\$nom.toml" }
}
```

Lists and prompts are now in `C:\ProgramData\SenseDoc`:

| File | Contents | Who edits it |
|---|---|---|
| `names.toml` | First names to find in PDFs | You alone |
| `keywords.toml` | Keywords and synonyms | You and SenseDoc AI, which appends new keywords |
| `prompts.toml` | Text sent to Gemini | You alone |

The previous block copies **examples**: its `names.toml` contains only Paul and Alice. Enter your first names (`notepad "$data\names.toml"`), or recover your files if they remain in the repository. This command replaces the files in `$data`:

```powershell
foreach ($nom in 'names', 'keywords', 'prompts') {
    if (Test-Path "C:\git\sense-doc-ai\$nom.toml") { Copy-Item "C:\git\sense-doc-ai\$nom.toml" $data -Verbose }
}
```

An old `prompts.toml` lacks the `recompose` block, mandatory since story 6. This block adds it if missing, without changing your other prompts, after making a backup:

```powershell
$prompts = "$data\prompts.toml"
if (-not (Select-String -Path $prompts -Pattern '^\s*recompose' -Quiet)) {
    Copy-Item $prompts "$prompts.bak"
    $exemple = [IO.File]::ReadAllText('C:\git\sense-doc-ai\prompts.example.toml')
    [IO.File]::AppendAllText($prompts, "`r`n" + $exemple.Substring($exemple.IndexOf("recompose = '''")))
}
Select-String -Path $prompts -Pattern '^\s*recompose'
```

The last line should display `recompose = '''`.

## 4. Write the configuration

First choose where PDFs go:

| Mode | `output_dir` | Effect |
|---|---|---|
| **A. Two folders** (recommended initially) | Different from `input_dir` | The original remains intact; a named copy is created. |
| **B. In-place renaming** | Identical to `input_dir` | **The original is replaced** by its searchable version, then renamed. Test on copies first. |

This block creates mode A configuration and restricts access to administrators and the service account, since it will contain the key. It overwrites any existing `service.toml` in that folder.

```powershell
$config = @'
input_dir = 'C:\SenseDoc\entree'
output_dir = 'C:\SenseDoc\sortie'

ocr_languages = "fra+eng"
tessdata_dir = 'tessdata'
names_file = 'names.toml'
keywords_file = 'keywords.toml'
prompts_file = 'prompts.toml'

gemini_api_key = "COLLER_LA_CLE_ICI"
gemini_model = "gemini-2.5-flash"
gemini_base_url = "https://generativelanguage.googleapis.com/v1beta"
gemini_min_call_interval_seconds = 6
gemini_max_text_chars = 200000

arrival_delay_seconds = 10
scan_interval_seconds = 5
retry_interval_seconds = 600
publish_delay_seconds = 0
'@
[IO.File]::WriteAllText("$data\service.toml", $config)
icacls "$data\service.toml" /inheritance:r /grant:r "*S-1-5-32-544:F" "*S-1-5-18:F"
notepad "$data\service.toml"
```

In Notepad, paste the key between the quotes and save. For mode B, set `output_dir` to the same value as `input_dir`, but **initially keep `C:\SenseDoc\entree` in both**: step 5 uses copies, and you will specify your actual folder afterwards.

Write Windows paths in single quotes (`'C:\…'`) and save as UTF-8.

## 5. Verify before installing the service

This step's command processes **all** PDFs without a leading date in the input folder. In mode B it replaces originals. Therefore check the folder before each run:

```powershell
Select-String -Path "$data\service.toml" -Pattern '^(input|output)_dir'
```

**1. Configuration.** With `C:\SenseDoc\entree` empty, so no Gemini calls:

```powershell
& $py -m sensedoc.cli --config "$data\service.toml"
```

Expected result: `Traitement terminé. Échecs : 0. Appels Gemini : 0…`. Otherwise the message identifies what to correct; step 10 explains common cases.

**2. Gemini key, OCR and names.** Copy two or three PDFs into `C:\SenseDoc\entree`. The trial adds to the real `keywords.toml`: keep a copy so you can revert.

```powershell
Copy-Item "$data\keywords.toml" "$data\keywords.avant-essai.toml"
Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue
& $py -m sensedoc.cli --config "$data\service.toml"
```

The second line removes the key from the window, if present: it would override the file's key, the only one the service will see. Review generated names and the end of `sensedoc.log` in the output folder.

**3. Your actual folder.** If the names are suitable, specify it in `service.toml` and create it if necessary. PDFs already present will be processed when the service starts. In mode B, first back up the folder outside any synchronized folder.

## 6. Install and start

```powershell
& $py -m sensedoc.winservice --config "$data\service.toml" --startup auto install
Start-Service SenseDocAI
Get-Service SenseDocAI
$journal = 'C:\SenseDoc\sortie\sensedoc.log'
Get-Content $journal -Encoding utf8 -Tail 10
```

`$journal` is in your `output_dir`: adjust it, particularly in mode B.

`Get-Service` should display `Running`, and the log should show `service | démarrage`. With `--startup auto`, the service restarts with Windows.

To follow the log live (Ctrl+C to exit):

```powershell
Get-Content $journal -Encoding utf8 -Tail 10 -Wait
```

## 7. Configure the service

Changes to `service.toml`, `names.toml`, `keywords.toml` or `prompts.toml` take effect on restart. The service itself adds keywords to `keywords.toml`: stop it before editing that file.

```powershell
Stop-Service SenseDocAI
notepad "$data\service.toml"
Start-Service SenseDocAI
```

| Parameter | Role | If absent | Advice |
|---|---|---|---|
| `input_dir` | Monitored folder, excluding subfolders; it must exist | Rejected | Local folder |
| `output_dir` | Folder for generated PDFs and log; created if needed | Rejected | See modes A and B |
| `arrival_delay_seconds` | Wait between detecting a PDF and processing it | 0 | 10; longer for slow copies |
| `scan_interval_seconds` | Time between folder scans | 5 | 5 |
| `retry_interval_seconds` | Time before retrying a failed PDF, with unlimited attempts | Only on restart | 600; 60 during the trial |
| `publish_delay_seconds` | Wait between determining the name and creation or renaming; blocks subsequent PDFs | 0 | 0 |
| `gemini_api_key` | API key | Rejected | |
| `gemini_model` | Model used | Rejected | |
| `gemini_base_url` | API URL | Rejected | Keep the guide's value |
| `gemini_min_call_interval_seconds` | Minimum time between calls | 0 | 6; increase for HTTP 429 |
| `gemini_max_text_chars` | Maximum text size per call; longer text is split | Rejected | 200000 |
| `ocr_languages` | OCR languages, separated by `+` | `eng` | `fra+eng` |
| `tessdata_dir` | Folder containing `.traineddata` files | Tesseract discovery | Keep the guide's value |
| `names_file` | First names to find in PDFs, maintained by you | Rejected | |
| `keywords_file` | Known keywords; you alone add synonyms | Rejected | |
| `prompts_file` | Text sent to Gemini | Rejected | |

“Rejected” means the service does not start. Relative paths start from the folder containing `service.toml`.

**Service account.** It runs under the Local System account:

- it cannot see your session's network drives, such as `Z:`;
- for a OneDrive folder, right-click the folder and choose “Always keep on this device”: the service may be unable to read an online-only file. Without an active session, OneDrive does not synchronize: a scan sent from another device arrives when the session opens, and renamed PDFs are uploaded then;
- it does not use your session's proxy. If one is required, define the system-level `HTTPS_PROXY` variable, then restart Windows.

## 8. Verify operation

For this trial, set `retry_interval_seconds = 60`.

| Trial | Expected result |
|---|---|
| Place a native PDF | `détecté \| traitement prévu à …`, then a PDF named `YYYY MM DD … .pdf` after the delay. |
| Place a scan | Ctrl+F finds a scan word in the generated PDF. |
| Place two PDFs | The second starts after the first one's `Clore` line. |
| Place a text file renamed `faux.pdf` | `échec`, then `faux.pdf \| tentative 2` a minute later. Delete it: no more attempts. |
| Stop the service during the wait (`arrival_delay_seconds`) | `service \| arrêt`, no output. The PDF is picked up on the next startup. |
| Restart the service | Mode A: `ignoré : déjà traité`. Mode B: the dated PDF is not picked up again. |
| Set `scan_interval_seconds = 0`, then start | The service stops; the log says `refus de démarrer`. Restore 5. |
| Restart Windows and place a PDF from another workstation without opening a session | The PDF is processed. |
| Restart Windows during processing | The original is intact, no incomplete PDF has a published name (a `.tmp` may remain), and the PDF is picked up again. |

## 9. Update or uninstall

**Update**, after step 1:

```powershell
Stop-Service SenseDocAI
& $py -m pip install --upgrade C:\git\sense-doc-ai
Start-Service SenseDocAI
```

**Uninstall**:

```powershell
Stop-Service SenseDocAI
& $py -m sensedoc.winservice remove
Remove-Item $app -Recurse
```

Your PDFs and `C:\ProgramData\SenseDoc` remain. Delete `service.toml` if no longer needed: it contains the key.

## 10. Troubleshooting

The reason for startup refusal is in `sensedoc.log` in the output folder, otherwise in `C:\ProgramData\SenseDoc\sensedoc.log`, and in Event Viewer:

```powershell
Get-WinEvent -LogName Application -MaxEvents 200 | Where-Object Message -like '*SenseDoc*' | Select-Object -First 5 TimeCreated, Message | Format-List
```

To see the error live, with the service stopped: `& $py -m sensedoc.winservice debug`.

| Symptom | Action |
|---|---|
| `Jeton inattendu « -m »` | The `&` before `$py` is missing. |
| `L’expression située après « & »…` | `$py` is empty: rerun the three lines at the start of step 2. |
| `prompts.toml : recompose doit être un texte non vide…` | `prompts.toml` is old: add the `recompose` block (step 3). |
| Your first names never appear | `names.toml` is still the example (step 3). |
| `No module named sensedoc.winservice` | The installed code does not contain the service. Repeat step 1, then `pip install`. |
| Error 1053 or timeout, without a log | Check that `pythonservice.exe`, `python312.dll` and `pywintypes312.dll` are together in `C:\Program Files\sense-doc\python`. If the service comes from a `.venv`, repeat step 2. |
| `Accès refusé` | PowerShell is not open as administrator. |
| `Invalid statement (at line 1, column 1)` | The installed version is old and rejects the invisible marker (BOM) at the start of the file. Update it (step 9). |
| `clé Gemini absente` | `gemini_api_key` is empty in `service.toml`. |
| `Gemini : HTTP 400`, `401` or `403` | The key or model is rejected. Check for extra spaces or text around the key. |
| `refus de quota (HTTP 429)` | Increase `gemini_min_call_interval_seconds`. The PDF will be retried. |
| `urlopen error` | The service cannot reach the Internet: see the proxy in step 7. |
| `OCR incomplet` | Check that `eng.traineddata` and `fra.traineddata` are in `C:\ProgramData\SenseDoc\tessdata`. |
| A PDF is not processed | It is in a subfolder, its name starts with `YYYY MM DD`, or it was already processed. To reprocess everything in mode A, stop the service and delete `sensedoc-traites.json` from the output folder. |
