<a id="sensedoc-ai-pas-à-pas--tout-le-texte-dune-lettre-la-temporisation-et-le-renommage-sur-place"></a>

# SenseDoc AI step by step: a letter's entire text, the delay and in-place renaming

This document covers the fourth delivery. It combines two stories, both built:

- **story 6**, “Analyze the entire text of a long PDF”: beyond `gemini_max_text_chars` characters, text is no longer truncated but split into chunks, each analyzed by Gemini, whose keywords are then recomposed;
- **story 7**, “Rename in place after a delay”: the output folder may be the input folder, and a configurable wait precedes file creation.

Story 7 was built before story 6, although story 6 comes first in the plan: it does not use chunking.

The document opens with a **simple end-to-end view**, readable without knowing the code: what happens to a shareholder letter read in three chunks and then renamed in place. Architecture and a code walkthrough follow. This document focuses on changes made by the two stories; for extraction, OCR, normalization and the naming rule, it refers to the [epic 3 walkthrough](epic-3_code-wt.md), which follows the same letter.

**The two cases followed.** These are two actual command runs on December 10, 2026 in the Linux working environment, on **`05_berkshire_hathaway_2018_shareholder_letter.pdf`**, Warren Buffett's 2018 shareholder letter from the test corpus: the same letter as in epic 3. In both cases, the input folder is also the output folder, contains only this letter, and `publish_delay_seconds = 10`. Other settings match epic 3 (6 s between calls, prompts from `prompts.example.toml`, eight first names, the list of eight keywords seen by the letter on December 6).

- **The story 6 case**: `gemini_max_text_chars = 20000`. The letter's 50,966 characters normally fit within the 200,000 limit; the limit is lowered here to make this 14-page letter “long” and split it into three chunks.
- **The story 7 case**, run before story 6: `gemini_max_text_chars = 200000`, a single analysis call. This case shows the file during the wait, renaming and rerun. Story 7's nodes (Delay, Publish, Close) have not changed since; only their line numbers moved.

**What is real and what is not.** The working environment has no Gemini key: in both cases, a small local server responded instead of Gemini. Everything else is real: PDF reading, OCR, chunking, graph, call interval, delay and file operations. During each run, folder contents were recorded every half-second. Responses have different origins:

- in the story 7 case, they are **the two real Gemini responses** recorded for this letter on December 6 ([epic 3 steps 6 and 8](epic-3_code-wt.md#étape-6--analyser-sans-la-liste-connue-analyse-prompt)), replayed;
- in the story 6 case, **no response comes from Gemini**: each chunk's keywords were **written by hand** for this trial, each selected from terms in that chunk, and recomposition and normalization responses were also chosen by hand. This case shows what the code does with responses it receives; it says nothing about what Gemini would have returned.

**What remains to be done.** Story 6's Gemini trial on the 14 corpus PDFs truncated on December 6 and story 7's Windows trial with Gemini have not yet been performed. Windows-specific steps (`os.rename`, closing the PDF before replacement) have not been verified on any real case.

Each code block is copied from the repository by a script, with its file and line numbers at the time of the trial. Each log block is copied from the trial's `sensedoc.log`. Log dates, times and run identifiers have been replaced with neutral values; durations and intervals are preserved.

---

<a id="en-bref--une-lettre-lue-en-entier-puis-renommée-sur-place"></a>

## Overview: a letter read in full, then renamed in place

<a id="ce-qui-entre-ce-qui-sort"></a>

### Input and output

The folder, PDFs only, before and after the story 6 run:

```
Avant : 05_berkshire_hathaway_2018_shareholder_letter.pdf
Après : 2019 01 31 Charlie Warren insurance action performance American Tailwind GEICO.pdf
```

There is no copy: **the letter itself** has changed name and become searchable. Read the name as in epic 3: date, first names mentioned, then keywords. It differs from epic 3's name because Gemini responses here are written by hand. `sensedoc.log` is written in this same folder; it is not a PDF, so is never processed.

<a id="le-parcours-en-huit-étapes"></a>

### The workflow in eight steps

```mermaid
flowchart LR
    A["📄 The 2018 letter<br/>in the folder"] --> B["1. Read text"]
    B --> C["✂️ 2. Split it<br/>into chunks"]
    C --> D["3. Gemini proposes<br/>keywords<br/>for each chunk"]
    D --> E["4. Gemini selects<br/>at most five<br/>for the whole letter"]
    E --> F["5. Map them<br/>to the known list<br/>and construct the name"]
    F --> G["⏳ 6. Wait 10 s<br/>without touching the file"]
    G --> H["7. Replace the letter<br/>with its searchable version"]
    H --> I["📄 8. Give it<br/>the new name"]
```

- **1. Read text**: unchanged since epic 3.
- **2. Split.** If text exceeds `gemini_max_text_chars`, it is split into chunks no larger than that, between words, without overlap: every character belongs to exactly one chunk.
- **3. Analyze each chunk.** One Gemini call per chunk, using the same prompts as before.
- **4. Recompose.** One extra call, without the document: Gemini receives each chunk's keywords and selects one to five for the whole letter. Text fitting in one chunk skips this step.
- **5. Normalize and name**: unchanged since epic 3.
- **6. Wait.** The name is known, but nothing has been written yet. For ten seconds, the letter keeps its old name: this is the delay set by `publish_delay_seconds`.
- **7. Replace.** The searchable version is first written separately, in full. It replaces the letter only once complete: interrupted writing leaves the letter intact.
- **8. Rename.** The letter receives the generated name. If that name is already taken in the folder, nothing is touched and the PDF fails.

<a id="trois-morceaux-pour-une-lettre"></a>

### Three chunks for one letter

With a 20,000-character limit, the letter's 50,966 characters produce three chunks:

```mermaid
flowchart TB
    T["📄 The 2018 letter: 50,966 characters"] --> M1["Chunk 1<br/>19,995 characters"]
    T --> M2["Chunk 2<br/>20,000 characters"]
    T --> M3["Chunk 3<br/>10,971 characters<br/>end of the letter"]
    M1 --> P1["book value · GAAP<br/>earnings · stocks"]
    M2 --> P2["insurance · float<br/>GEICO · repurchase"]
    M3 --> P3["American Tailwind · investments<br/>annual meeting"]
    P1 --> R(["Recompose:<br/>at most five keywords<br/>for the whole letter"])
    P2 --> R
    P3 --> R
    R --> K["insurance · stocks · earnings<br/>American Tailwind · GEICO"]
```

Each chunk's keywords were written by hand, each from terms present in the chunk. Occurrences of some terms in each chunk, counted by a script on extracted text:

| Term | Chunk 1 | Chunk 2 | Chunk 3 |
|---|---|---|---|
| `book value` | 5 | 0 | 0 |
| `float` | 0 | 15 | 0 |
| `GEICO` | 0 | 15 | 1 |
| `American Tailwind` | 0 | 0 | 3 |
| `annual meeting` | 0 | 0 | 1 |

<a id="ce-que-la-troncature-aurait-manqué"></a>

### What truncation would have missed

“The American Tailwind” is the title of a section near the letter's end, on pages 12 and 13 of 14: Buffett recalls that March 11 will mark 77 years since his first investment in an American company, and what the American economy has delivered since. The phrase appears only in chunk 3.

Before story 6, with the same limit, only the first 20,000 characters went to Gemini: chunk 1 and five characters of chunk 2. `American Tailwind` does not appear there even once, nor does `GEICO`. Gemini could never have proposed them. Here, `American Tailwind` is proposed by chunk 3, retained by recomposition and appears in the name.

Since responses are handwritten, this case shows that **the path exists**: a term from the document's end can now reach the name. It does not show that Gemini would choose it.

<a id="si-un-morceau-échoue"></a>

### If a chunk fails

A first attempt a few seconds earlier failed on the second chunk. The cause was not SenseDoc AI: the trial's local server searched each chunk for a marker to select its response, did not find it in chunk 2 and closed the connection. The code responded as expected: the log identifies the failed chunk, the PDF fails, no file is created and the letter keeps its name. The next run processed that same letter.

<a id="dix-secondes-sous-lancien-nom"></a>

### Ten seconds under the old name

Folder observations every half-second and the command log, on the same clock. This chart comes from the story 7 case, whose observations also cover the new name's appearance:

```mermaid
gantt
    title The 2018 letter during the story 7 run
    dateFormat HH:mm:ss.SSS
    axisFormat %H:%M:%S
    tickInterval 5second
    section Folder
    Old name visible                :done, 00:00:00.000, 00:00:19.804
    New name visible               :milestone, 00:00:20.312, 0s
    section SenseDoc AI
    Read, analyze, normalize, name :active, 00:00:03.977, 00:00:10.158
    Delay (10 s)                 :active, 00:00:10.159, 00:00:20.159
    Publish in place                 :milestone, 00:00:20.160, 0s
```

| Time | What happens |
|---|---|
| 00:00:10,158 | Name generated (end of *Name*). |
| 00:00:10,159 | Delay starts: 10 s before this name. |
| 00:00:19,804 | Last observation: folder still shows old name. |
| 00:00:20,159 | Delay ends. |
| 00:00:20,162 | End of *Publish*: “original updated then renamed”. |
| 00:00:20,312 | First observation: folder shows new name. |

The old name remained throughout the wait, then the new one replaced it within the next half-second. In the story 6 case, observations likewise show the old name throughout the wait, until 00:00:49,936; they stop 0.2 s before publication, and the folder listing after the run contains only the new name.

<a id="les-échanges-dans-lordre"></a>

### Exchanges in order

The story 6 case: five Gemini calls, then waiting and renaming.

```mermaid
sequenceDiagram
    autonumber
    participant D as 📁 Folder (input = output)
    participant S as SenseDoc AI
    participant G as Gemini (handwritten responses)
    D->>S: the 2018 letter
    S->>S: reads text, splits into 3 chunks
    S->>G: chunk 1, without the list
    G-->>S: 4 keywords
    S->>G: chunk 2
    G-->>S: 4 keywords
    S->>G: chunk 3
    G-->>S: 3 keywords
    S->>G: keywords from the 3 chunks, without text
    G-->>S: 5 keywords for the whole letter
    S->>G: these 5 keywords and the known list, without text
    G-->>S: the same, mapped to the list
    S->>S: date, first names, name
    Note over S,D: 10 s wait: the letter keeps its name
    S->>D: writes searchable version separately
    S->>D: it replaces the letter in one operation
    S->>D: the letter receives the new name
```

Between calls, SenseDoc AI waits until six seconds have elapsed since the previous call, including chunks: the run takes 34.1 s, including 24 s of intervals and a 10 s delay.

<a id="relancer--rien-nest-retraité"></a>

### Rerun: nothing is reprocessed

In the story 7 case, the command was rerun on the same folder five seconds later. It sees the letter under its new name, starting with a `YYYY MM DD` date: the letter is skipped at the first step, without a Gemini call or wait. The rerun summary: `Échecs : 0. Appels Gemini : 0.`

<a id="deux-dossiers-ou-un-seul"></a>

### Two folders or one

```mermaid
flowchart TB
    N["Name generated, then wait for delay"] --> Q{"Is the output folder<br/>the letter's folder?"}
    Q -- "no: two folders" --> C["A searchable copy<br/>is created in output"]
    C --> C1["📄 Original remains intact<br/>in input"]
    Q -- "yes: one folder" --> P{"Is the generated<br/>name free?"}
    P -- no --> X["❌ Failure: letter keeps<br/>its name, intact"]
    P -- yes --> R["Letter is replaced<br/>by its searchable version"]
    R --> R1["📄 then receives the new name"]
```

With two folders, nothing changes since epic 3 except the wait, which also applies: the original remains intact and a copy appears in output after the delay. With one folder, the original is updated because only one copy of the document remains.

<a id="ce-que-ces-essais-montrent-et-ce-quils-ne-montrent-pas"></a>

### What these trials show and do not show

They show, on a real 14-page PDF:

- splitting into three chunks of 19,995, 20,000 and 10,971 characters, one call per chunk, the 6 s interval respected between chunks, recomposition and a term from the letter's end reaching the name;
- clean failure of a PDF whose chunk fails;
- a 10 s wait counted from name generation, the old name visible during waiting, in-place renaming, disappearance of the old name and rerun without reprocessing;
- a final file that opens (14 pages, 50,953 text characters), larger than the downloaded letter (84,782 bytes versus 77,566), because it was rewritten before renaming.

All successful runs end with exit code `0`.

They do not show Gemini's responses to chunks, or whether it would retain a term from a long document's end: story 6 responses are handwritten. Story 6's planned trial with Gemini on the 14 corpus PDFs truncated on December 6 remains to be done, as does story 7's Windows trial.

<a id="ce-qui-ne-va-pas-encore"></a>

### What is still wrong

- **More calls, more time.** Text in *n* chunks costs *n* + 2 calls instead of 2, each waiting for the interval. The quota refusal observed on December 6 after a large submission is not addressed by story 6.
- **Recomposition can go beyond proposals.** Only the prompt asks Gemini to choose among chunk keywords; the code does not check this.
- **One PDF at a time.** On the command line, one PDF's delay holds up all subsequent PDFs. This is intentional: parallel processing is left to the Windows service (story 3).
- **Occupied name.** An already taken generated name makes the PDF fail; suffixes ` 2`, ` 3` are planned for story 3.
- **A known edge case.** If renaming fails after updating, the letter remains under its old name, already searchable; a rerun would process it again, and OCR on a scan might then add a second text layer.

---

## Architecture

<a id="diagramme-des-modules-et-des-classes"></a>

### Module and class diagram

This section is for developers. Conventions follow [epic 3](epic-3_code-wt.md#diagramme-des-modules-et-des-classes): each module is a `«module»` box, graph nodes are private members (`-`) of `graph`, external classes are labeled with their library, and only used members appear. Functions from standard library modules `os` and `time` appear here because the delay and in-place renaming depend on them.

```mermaid
classDiagram
    direction LR
    class cli {
        <<module>>
        +LOGGER : Logger
        +main(argv) int
    }
    class graph {
        <<module>>
        +FIELDS : tuple
        +PROMPT_VARIABLES : dict
        +move(path, target) None
        +publish(document, target) None
        +publish_in_place(document, source, target) None
        +load_prompts(path) dict
        +chunks(text, limit) list
        +listing(entries) str
        +prompt(text, fields, prompts) str
        +parse(reply) dict
        +valid(field, value) bool
        +build_graph(..., max_text, delay) CompiledStateGraph
        -check_name(state)
        -extract(state)
        -ocr(state)
        -analyse(state)
        -recompose(state)
        -validate(state)
        -correct(state)
        -normalise(state)
        -name(state)
        -wait(state)
        -publish_node(state)
        -close(state)
        -step(node, action)
    }
    class naming {
        <<module>>
        +dated_name(name) bool
        +semantic_name(day, people, keywords) str
    }
    class pdf {
        <<module>>
        +read_pdf(document, language, tessdata) tuple
        +document_date(text, creation, stat) date
    }
    class Gemini {
        +calls : int
        +generate(prompt) str
    }
    class State {
        <<TypedDict>>
        +source : Path
        +text : str
        +analysis : dict
        +proposals : list
        +document : Any
        +target : Path
        +error : str
    }
    class os {
        <<stdlib>>
        +link(src, dst)
        +rename(src, dst)
        +replace(src, dst)
    }
    class time {
        <<stdlib>>
        +sleep(seconds)
        +monotonic() float
    }
    class Document {
        <<PyMuPDF>>
        +is_closed : bool
        +save(path)
        +close()
    }
    class StateGraph {
        <<LangGraph>>
        +add_node(name, action)
        +add_conditional_edges(source, path, targets)
        +compile() CompiledStateGraph
    }
    cli ..> graph : build_graph(…, delay)
    cli ..> Gemini : creates
    graph ..> StateGraph : assembles 12 nodes
    graph ..> State : reads and updates
    graph ..> Gemini : generate, n + 2 times per PDF
    graph ..> naming : dated_name, semantic_name…
    graph ..> pdf : read_pdf, document_date
    graph ..> Document : save, close, is_closed
    graph ..> os : link, rename, replace
    graph ..> time : sleep for delay
    State o-- Document : document
```

Dependency direction is unchanged: `cli` prepares everything and starts the graph; `graph` calls `naming`, `pdf` and `Gemini`, which do not know one another. Both stories fit in `cli.py` and `graph.py`; story 6 changes only `graph.py`.

**What story 6 changed:**

- text is split by new function `chunks`, into chunks no larger than `gemini_max_text_chars`; it is no longer truncated and the “text truncated” warning disappears;
- Analyze makes one call per chunk and writes one `morceau i/n` line per call; a chunk without valid keywords is discarded;
- a new Recompose node (function `recompose`) is inserted between Analyze and Validate; for multi-chunk text, it asks Gemini for one to five keywords for the whole document, from each chunk's keywords, without the document;
- `State` gains `proposals`, keywords for each chunk;
- the `recompose` prompt block, with `{proposed}`, becomes mandatory;
- Correct requests keywords again using the first chunk.

**What story 7 changed:**

- optional key `publish_delay_seconds` (default 0) is read and validated like `gemini_min_call_interval_seconds`;
- the output folder may be the input folder: the “separate folders” rule disappears;
- `build_graph` receives the delay, and the Delay node (function `wait`) is inserted between Name and Publish;
- Publish chooses between copying (`publish`, as before) and **in-place renaming** (new function `publish_in_place`);
- renaming without overwriting is extracted from `publish` into `move`, shared by both publication methods;
- Delay's `début` line includes the delay and generated name;
- Close closes the PDF only if still open, since `publish_in_place` closes it before replacing the original.

The graph now has **twelve nodes**. `gemini.py`, `naming.py` and `pdf.py` are unchanged since epic 3, as is `pyproject.toml`: no new dependency.

<a id="diagrammes-de-séquence-des-classes"></a>

### Class sequence diagrams

These four diagrams follow changes class by class and function by function: preparation, a three-chunk PDF through validation, the end of the in-place renaming workflow, then the rerun. Unchanged steps (extract, OCR, normalize) are those in the [epic 3 diagrams](epic-3_code-wt.md#diagrammes-de-séquence-des-classes). As in epic 3, nodes are grouped under “nodes”: these are `build_graph`'s inner functions, called by LangGraph through `step`, which writes the log's `début` and `fin` lines.

<a id="1-préparation--le-prompt-de-recomposition-le-délai-et-le-dossier-unique"></a>

#### 1. Preparation: recomposition prompt, delay and a single folder

```mermaid
sequenceDiagram
    autonumber
    participant cli as cli.main
    participant F as Files
    participant graph as graph
    participant LG as StateGraph (LangGraph)
    cli->>F: reads cas.toml
    cli->>graph: load_prompts(prompts_file)
    graph->>F: reads prompts.toml
    graph-->>cli: blocks, including recompose with {proposed} (otherwise code 2)
    cli->>cli: delay = publish_delay_seconds, otherwise 0
    cli->>cli: rejects boolean, non-numeric, negative or infinite delay (code 2)
    cli->>F: does input folder exist? (no rejection if output = input)
    cli->>F: fixed list of folder files
    cli->>F: opens sensedoc.log in output, here the same folder
    cli->>graph: build_graph(output, …, max_text, float(delay))
    graph->>LG: add_node × 12, including Recompose and Delay
    graph->>LG: Analyze → Recompose → Validate, Name → Delay → Publish
    LG-->>cli: CompiledStateGraph
```

<a id="2-un-pdf-en-trois-morceaux--analyser-recomposer-valider"></a>

#### 2. A three-chunk PDF: analyze, recompose, validate

```mermaid
sequenceDiagram
    autonumber
    participant LG as CompiledStateGraph (LangGraph)
    participant N as build_graph nodes
    participant graph as graph
    participant G as Gemini
    participant J as sensedoc.log
    LG->>N: analyse(state)
    N->>graph: chunks(text, max_text)
    graph-->>N: 3 nonblank chunks
    loop for each chunk i
        N->>graph: prompt(chunk i, ["keywords"], prompts)
        N->>G: generate(request for chunk i)
        G-->>N: JSON: chunk keywords
        N->>graph: parse(response), valid("keywords", …)
        N->>J: « Analyze | chunk i/3 | response received »
    end
    N-->>LG: analysis empty, proposals = 3 lists
    LG->>N: recompose(state)
    N->>G: generate(recompose prompt: the 3 lists, without the document)
    G-->>N: JSON: 1 to 5 keywords
    N-->>LG: analysis = response
    LG->>N: validate(state)
    N->>graph: valid("keywords", …)
    alt invalid response, first time
        LG->>N: correct(state)
        N->>graph: chunks(text, max_text)[0]
        N->>G: generate(request for invalid fields only, first chunk)
    end
```

<a id="3-un-pdf--nommer-temporiser-publier-sur-place"></a>

#### 3. A PDF: name, delay, publish in place

```mermaid
sequenceDiagram
    autonumber
    participant LG as CompiledStateGraph (LangGraph)
    participant N as build_graph nodes
    participant graph as graph
    participant T as time
    participant D as Document (PyMuPDF)
    participant OS as os
    participant F as Folder
    LG->>N: name(state)
    N-->>LG: target = folder / generated name
    LG->>N: step writes « Delay | start | 10 s before … »
    LG->>N: wait(state)
    N->>T: sleep(10)
    N->>F: does the original still exist?
    F-->>N: yes
    LG->>N: publish_node(state)
    N->>N: source.parent == output? yes
    N->>graph: publish_in_place(document, source, target)
    graph->>F: does target exist? no
    graph->>F: creates a .tmp file in the folder
    graph->>D: save(temporary)
    graph->>D: close()
    graph->>OS: replace(temporary, source)
    graph->>graph: move(source, target)
    alt Windows
        graph->>OS: rename(source, target)
    else other systems
        graph->>OS: link(source, target)
        graph->>F: unlink(source)
    end
    LG->>N: close(state)
    N->>D: is_closed? yes: nothing to close
```

<a id="4-la-relance--le-préfixe-de-date"></a>

#### 4. Rerun: the date prefix

```mermaid
sequenceDiagram
    autonumber
    participant cli as cli.main
    participant LG as CompiledStateGraph (LangGraph)
    participant N as build_graph nodes
    participant naming as naming
    participant G as Gemini
    cli->>LG: invoke({source : « 2019 01 31 … .pdf », run})
    LG->>N: check_name(state)
    N->>naming: dated_name(filename)
    naming-->>N: True
    N-->>LG: skipped
    LG->>N: close(state)
    N-->>LG: « skipped: date prefix »
    LG-->>cli: final state, no error
    Note over cli,G: no Gemini call, no wait
```

<a id="référence-des-fonctions"></a>

### Function reference

#### Module `cli` (`src/sensedoc/cli.py`)

| Function | Parameters | Return | Role | Errors |
|---|---|---|---|---|
| `main(argv=None)` | `argv`: command line arguments; `None` reads process arguments | `int`: `0` without failure, `1` if at least one PDF failed | As in epic 3, plus: reads `publish_delay_seconds` (0 if absent) and passes it to `build_graph`; accepts an output folder identical to the input folder. | Boolean, non-numeric, negative or infinite delay, nonexistent input folder, missing `recompose` block or `{proposed}`: exits with code `2` before processing, in addition to epic 3 cases. |

#### Module `graph` (`src/sensedoc/graph.py`)

Bold rows are new or modified.

| Function | Parameters | Return | Role | Errors |
|---|---|---|---|---|
| **`move(path, target)`** | File to rename, new path | nothing | Renames without ever overwriting: `os.rename` on Windows, elsewhere a link to the new name then removal of the old one. | `FileExistsError` if `target` exists; system errors. |
| **`publish(document, target)`** | In-memory PDF, final path | nothing | Unchanged behavior: writes a temporary file in output folder, then renames with `move`. | `FileExistsError` if `target` exists. |
| **`publish_in_place(document, source, target)`** | In-memory PDF, original, final path in same folder | nothing | Checks name is free, writes searchable version to a temporary file, closes PDF, replaces original with temporary file, then renames original with `move`. | `FileExistsError` if `target` exists; write errors, leaving original intact. |
| **`load_prompts(path)`** | Prompt TOML file | `dict`: block → text | Unchanged, but `PROMPT_VARIABLES` now also requires `recompose` with `{proposed}`. | `ValueError` naming the block and missing variable. |
| **`chunks(text, limit)`** | Text, maximum chunk size | `list[str]` | Splits text into consecutive chunks of at most `limit` characters, just after the last space or newline before the limit, at the limit if a word is longer. Concatenating chunks reconstructs the text. | none |
| `listing`, `prompt`, `parse`, `valid` | — | — | Unchanged, see [epic 3](epic-3_code-wt.md#module-graph-srcsensedocgraphpy). | — |
| **`build_graph(…, max_text, delay)`** | Epic 3's parameters, plus delay in seconds | Compiled graph | Defines twelve nodes, wraps them in logging, connects them and compiles the graph. | none during construction |

Nodes:

| Node | Function | Role | Raised error (becomes `error` in state) |
|---|---|---|---|
| Check name, Extract, OCR | `check_name`, `extract`, `ocr` | Unchanged since epic 3. | see epic 3 |
| **Analyze** | `analyse` | One call per nonblank chunk, one `morceau i/n` line per call. One chunk: `analysis` as before. Multiple: `proposals` receives valid lists, others discarded with `WARNING`, and `analysis` stays empty. | HTTP error, quota refusal on any chunk |
| **Recompose** | `recompose` | New. One chunk: nothing to do. No valid chunk: nothing either. Otherwise, a call without document, with lists from each chunk, whose response becomes `analysis`. | HTTP error, quota refusal |
| Validate | `validate` | Unchanged. | invalid response after correction |
| **Correct** | `correct` | Requests invalid fields again on first chunk. | HTTP error, quota refusal |
| Normalize, Name | `normalise`, `name` | Unchanged since epic 3. | see epic 3 |
| **Delay** | `wait` | New. Waits `delay` seconds, then checks original still exists. | `original disparu` |
| **Publish** | `publish_node` | If original is in output folder, `publish_in_place`; otherwise `publish`, as before. | `sortie déjà occupée : <nom>`; write error |
| **Close** | `close` | Closes PDF only if still open; remainder unchanged. | none |
| — | **`step`** | Delay's `début` line includes delay and generated name. | none |
| — | `then`, `after_validation` | Unchanged. | none |

<a id="classe-gemini-modules-naming-et-pdf"></a>

#### Class `Gemini`, modules `naming` and `pdf`

Unchanged: see the [epic 3 reference](epic-3_code-wt.md#référence-des-fonctions).

<a id="constantes"></a>

#### Constants

| Name | Module | Content |
|---|---|---|
| `PROMPT_VARIABLES` | `graph` | variables each prompt block must contain; adds `recompose` and its `{proposed}` variable |
| `LOGGER`, `FIELDS` | `cli`, `graph` | unchanged |

`publish_delay_seconds` is a configuration key, not a code constant; `config.example.toml` shows it in a comment.

<a id="diagramme-de-la-logique-de-traitement"></a>

### Processing logic diagram

The first diagram shows the batch, the second a PDF's workflow. Questions use everyday language; graph node names appear in italics.

```mermaid
flowchart TD
    A([Run SenseDoc AI<br/>with a configuration file]) --> B[Read configuration:<br/>key, Gemini address, folders,<br/>lists, prompts, delay before creation]
    B --> C{Is everything present and valid?<br/>Does the input folder exist?}
    C -- no --> X2([Stop, nothing is processed])
    C -- yes --> L[Capture once<br/>the input folder's files]
    L --> E{Is there another PDF<br/>in this list?}
    E -- yes --> G[[Process this PDF,<br/>including wait]]
    G --> H{Failure?}
    H -- yes --> H1[Count it] --> E
    H -- no --> E
    E -- no --> S([Display summary:<br/>failures, Gemini calls,<br/>quota refusals, duration])
```

```mermaid
flowchart TD
    S([A PDF]) --> N1{Does its name already<br/>start with a date?<br/><i>Check name</i>}
    N1 -- yes --> N10
    N1 -- no --> N2[Open, read text<br/><i>Extract, OCR</i>]
    N2 --> A1[Split text into chunks;<br/>Gemini proposes keywords<br/>for each<br/><i>Analyze</i>]
    A1 --> A2{Multiple chunks?<br/><i>Recompose</i>}
    A2 -- yes --> A3[Gemini selects 1 to 5 keywords<br/>for the whole document]
    A2 -- no --> V
    A3 --> V{Valid response?<br/><i>Validate</i>}
    V -- no, once --> V1[Request again on first chunk<br/><i>Correct</i>] --> V
    V -- yes --> N8[Map to known list,<br/>date, first names, name<br/><i>Normalize, Name</i>]
    N8 --> T[Wait for delay<br/><i>Delay</i>]
    T --> T1{Does the original<br/>still exist?}
    T1 -- no --> N10
    T1 -- yes --> P{Output = original's<br/>folder?<br/><i>Publish</i>}
    P -- no --> P1[Create copy<br/>without overwriting]
    P -- yes --> P2{Generated name free?}
    P2 -- no --> N10
    P2 -- yes --> P3[Write separately, replace original,<br/>then rename it]
    P1 --> N10
    P3 --> N10([Close if needed and record result<br/><i>Close</i>])
```

Any error, including on a single chunk, leads directly to *Close*, which records failure; the next PDF is processed normally. The file list is captured before the first PDF: a PDF renamed during the batch is not revisited in that batch.

For the 2018 letter, in the story 6 case, the path is: Check name → Extract (14 pages) → OCR → Analyze (three chunks, three calls) → Recompose (one call) → Validate → Normalize → Name → Delay (10 s, original exists) → Publish (same folder, name free: update then rename) → Close. Five Gemini calls. On rerun of the story 7 case: Check name (date prefix) → Close.

---

<a id="pas-à-pas--le-code-et-la-lettre-2018"></a>

## Step by step: the code and the 2018 letter

All steps follow the story 6 case end to end. The story 7 case supplements steps 14 and 16: the new name's appearance in the folder and the rerun.

<a id="étape-0--préparer-les-outils-au-chargement-des-modules"></a>

### Step 0 — Prepare tools (when modules load)

Imports are unchanged: `graph.py` already used `json`, `os`, `tempfile` and `time`. The module docstring follows the graph, with `recompose` and `wait`:

`graph.py`, line 1

```python
"""LangGraph orchestration of one PDF: check name, extract, OCR, analyse, recompose, validate, correct, normalise, name, wait, publish, close."""
```

`PROMPT_VARIABLES` now requires a `recompose` block containing `{proposed}`:

`graph.py`, lines 22 to 23

```python
# Each prompt block and the variable it must contain, so a typo cannot silently drop the document or the fields.
PROMPT_VARIABLES = {"intro": ("{fields}",), "keywords": (), "document": ("{text}",), "normalize": ("{known}", "{proposed}"), "recompose": ("{proposed}",)}
```

A PDF's state gains `proposals`, the keywords proposed for each chunk:

`graph.py`, lines 26 to 38

```python
class State(TypedDict, total=False):
    source: Path
    run: str
    skipped: bool
    error: str
    document: Any
    text: str
    warnings: list[str]
    analysis: dict
    proposals: list
    invalid: list[str]
    corrected: bool
    target: Path
```

**For the 2018 letter:** nothing has been read yet.

---

<a id="étape-1--lire-la-configuration--prompts-délai-dossier-unique-main-load_prompts"></a>

### Step 1 — Read configuration: prompts, delay, single folder (`main`, `load_prompts`)

`main` is fully described in [epic 3 step 1](epic-3_code-wt.md#étape-1--lire-la-configuration-la-clé-et-lurl-main). Here is the part changed by story 7:

`cli.py`, lines 43 to 61

```python
        model = config["gemini_model"]
        interval = config.get("gemini_min_call_interval_seconds", 0)
        delay = config.get("publish_delay_seconds", 0)
        max_text = config["gemini_max_text_chars"]
        if not isinstance(model, str) or not model.strip() or not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("gemini_model et gemini_base_url (ou GEMINI_BASE_URL) doivent être des textes non vides")
        if isinstance(interval, bool) or not isinstance(interval, (int, float)) or not 0 <= interval < math.inf:
            raise ValueError("gemini_min_call_interval_seconds doit être un nombre positif ou nul")
        if isinstance(delay, bool) or not isinstance(delay, (int, float)) or not 0 <= delay < math.inf:
            raise ValueError("publish_delay_seconds doit être un nombre positif ou nul")
        if isinstance(max_text, bool) or not isinstance(max_text, int) or max_text <= 0:
            raise ValueError("gemini_max_text_chars doit être un entier strictement positif")
        if not source.is_dir():
            raise ValueError("Le dossier d’entrée doit exister")
        output.mkdir(parents=True, exist_ok=True)
        files = sorted(source.iterdir())
        handler = logging.FileHandler(output / "sensedoc.log", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"sensedoc : {error}\n")
```

1. `delay` is read with `config.get(..., 0)`: without the key, there is no wait and publication behaves as before.
2. It is validated exactly like the Gemini interval two lines above: `True` is rejected (in Python, a boolean is an integer), as is a non-numeric value, and the value must be finite and nonnegative. Otherwise exit with code `2` before processing.
3. The `source == output` condition is gone: only existence of the input folder is still required. The message follows: “The input folder must exist”.
4. `files` is captured here, once: a PDF renamed during the batch does not appear there under its new name and is therefore not reprocessed in the same batch.
5. `sensedoc.log` is opened in `output`, therefore in the input folder for in-place renaming. The file does not end in `.pdf`, so the loop excludes it.

`gemini_max_text_chars` is read as before; only its meaning changes with story 6, as the example configuration's comment explains. The delay key follows:

`config.example.toml`, lines 15 to 20

```toml
# Nombre maximal de caractères du texte extrait envoyés à Gemini par appel : un texte plus long est découpé en morceaux de cette taille,
# analysés chacun par un appel, puis leurs mots-clés sont recomposés par un appel de plus ; tout le texte est analysé.
gemini_max_text_chars = 200000
# Attente facultative en secondes entre le nom généré et la création de la sortie (0 par défaut), distincte de l’intervalle Gemini.
# Avec output_dir identique à input_dir, le PDF est renommé sur place après ce délai : il garde son ancien nom pendant l’attente.
# publish_delay_seconds = 10
```

Prompts are read by unchanged `load_prompts` ([epic 3 step 1](epic-3_code-wt.md#étape-1--lire-la-configuration-la-clé-et-lurl-main)); since it iterates over `PROMPT_VARIABLES`, a file without `recompose`, or whose block lacks `{proposed}`, now stops the command with code `2`. The block added to the example:

`prompts.example.toml`, lines 28 to 32

```toml
recompose = '''
Réponds uniquement par un objet JSON {"keywords": [...]}.
Un long document a été analysé par morceaux. Mots-clés proposés pour chaque morceau, dans l’ordre du document : {proposed}
Choisis parmi ces mots-clés d’un à cinq mots-clés distincts, représentatifs du document entier, du plus au moins important.
Écris chaque mot-clé retenu comme dans les propositions.'''
```

The prompt requests one to five keywords representative of the whole document, most to least important, **chosen from** chunk keywords and written the same way.

**For the 2018 letter:** the story 6 trial configuration (local file, outside repository):

`cas.toml` (story 6 trial), lines 1 to 11

```toml
input_dir = "dossier"
output_dir = "dossier"
ocr_languages = "eng"
names_file = "names.toml"
keywords_file = "keywords.toml"
prompts_file = "prompts.example.toml"
gemini_model = "gemini-flash-lite-latest"
gemini_base_url = "http://127.0.0.1:8765/v1beta"
gemini_min_call_interval_seconds = 6
gemini_max_text_chars = 20000
publish_delay_seconds = 10
```

`input_dir` and `output_dir` point to the same folder; before story 7, this run stopped here with code `2`. `gemini_max_text_chars = 20000` splits the letter; the story 7 trial used the same configuration with `200000`. `gemini_base_url` points to the local server responding instead of Gemini. Its handwritten chunk responses, and recomposition and normalization responses:

`faux_gemini6.py` (trial server, outside repository), lines 3 to 9

```python
PIECES = [  # a word found only in the piece, and the keywords answered for it
    ("Performance vs. the S&P 500", ["book value", "GAAP", "earnings", "stocks"]),
    ("float", ["insurance", "float", "GEICO", "repurchase"]),
    ("watched Bill operate", ["American Tailwind", "investments", "annual meeting"]),
]
RECOMPOSED = ["insurance", "stocks", "earnings", "American Tailwind", "GEICO"]
NORMALISED = ["insurance", "action", "performance", "American Tailwind", "GEICO"]
```

The server recognizes each chunk by a phrase found only in that chunk, then returns the list written for it.

---

<a id="étape-2--passer-le-délai-au-graphe-main-suite"></a>

### Step 2 — Pass the delay to the graph (`main`, continued)

`cli.py`, lines 63 to 67

```python
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    LOGGER.setLevel(logging.INFO)
    LOGGER.addHandler(handler)
    gemini = Gemini(base_url, model.strip(), key, float(interval))
    graph = build_graph(output, language, tessdata, gemini, names, keywords, keywords_path, prompts, max_text, float(delay))
```

The delay is converted to `float` and passed to `build_graph` as the final parameter, after the `max_text` text limit, now used as chunk size. The `Gemini` client retains its own interval: the two waits are separate.

`graph.py`, lines 126 to 137

```python
def build_graph(
    output: Path,
    language: str,
    tessdata: str | None,
    gemini: Gemini,
    names: list[str],
    keywords: list[tuple[str, list[str]]],
    keywords_path: Path,
    prompts: dict[str, str],
    max_text: int,
    delay: float,
):
```

**For the 2018 letter:** `max_text` is `20000`, `delay` `10.0`, Gemini interval `6.0`.

---

<a id="étape-3--assembler-le-graphe-avec-recomposer-et-temporiser-build_graph"></a>

### Step 3 — Assemble the graph with Recompose and Delay (`build_graph`)

`graph.py`, lines 291 to 309

```python
    nodes = [
        ("Vérifier le nom", check_name), ("Extraire", extract), ("OCR", ocr), ("Analyser", analyse),
        ("Recomposer", recompose), ("Valider", validate), ("Corriger", correct), ("Normaliser", normalise), ("Nommer", name), ("Temporiser", wait),
        ("Publier", publish_node), ("Clore", close),
    ]
    graph = StateGraph(State)
    for node, action in nodes:
        graph.add_node(node, step(node, action))
    graph.add_edge(START, "Vérifier le nom")
    for node, following in [
        ("Vérifier le nom", "Extraire"), ("Extraire", "OCR"), ("OCR", "Analyser"), ("Analyser", "Recomposer"),
        ("Recomposer", "Valider"),
        ("Corriger", "Valider"), ("Normaliser", "Nommer"), ("Nommer", "Temporiser"), ("Temporiser", "Publier"),
        ("Publier", "Clore"),
    ]:
        graph.add_conditional_edges(node, then(following), [following, "Clore"])
    graph.add_conditional_edges("Valider", after_validation, ["Corriger", "Normaliser", "Clore"])
    graph.add_edge("Clore", END)
    return graph.compile()
```

1. `("Recomposer", recompose)` goes between Analyze and Validate, `("Temporiser", wait)` between Name and Publish.
2. Edges follow: Analyze → Recompose → Validate, and Name → Delay → Publish. All pass through `then`, like the others: an error goes directly to Close.
3. `after_validation` is unchanged: a valid PDF goes to Normalize, otherwise Correct.

The graph has twelve nodes. Recompose is always present, even for single-chunk text where it does nothing: the graph trace is the same for all PDFs. Delay is a node rather than a wait hidden in Publish: it appears in the trace and the “original disappeared” failure has its own node.

**For the 2018 letter:** the graph is built once, before the first PDF.

---

<a id="étape-4--vérifier-le-nom-extraire-ocr-check_name-extract-ocr"></a>

### Step 4 — Check name, extract, OCR (`check_name`, `extract`, `ocr`)

These three nodes are unchanged: see [epic 3 step 5](epic-3_code-wt.md#étape-5--vérifier-le-nom-extraire-ocr-check_name-extract-ocr).

**For the 2018 letter:**

```
2026-01-01 00:00:16,032 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Vérifier le nom | début
2026-01-01 00:00:16,032 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Vérifier le nom | fin | 0.000 s | à traiter
2026-01-01 00:00:16,033 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Extraire | début
2026-01-01 00:00:16,076 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Extraire | fin | 0.043 s | 14 page(s), 50953 caractères natifs
2026-01-01 00:00:16,077 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | OCR | début
2026-01-01 00:00:16,104 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | OCR | fin | 0.027 s | 50966 caractères
```

The 50,966 `OCR` characters are the 50,953 native characters plus the 13 newlines joining the 14 pages.

---

<a id="étape-5--découper-le-texte-chunks"></a>

### Step 5 — Split text (`chunks`)

`graph.py`, lines 87 to 94

```python
def chunks(text: str, limit: int) -> list[str]:
    """Consecutive pieces of at most limit characters, cut after a space or newline unless a word is longer than limit."""
    pieces = []
    while len(text) > limit:
        cut = max(text.rfind(" ", 0, limit), text.rfind("\n", 0, limit)) + 1 or limit
        pieces.append(text[:cut])
        text = text[cut:]
    return pieces + [text]
```

1. While remaining text exceeds the limit, the function finds the last space and last newline **before** the limit, and splits just after whichever is later. The separator remains at the end of the chunk.
2. If there is no separator, `rfind` returns `-1` on both sides, `max(...) + 1` is `0`, and `or limit` splits at the limit: a word longer than the limit is split, the only case where a word is split.
3. The final chunk is what remains. Nothing is lost or repeated: concatenating chunks reconstructs the exact text.

**For the 2018 letter:** with a 20,000 limit, three chunks, measured by a script calling repository functions `read_pdf` and `chunks` on the letter:

| Chunk | Characters | Ends with | Content |
|---|---|---|---|
| 1 | 19,995 | a space | beginning of the letter, through the middle of a sentence about Berkshire's liquidity |
| 2 | 20,000 | a space | middle, including insurance, *float* and GEICO |
| 3 | 10,971 | a newline | ending, including “The American Tailwind” (pages 12 and 13) and the annual meeting |

The first chunk ends 5 characters before the limit to avoid splitting “Berkshire”.

---

<a id="étape-6--analyser-chaque-morceau-analyse"></a>

### Step 6 — Analyze each chunk (`analyse`)

`graph.py`, lines 163 to 184

```python
    def analyse(state):
        # A blank chunk (pages end with newlines) has nothing to analyse: no call for it.
        pieces = [piece for piece in chunks(state["text"], max_text) if piece.strip()]
        proposals = []
        for number, piece in enumerate(pieces, 1):
            # One line per call: the node itself has a single start/end pair.
            label = f"{state['source'].name} | {state['run']} | Analyser | morceau {number}/{len(pieces)}"
            try:
                reply = parse(gemini.generate(prompt(piece, list(FIELDS), prompts)))
            except Exception as error:
                LOGGER.error("%s | erreur : %s", label, error)
                raise
            proposed = reply.get("keywords")
            if len(pieces) == 1 or valid("keywords", proposed):
                proposals.append(proposed)
                LOGGER.info("%s | réponse reçue", label)
            else:
                LOGGER.warning("%s | mots-clés invalides : écartés", label)
        if len(pieces) == 1:
            return {"analysis": reply}, "réponse reçue", logging.INFO
        # The analysis stays empty until Recomposer: with no valid piece, Valider asks again on the first piece.
        return {"analysis": {}, "proposals": proposals}, f"{len(pieces)} morceaux, {len(proposals)} valides", logging.INFO
```

1. Text is split by `chunks`, and chunks containing only spaces or newlines are discarded: `read_pdf` joins pages with a newline, and a final chunk may contain only these separators. There is nothing to analyze, so no call.
2. Each chunk goes in a separate call using the epic 3 request: `prompt` is unchanged and receives the chunk instead of truncated text. The known keyword list is still not sent with text.
3. The node has a single pair of `début` and `fin` lines written by `step`; it therefore writes its own line per call, `morceau i/n`. If a call fails, the line identifies the chunk as `ERROR`, then the error propagates and the PDF fails.
4. For multi-chunk text, a response without valid keywords (unreadable JSON, empty list, more than five) is discarded with `WARNING`. Others go into `proposals`.
5. One chunk: response becomes `analysis`, as before, and Validate judges it. Multiple chunks: `analysis` stays empty until recomposition.
6. The old `shortcut:` comment and “text truncated” warning are gone.

**For the 2018 letter:** three calls. The first starts immediately; the next two each wait for the 6-second interval, hence the node's 12 seconds.

```
2026-01-01 00:00:16,105 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Analyser | début
2026-01-01 00:00:16,114 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Analyser | morceau 1/3 | réponse reçue
2026-01-01 00:00:22,107 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Analyser | morceau 2/3 | réponse reçue
2026-01-01 00:00:28,107 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Analyser | morceau 3/3 | réponse reçue
2026-01-01 00:00:28,107 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Analyser | fin | 12.002 s | 3 morceaux, 3 valides
```

The three handwritten responses (see step 1): `book value`, `GAAP`, `earnings`, `stocks` for chunk 1; `insurance`, `float`, `GEICO`, `repurchase` for chunk 2; `American Tailwind`, `investments`, `annual meeting` for chunk 3. All are valid.

---

<a id="étape-7--quand-un-morceau-échoue"></a>

### Step 7 — When a chunk fails

The same node on the attempt that failed a few seconds earlier. The local trial server did not find its response-selection marker in chunk 2 and closed the connection without responding. This is a trial tool failure, not a SenseDoc AI failure; it nevertheless genuinely exercised a chunk's error path:

```
2026-01-01 00:00:00,000 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-06 | Analyser | début
2026-01-01 00:00:00,007 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-06 | Analyser | morceau 1/3 | réponse reçue
2026-01-01 00:00:06,011 ERROR 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-06 | Analyser | morceau 2/3 | erreur : Remote end closed connection without response
2026-01-01 00:00:06,012 ERROR 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-06 | Analyser | fin | 6.012 s | erreur : Remote end closed connection without response
2026-01-01 00:00:06,012 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-06 | Clore | début
2026-01-01 00:00:06,013 ERROR 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-06 | Clore | fin | 0.000 s | échec : Remote end closed connection without response
```

1. The `morceau 2/3 | erreur` line identifies the failed chunk, then the node's ending repeats the error.
2. `then` sends state directly to Close: no recomposition, name, wait or publication.
3. The summary counts two calls, for chunks 1 and 2, and one failure. The letter kept its name: the next run processed it under that name at step 4.

---

<a id="étape-8--recomposer-sans-le-document-recompose"></a>

### Step 8 — Recompose without the document (`recompose`)

`graph.py`, lines 186 to 199

```python
    def recompose(state):
        proposals = state.get("proposals")
        if proposals is None:
            return {}, "un seul morceau", logging.INFO
        if not proposals:
            return {}, "aucun morceau valide : rien à recomposer", logging.WARNING
        # Call without the document: Gemini only picks among the keywords proposed for each piece.
        # shortcut: only the prompt restricts the answer to proposed keywords, so Gemini may return a term no chunk proposed; filter on membership, as in normalise, if that happens.
        request = prompts["recompose"].replace("{proposed}", json.dumps(proposals, ensure_ascii=False))
        analysis = parse(gemini.generate(request))
        kept = analysis.get("keywords")
        if not valid("keywords", kept):
            return {"analysis": analysis}, "réponse invalide", logging.WARNING
        return {"analysis": analysis}, "retenus : " + ", ".join(kept), logging.INFO
```

1. Without `proposals`, text fit in one chunk: nothing to recompose, no call.
2. An empty `proposals` list means no chunk produced valid keywords: no call either. `analysis` stays empty and Validate sends to Correct, which requests again on the first chunk.
3. Otherwise, the request is the `recompose` block, where `{proposed}` receives each chunk's lists as JSON, in document order. **The document is not sent.**
4. The response becomes `analysis`, valid or not: Validate decides, as for an analysis response.
5. The `shortcut:` comment identifies a limitation: only the prompt asks to choose among proposals. Gemini could return a term proposed by no chunk; filtering, as `normalise` does, would suffice if this occurred.

**For the 2018 letter:** the request, produced by a script calling repository `load_prompts` and replacing `{proposed}` as `recompose` does:

```
Réponds uniquement par un objet JSON {"keywords": [...]}.
Un long document a été analysé par morceaux. Mots-clés proposés pour chaque morceau, dans l’ordre du document : [["book value", "GAAP", "earnings", "stocks"], ["insurance", "float", "GEICO", "repurchase"], ["American Tailwind", "investments", "annual meeting"]]
Choisis parmi ces mots-clés d’un à cinq mots-clés distincts, représentatifs du document entier, du plus au moins important.
Écris chaque mot-clé retenu comme dans les propositions.
```

The handwritten response selects five of eleven proposals: `insurance` and `GEICO` from chunk 2, `stocks` and `earnings` from chunk 1, `American Tailwind` from chunk 3. The node's 6 seconds are the interval since the chunk 3 call.

```
2026-01-01 00:00:28,108 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Recomposer | début
2026-01-01 00:00:34,107 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Recomposer | fin | 5.999 s | retenus : insurance, stocks, earnings, American Tailwind, GEICO
```

---

<a id="étape-9--valider-corriger-sur-le-premier-morceau-validate-correct"></a>

### Step 9 — Validate, correct using the first chunk (`validate`, `correct`)

`validate` is unchanged ([epic 3 step 7](epic-3_code-wt.md#étape-7--valider-validate-valid)). `correct` changes only one expression:

`graph.py`, lines 209 to 214

```python
    def correct(state):
        invalid = state["invalid"]
        reply = parse(gemini.generate(prompt(chunks(state["text"], max_text)[0], invalid, prompts)))
        # Only the faulty fields are replaced: valid fields of the first answer are kept.
        analysis = {**state["analysis"], **{field: reply.get(field) for field in invalid}}
        return {"analysis": analysis, "corrected": True}, f"redemandé : {', '.join(invalid)}", logging.WARNING
```

Correction sends the first chunk, `chunks(state["text"], max_text)[0]`, instead of the first `max_text` characters. For multi-chunk text, it therefore requests whole-document keywords again based only on the beginning: this is the story's choice, a single targeted retry.

**For the 2018 letter:** recomposition is valid on the first attempt.

```
2026-01-01 00:00:34,108 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Valider | début
2026-01-01 00:00:34,108 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Valider | fin | 0.000 s | valide
```

---

<a id="étape-10--normaliser-et-nommer-normalise-name"></a>

### Step 10 — Normalize and name (`normalise`, `name`)

These two nodes are unchanged: see epic 3 [steps 8](epic-3_code-wt.md#étape-8--normaliser-avec-la-liste-connue-sans-le-document-normalise-listing) and [9](epic-3_code-wt.md#étape-9--nommer-name-resolve_entries-semantic_name). They receive recomposed keywords just as they received those from a single call. Mentioned people and date are still calculated on **all** text by code, without Gemini.

**For the 2018 letter:** normalization, whose response is also handwritten, maps `stocks` to `action` and `earnings` to `performance`, two known-list keywords. `insurance`, `American Tailwind` and `GEICO` are absent: Name appends them to `keywords.toml`. People (`Charlie Warren`) and date (`2019 01 31`) match epic 3.

```
2026-01-01 00:00:34,108 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Normaliser | début
2026-01-01 00:00:40,108 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Normaliser | fin | 5.999 s | ramenés : stocks → action, earnings → performance
2026-01-01 00:00:40,108 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Nommer | début
2026-01-01 00:00:40,116 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Nommer | fin | 0.008 s | 2019 01 31 Charlie Warren insurance action performance American Tailwind GEICO.pdf ; mots-clés ajoutés : insurance, American Tailwind, GEICO
```

`keywords.toml` (story 6 trial, outside repository), lines 27 to 37 after running: last entry of December 6's 28 lines, then three learned keywords.

```toml
[[keyword]]
name = "acquisition"

[[keyword]]
name = "insurance"

[[keyword]]
name = "American Tailwind"

[[keyword]]
name = "GEICO"
```

---

<a id="étape-11--annoncer-lattente-dans-le-journal-step"></a>

### Step 11 — Announce the wait in the log (`step`)

`graph.py`, lines 269 to 281

```python
    def step(node, action):
        def run(state):
            pdf, run_id = state["source"].name, state["run"]
            detail = f" | {delay:g} s avant {state['target'].name}" if node == "Temporiser" else ""
            LOGGER.info("%s | %s | %s | début%s", pdf, run_id, node, detail)
            start = time.monotonic()
            try:
                update, result, level = action(state)
            except Exception as error:
                update, result, level = {"error": str(error) or type(error).__name__}, f"erreur : {error}", logging.ERROR
            LOGGER.log(level, "%s | %s | %s | fin | %.3f s | %s", pdf, run_id, node, time.monotonic() - start, result)
            return update
        return run
```

1. `step` wraps each node as before: a `début` line, action, a `fin` line with duration and result.
2. Only the `detail` line is new: for Delay, `début` ends with delay and generated name. Format `:g` writes `10.0` as `10`.
3. The delay is written by `step` rather than the node: there is still only one `début` line per node, keeping graph traces paired. Analyze's `morceau i/n` lines are added between the two without replacing them.

**For the 2018 letter:** the start line, written one millisecond after Name ends:

```
2026-01-01 00:00:40,117 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Temporiser | début | 10 s avant 2019 01 31 Charlie Warren insurance action performance American Tailwind GEICO.pdf
```

---

<a id="étape-12--attendre-puis-vérifier-loriginal-wait"></a>

### Step 12 — Wait, then check the original (`wait`)

`graph.py`, lines 241 to 245

```python
    def wait(state):
        time.sleep(delay)
        if not state["source"].exists():
            raise ValueError("original disparu")
        return {}, f"{delay:g} s écoulées avant {state['target'].name}", logging.INFO
```

1. `time.sleep(delay)` blocks the whole batch: the next PDF starts only after this one is published. With `delay = 0`, the call returns immediately.
2. After waiting, the original must still exist. If moved or deleted meanwhile, `ValueError("original disparu")`: `step` logs it, `then` sends state to Close, and no output is created.
3. The result repeats delay and generated name on the `fin` line.

`wait` does not touch the file: during the wait, the original keeps its name and content.

**For the 2018 letter:** in the story 6 case, the wait lasts 10.001 s.

```
2026-01-01 00:00:50,118 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Temporiser | fin | 10.001 s | 10 s écoulées avant 2019 01 31 Charlie Warren insurance action performance American Tailwind GEICO.pdf
```

Folder observations show the old name at the start of waiting…

`surveillance6.txt` (story 6 trial observations, outside repository), lines 50 to 51

```
00:00:40.311 05_berkshire_hathaway_2018_shareholder_letter.pdf|
00:00:40.820 05_berkshire_hathaway_2018_shareholder_letter.pdf|
```

… and at the end, through the final observation, 0.2 s before publication:

`surveillance6.txt`, lines 68 to 69

```
00:00:49.430 05_berkshire_hathaway_2018_shareholder_letter.pdf|
00:00:49.936 05_berkshire_hathaway_2018_shareholder_letter.pdf|
```

---

<a id="étape-13--choisir-la-publication-publish_node"></a>

### Step 13 — Choose publication method (`publish_node`)

`graph.py`, lines 247 to 256

```python
    def publish_node(state):
        source, target = state["source"], state["target"]
        try:
            if source.parent == output:
                publish_in_place(state["document"], source, target)
                return {}, "original mis à jour puis renommé", logging.INFO
            publish(state["document"], target)
        except FileExistsError:
            raise ValueError(f"sortie déjà occupée : {target.name}") from None
        return {}, "publié", logging.INFO
```

1. If the original is in the output folder (`source.parent == output`), use in-place renaming: `publish_in_place`. Both paths are absolute and resolved by `main`, so comparison is direct.
2. Otherwise, `publish` creates a copy as before.
3. In both cases an occupied name raises `FileExistsError`, translated as `sortie déjà occupée : <nom>`.
4. The result states which path was taken.

**For the 2018 letter:** original and output are in `dossier`: in-place renaming.

---

<a id="étape-14--mettre-à-jour-loriginal-puis-le-renommer-publish_in_place-move"></a>

### Step 14 — Update the original, then rename it (`publish_in_place`, `move`)

`graph.py`, lines 60 to 73

```python
def publish_in_place(document: pymupdf.Document, source: Path, target: Path) -> None:
    """Update the original with the searchable version, then rename it; the original is replaced only once fully written."""
    # shortcut: a name created after this check, or a failed move, leaves the updated original under its old name; reserve the target first if concurrent writers appear.
    if target.exists():
        raise FileExistsError(target)
    with tempfile.NamedTemporaryFile(dir=source.parent, suffix=".tmp", delete=False) as file:
        temporary = Path(file.name)
    try:
        document.save(temporary)
        document.close()  # Windows refuses to replace an open file.
        os.replace(temporary, source)
    finally:
        temporary.unlink(missing_ok=True)
    move(source, target)
```

1. The generated name is checked **before any writing**: if it already exists, the original is untouched.
2. The searchable version is written to a `.tmp` file in the **same folder**, keeping the subsequent replacement within the same filesystem.
3. The PDF is closed before replacement: the comment notes that Windows refuses to replace an open file.
4. `os.replace` replaces the original with the temporary file in one operation: the original is replaced only once the new version is fully written. If `save` fails, `os.replace` does not occur and `finally` deletes the temporary file: the original remains intact under its name.
5. Finally, `move` gives the updated original the generated name.
6. The `shortcut:` comment identifies the known limitation: a file created under the generated name between checking and `move`, or a failed `move`, leaves the updated original under its old name. Nothing is lost or overwritten, but the PDF fails. Reserving the name first would suffice if multiple programs wrote to the folder.

Renaming without overwriting:

`graph.py`, lines 41 to 47

```python
def move(path: Path, target: Path) -> None:
    """Rename without ever overwriting: FileExistsError if target exists."""
    if os.name == "nt":
        os.rename(path, target)
    else:
        os.link(path, target)
        path.unlink()
```

1. On Windows, `os.rename` refuses to overwrite an existing file.
2. Elsewhere, `os.rename` would overwrite without warning: `move` therefore creates a second name for the same file with `os.link`, which fails if the name exists, then deletes the old name.

This is the mechanism `publish` already used; it is now shared:

`graph.py`, lines 50 to 57

```python
def publish(document: pymupdf.Document, target: Path) -> None:
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False) as file:
        temporary = Path(file.name)
    try:
        document.save(temporary)
        move(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
```

**For the 2018 letter:** in the story 6 case, publication takes 3 ms.

```
2026-01-01 00:00:50,119 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Publier | début
2026-01-01 00:00:50,122 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Publier | fin | 0.003 s | original mis à jour puis renommé
```

In the story 7 case, the observation after publication shows the new name and the old one has disappeared:

`surveillance.txt` (story 7 trial observations, outside repository), lines 40 to 41

```
00:00:19.804 05_berkshire_hathaway_2018_shareholder_letter.pdf|
00:00:20.312 2019 01 31 Charlie Warren Berkshire Hathaway investissement performance action.pdf|
```

The final file has 14 pages and 50,953 text characters. It is 84,782 bytes, versus 77,566 for the downloaded letter: it is indeed the version rewritten by `publish_in_place`, then renamed, rather than the original merely renamed. Both cases produce an 84,782-byte file.

---

<a id="étape-15--clore-sans-refermer-close"></a>

### Step 15 — Close without closing twice (`close`)

`graph.py`, lines 258 to 267

```python
    def close(state):
        if state.get("document") is not None and not state["document"].is_closed:
            state["document"].close()
        if state.get("skipped"):
            return {}, "ignoré : préfixe de date", logging.INFO
        if state.get("error"):
            return {}, f"échec : {state['error']}", logging.ERROR
        if state.get("warnings"):
            return {}, f"publié avec OCR incomplet : {state['target'].name}", logging.WARNING
        return {}, f"publié : {state['target'].name}", logging.INFO
```

1. `publish_in_place` already closed the PDF. Closing it twice would be unnecessary; `not state["document"].is_closed` prevents this.
2. The rest is unchanged: the result states whether the PDF was skipped, failed or published.

**For the 2018 letter:** in the story 6 case,

```
2026-01-01 00:00:50,123 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Clore | début
2026-01-01 00:00:50,123 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-05 | Clore | fin | 0.000 s | publié : 2019 01 31 Charlie Warren insurance action performance American Tailwind GEICO.pdf
2026-01-01 00:00:50,124 INFO bilan | Échecs : 0. Appels Gemini : 5. Refus de quota : 0. Durée : 34.1 s.
```

The batch lasted 34.1 s: four 6 s intervals (chunks 2 and 3, recomposition, normalization), the 10 s delay and about 0.1 s of work. Five Gemini calls. The console displays the summary; the log path is abbreviated here:

```
Traitement terminé. Échecs : 0. Appels Gemini : 5. Refus de quota : 0. Durée : 34.1 s. Journal : …/cas6/dossier/sensedoc.log
```

Exit code: `0`.

---

<a id="étape-16--relancer-sans-retraiter-check_name"></a>

### Step 16 — Rerun without reprocessing (`check_name`)

`graph.py`, lines 138 to 141

```python
    def check_name(state):
        if dated_name(state["source"].name):
            return {"skipped": True}, "ignoré : préfixe de date", logging.INFO
        return {}, "à traiter", logging.INFO
```

`check_name` is unchanged: a name starting with a `YYYY MM DD` date is skipped ([epic 2 step 5](epic-2_code-wt.md#étape-5--vérifier-le-nom-check_name)). It prevents reprocessing: after in-place renaming, the letter's name starts with `2019 01 31`.

**For the 2018 letter:** in the story 7 case, the command is rerun five seconds later with the same configuration. The log receives, after the first run:

`sensedoc.log` (story 7 trial), lines 22 to 26

```
2026-01-01 00:00:25,550 INFO 2019 01 31 Charlie Warren Berkshire Hathaway investissement performance action.pdf | run-07 | Vérifier le nom | début
2026-01-01 00:00:25,550 INFO 2019 01 31 Charlie Warren Berkshire Hathaway investissement performance action.pdf | run-07 | Vérifier le nom | fin | 0.000 s | ignoré : préfixe de date
2026-01-01 00:00:25,550 INFO 2019 01 31 Charlie Warren Berkshire Hathaway investissement performance action.pdf | run-07 | Clore | début
2026-01-01 00:00:25,550 INFO 2019 01 31 Charlie Warren Berkshire Hathaway investissement performance action.pdf | run-07 | Clore | fin | 0.000 s | ignoré : préfixe de date
2026-01-01 00:00:25,551 INFO bilan | Échecs : 0. Appels Gemini : 0. Refus de quota : 0. Durée : 0.0 s.
```

No Gemini call, no wait, exit code `0`. The folder contains the renamed letter and `sensedoc.log`.

---

<a id="étape-17--vérifier-sans-attendre-les-tests"></a>

### Step 17 — Verify without waiting (tests)

Tests cannot actually wait ten seconds per case or six seconds between chunks. They replace the `time` module seen by `graph` and the one seen by `gemini` with two controlled clocks:

`tests/test_cli.py`, lines 102 to 114

```python
    def advance(self, seconds):
        """Controlled clock of the Gemini client: the interval elapses without waiting."""
        self.now += seconds

    def sleep(self, seconds):
        """Controlled clock of the Temporiser node: records each wait and what exists at that moment, without waiting."""
        if seconds > 0:
            self.waits.append({
                "seconds": seconds, "outputs": self.outputs(), "log": self.log(),
                "sources": {file.name for file in self.source.glob("*.pdf")}, "calls": len(self.gemini.prompts),
            })
            if self.on_wait:
                self.on_wait()
```

`tests/test_cli.py`, lines 127 to 134

```python
        console = io.StringIO()
        clock = Mock(wraps=time, sleep=self.sleep)
        gemini_clock = Mock(wraps=time, sleep=self.advance, monotonic=lambda: self.now)
        with patch("sensedoc.gemini.urllib.request.urlopen", self.gemini), patch("sensedoc.graph.time", clock), \
                patch("sensedoc.gemini.time", gemini_clock), contextlib.redirect_stdout(console):
            code = main(["--config", str(self.config)])
        self.console = console.getvalue()
        return code
```

1. The `graph` clock (story 7) does not wait: its `sleep` **records** each delay and folder state at that moment. Only positive waits are recorded. `on_wait` enables action during waiting: the disappeared-original test deletes the PDF there.
2. The `gemini` clock (story 6) advances fictional time, `now`, instead of waiting: call intervals are respected without actual waiting. The pacing test, formerly waiting around ten seconds, no longer waits; the suite drops from about 20 s to 2 s.

Eight tests cover story 7: delays of 5 then 10 s (nothing published before waiting ends), zero or absent delay, one PDF at a time, disappeared original, invalid delays (`-1`, `"cinq"`, `inf`, `true`), in-place renaming followed by rerun without a Gemini call, occupied name, write failure.

Eleven tests cover story 6, replacing the old truncation test: short text in one call, long text in three chunks then recomposed (recomposition request without text excerpts, chunks reconstructing text), splitting between words, final-chunk keyword reaching the name, missing `recompose` block, interval between chunks, invalid recomposition requested again on first chunk, discarded invalid chunk, no valid chunk, failed chunk, blank final chunk not sent. 61 tests pass, including 47 in `tests/test_cli.py`.

---

<a id="mesurer-la-complexité-vous-même"></a>

## Measure complexity yourself

The program totals 670 lines, 562 excluding blank lines and comments (docstrings count as code, as in previous epics). A script measured the story 6 trial code.

| File | Lines | Lines of code | Functions | Role |
|---|---|---|---|---|
| `cli.py` | 94 | 84 | 1: `main` | configuration, delay, batch loop, summary |
| `graph.py` | 309 | 254 | 10 at module level (`move`, `publish`, `publish_in_place`, `load_prompts`, `chunks`, `listing`, `prompt`, `parse`, `valid`, `build_graph`), plus 16 inside `build_graph`: 12 nodes, `step` and its `run`, `then`, `after_validation`; 1 `State` class | graph, nodes, logging, prompts, chunking, recomposition, normalization, delay, publication |
| `gemini.py` | 44 | 40 | 2 methods of the `Gemini` class, unchanged | HTTP call, pacing, counters |
| `naming.py` | 103 | 79 | 8, unchanged | first names, keywords, name |
| `pdf.py` | 120 | 105 | 4, unchanged | native text, OCR, date |
| `tests/test_cli.py` | 778 | — | 47 tests | batch, OCR, name, normalization, failures, tracing, pacing, configuration, chunking, recomposition, delay, in-place renaming |
| `tests/test_naming.py` | 110 | — | 14 tests | people, keywords, name |

Comparison with epic 3 and the intermediate stage after story 7 alone:

| Metric | Epic 3 | After story 7 | Epic 4 (stories 6 and 7) |
|---|---|---|---|
| Code files | 5 | 5 | 5 (2 modified since epic 3: `cli.py`, `graph.py`) |
| Lines / lines of code | 589 / 494 | 627 / 526 | 670 / 562 |
| Functions | 36 (including 14 inside `build_graph`) | 39 (including 15 inner functions) | 41 (including 16 inner functions) |
| Graph nodes | 10 | 11 | 12 |
| Gemini calls per PDF without correction | 2 | 2 | 2 if text fits in one chunk, *n* + 2 for *n* chunks |
| Classes | 2: `Gemini`, `State` | 2 | 2, unchanged |
| Direct dependencies | 2: PyMuPDF, LangGraph | 2 | 2, unchanged |
| Tests | 43 (617 lines) | 51 (729 lines) | 61 (888 lines), all passing |

Some reference points for assessment:

- **Dependencies.** None new: chunking, delay and renaming use standard library `time`, `os`, `tempfile` and `json`.
- **Longest function.** `build_graph`, 184 lines (139 in epic 3), remains a container; its longest node is now `analyse`, 22 lines, ahead of `normalise` (15) and `recompose` (14). `chunks` has 8, `wait` 5, `publish_in_place` 14. The longest standalone function is `main`, 73 lines (70 in epic 3).
- **Business logic.** Story 6 rests on three choices: splitting between words without overlap (`chunks`), one call per chunk, and Gemini recomposition without the document instead of a local frequency rule. Story 7 adds three more: waiting in its own node (`wait`), a one-line test choosing in-place renaming (`source.parent == output`), and `publish_in_place`'s “check, write separately, replace, rename” order.
- **Delicate areas.** The split calculation, `max(...) + 1 or limit`, handling a found separator and an overlong word on the same line. The dual role of `analysis` in `analyse`: populated for one chunk, empty for multiple chunks until Recompose. The operation order in `publish_in_place`, protecting the original, the document's sole copy, and closing before `os.replace`, required by Windows, hence `close`'s tolerant closing.
- **What the code does not do yet.**
  - **Recomposition is not constrained by code**, identified by `recompose`'s `shortcut:` comment: only the prompt asks to choose among chunk keywords.
  - **More calls per long document.** Text in *n* chunks costs *n* + 2 calls, each after the interval; the quota refusal after a large submission observed on December 6 is outside story 6's scope. Correction of invalid recomposition rereads only the first chunk.
  - **An excessive finite delay.** `publish_delay_seconds = 1e300` passes validation (the value is finite), then `time.sleep` raises `OverflowError` in Delay: every PDF fails, originals intact, instead of exiting with code `2`. This case was identified during story 7 review and left unchanged.
  - **The `publish_in_place` shortcut**, identified by its `shortcut:` comment: a name appearing between check and rename, or a rename failure, leaves the updated original under its old name, failed. A rerun reprocesses it; on a scan, OCR might add a second text layer (unverified).
  - **Real trials.** Chunking has not been tried with Gemini: the planned trial on the 14 corpus PDFs truncated on December 6 remains to be done. Windows-specific steps have not been tried on any real case: `os.rename` inside `move` and closing before `os.replace`; tests and trials ran on Linux, where `move` uses `os.link`.
  - **Avoid repeating OCR on a page already processed by OCR**: deferred in `_bmad-output/deferred-work.md`, for a story to be created. It would also address the second text layer in the edge case above.
  - **Outside both stories' scope**: delay between PDF arrival and processing, occupied-name suffixes ` 2`, ` 3`, the Windows service and recovery (story 3), processing other PDFs during a delay. No retry after quota refusal.

Ponytail is visible in the choices: no new module or dependency, an eight-line chunking function, a recomposition node reusing `normalise`'s pattern, a five-line wait node, and renaming without overwriting extracted from `publish` to be shared rather than duplicated.
