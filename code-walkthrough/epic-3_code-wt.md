<a id="sensedoc-ai-pas-à-pas--deux-appels-à-gemini-une-liste-de-mots-clés-normalisés-et-les-lettres-de-berkshire-hathaway"></a>

# SenseDoc AI step by step: two Gemini calls, a normalized keyword list and the Berkshire Hathaway letters

This document covers the third delivery: **story 5**, “Find a PDF through a normalized keyword list”, and the settings added just before it (configurable key, URL and prompts, limit on text sent to Gemini).

Log dates, times and run identifiers have been replaced with neutral values; durations and intervals are preserved.

It opens with a **simple end-to-end view**, readable without knowing the code: what happens to an annual shareholder letter, and the results for the complete test corpus batch. Architecture and a code walkthrough follow for readers who want the details.

**The case followed.** This is a real trial with the real Gemini API, run on December 6, 2026 on the **test corpus**: 74 public PDFs downloaded by the `sample/corpus_80_pdfs_kit.zip` kit (corporate reports, AI and data research papers, economic reports; six of the 80 URLs did not respond). Settings:

- model `gemini-flash-lite-latest`, `gemini_min_call_interval_seconds = 6`, `gemini_max_text_chars = 200000`;
- prompts from `prompts.example.toml`;
- a keyword list reset from `keywords.example.toml`, containing only `inflation` and its synonyms;
- a list of eight first names associated with the corpus: Warren, Charlie, Jamie, Jensen, Mario, Daron, Erik, Satoshi.

The document followed is **`05_berkshire_hathaway_2018_shareholder_letter.pdf`**, Warren Buffett's 2018 shareholder letter, the fifth PDF in the batch. The four previous letters have already populated the keyword list, making normalization visible.

Each code block is copied from the repository by a script, with its file and line numbers. Each log block is copied from `corpus/output/sensedoc.log`, produced by the trial.

---

<a id="en-bref--une-lettre-de-bout-en-bout"></a>

## Overview: a letter from end to end

<a id="ce-qui-entre-ce-qui-sort"></a>

### Input and output

```
Entrée : 05_berkshire_hathaway_2018_shareholder_letter.pdf
Sortie : 2019 01 31 Charlie Warren Berkshire Hathaway investissement performance action.pdf
```

Read the name from left to right: **the date**, then **first names mentioned** (most frequent first), then **keywords** (most important first). The original file remains intact; the named copy is stored in the output folder.

<a id="le-parcours-en-six-étapes"></a>

### The workflow in six steps

```mermaid
flowchart LR
    A["📄 The 2018 letter<br/>14 pages"] --> B["1. Read the text<br/>50,966 characters"]
    B --> C["2. Gemini reads the letter<br/>and proposes 5 keywords"]
    C --> D["3. Gemini compares<br/>with the known list"]
    D --> E["4. Find the date<br/>and first names"]
    E --> F["5. Construct the name"]
    F --> G["📁 6. Store the copy<br/>in the output folder"]
```

1. **Read the text.** The letter has native text: nothing needs OCR recognition.
2. **Gemini reads the letter**, alone, without knowing the keyword list, and proposes: `berkshire`, `hathaway`, `investment`, `earnings`, `stocks`.
3. **Gemini compares these proposals with the list**, without seeing the letter again. The four previous letters added `Berkshire Hathaway`, `investissement`, `action`, `performance`… Each proposal with an equivalent in the list is replaced by it.
4. **The date** is the first complete date in the text, January 31, 2019; **the first names** are the most frequently occurring listed names: Charlie, then Warren.
5. **The name** assembles everything. Since `berkshire` and `hathaway` both became `Berkshire Hathaway`, only four keywords remain.
6. **The copy** is saved under this name.

<a id="pourquoi-deux-appels-à-gemini"></a>

### Why two Gemini calls

```mermaid
flowchart TB
    subgraph A1["Call 1: what does this document say?"]
        L["📄 The letter"] --> G1(["Gemini"])
        G1 --> P["berkshire · hathaway · investment<br/>earnings · stocks"]
    end
    subgraph A2["Call 2: what have we called it before?"]
        P --> G2(["Gemini"])
        K["📋 The known list<br/>Berkshire Hathaway · investissement<br/>action · performance · rapport…"] --> G2
        G2 --> R["Berkshire Hathaway · investissement<br/>performance · action"]
    end
```

The first call sees the document but not the list: it describes what it reads, without being tempted to copy known keywords. The second sees the list but not the document: it only translates each proposal into the vocabulary already used, and SenseDoc AI accepts only a keyword actually present in the list. The two roles were separated after a trial in which Gemini, given the list with the document, copied keywords unrelated to the document (BMAD journal, [milestone 11](../docs/journal-bmad.md#moment-11) and [milestone 13](../docs/journal-bmad.md#moment-13)).

<a id="les-échanges-dans-lordre"></a>

### Exchanges in order

```mermaid
sequenceDiagram
    autonumber
    participant E as 📥 Input folder
    participant S as SenseDoc AI
    participant G as Gemini
    participant L as 📋 Keyword list
    participant O as 📤 Output folder
    E->>S: the 2018 letter
    S->>S: reads text (no page needs recognition)
    S->>G: text, without the list
    G-->>S: 5 proposed keywords
    S->>L: reads known list (8 keywords)
    S->>G: proposals and list, without text
    G-->>S: the same, mapped to the list
    S->>S: date, first names, name
    S->>O: named searchable copy
```

Between the two Gemini calls, SenseDoc AI waits until six seconds have elapsed since the previous call to remain below the service's call limit.

<a id="la-même-société-le-même-vocabulaire"></a>

### The same company, the same vocabulary

The eleven Berkshire Hathaway letters, from 2014 to 2024, were processed consecutively. The first established the vocabulary; the next ten reused it, although Gemini proposed different English words each time (`investment`, `shareholder`, `stock`, `earnings`, `business`):

| Letter | Filename keywords |
|---|---|
| 2014 | Berkshire Hathaway investissement action entreprise rapport |
| 2015 | Berkshire Hathaway performance investissement rapport action |
| 2016 | Berkshire Hathaway investissement action rapport |
| 2017 | Berkshire Hathaway performance investissement action acquisition |
| **2018** | **Berkshire Hathaway investissement performance action** |
| 2019 | Berkshire Hathaway investissement performance insurance action |
| 2020 | Berkshire Hathaway investissement action entreprise performance |
| 2021 | Berkshire Hathaway performance investissement action entreprise |
| 2022 | Berkshire Hathaway investissement action dividende bourse |
| 2023 | Berkshire Hathaway munger buffett investissement action |
| 2024 | Berkshire Hathaway investissement action insurance |

A search for `Berkshire Hathaway investissement` finds all eleven letters. Without normalization, searches would have needed `investment`, `investissement` and `berkshire`.

<a id="le-lot-complet"></a>

### The complete batch

```mermaid
pie showData
    title 74 corpus PDFs
    "Published" : 72
    "Published, incomplete OCR" : 1
    "Failure (quota refusal)" : 1
```

```mermaid
pie showData
    title Keyword normalization, per PDF
    "At least one keyword mapped" : 49
    "No keyword mapped" : 24
    "Failure during normalization" : 1
```

In 20 minutes (1,182 seconds), 148 Gemini calls, two per PDF. Some keyword mappings copied from the log: `language model → large language model` (seven papers), `fault tolerance → fault-tolerant`, `image synthesis → image generation`, `distributed file system → système distribué`, `harmlessness → safety`.

**What is still wrong**, visible in this batch:

- **Dates.** The selected date is the first complete date in the text. For the 2018 letter, it is January 31, 2019, mentioned in the body, rather than February 23, 2019, the signature date. Elsewhere, the error is greater: `2030 08 30` for the 2015 letter, `1942 03 11` for the 2021 letter, `1911 08 07` for the ReAct paper.
- **Two languages mixed.** Prompts are French and documents English: the list contains both `investissement`, `action`, `système distribué` and `artificial intelligence`, `large language model`. The first learned keyword wins.
- **Excessive grouping.** The second call sometimes maps to a related but different keyword: `gpt-4 → GPT-3`, `Transformer → artificial intelligence`, `dynamo → database`, `delta lake → columnar storage`.
- **A rapidly growing list**: 190 keywords learned from 73 PDFs.
- **Authors' first names**: in research papers, `Jamie`, `Mario` or `Erik` are authors or people cited in references, rather than the subject.
- **Long reports**: 14 texts exceed 200,000 characters and are read only partly (story 6). The only failure occurs precisely after sending 200,000 characters: the subsequent normalization is refused by the quota (HTTP 429).

---

## Architecture

<a id="diagramme-des-modules-et-des-classes"></a>

### Module and class diagram

This section is for developers. Each module is a `«module»` box, graph nodes are private members (`-`) of `graph` because they are defined inside `build_graph`, and external classes are labeled with their library. Only used members appear.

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
        +publish(document, target) None
        +load_prompts(path) dict
        +listing(entries) str
        +prompt(text, fields, prompts) str
        +parse(reply) dict
        +valid(field, value) bool
        +build_graph(...) CompiledStateGraph
        -check_name(state)
        -extract(state)
        -ocr(state)
        -analyse(state)
        -validate(state)
        -correct(state)
        -normalise(state)
        -name(state)
        -publish_node(state)
        -close(state)
        -step(node, action)
    }
    class naming {
        <<module>>
        +DATE_PREFIX : Pattern
        +FORBIDDEN : Pattern
        +dated_name(name) bool
        +clean(value) str
        +load_entries(path, table, field) list
        +load_names(path) list
        +load_keywords(path) list
        +detect_names(text, names) list
        +resolve_entries(proposed, entries, path, table) tuple
        +semantic_name(day, people, keywords) str
    }
    class pdf {
        <<module>>
        +read_pdf(document, language, tessdata) tuple
        +document_date(text, creation, stat) date
    }
    class Gemini {
        +url : str
        +key : str
        +interval : float
        +calls : int
        +quota_refusals : int
        +last_start : float
        +generate(prompt) str
    }
    class State {
        <<TypedDict>>
        +source : Path
        +run : str
        +skipped : bool
        +error : str
        +document : Any
        +text : str
        +warnings : list
        +analysis : dict
        +invalid : list
        +corrected : bool
        +target : Path
    }
    class StateGraph {
        <<LangGraph>>
        +add_node(name, action)
        +add_edge(start, end)
        +add_conditional_edges(source, path, targets)
        +compile() CompiledStateGraph
    }
    class CompiledStateGraph {
        <<LangGraph>>
        +invoke(input) dict
    }
    class Document {
        <<PyMuPDF>>
        +is_pdf : bool
        +needs_pass : bool
        +metadata : dict
        +save(path)
        +close()
    }
    class Page {
        <<PyMuPDF>>
        +get_text()
        +get_textpage_ocr(language, dpi, full, tessdata)
    }
    cli ..> Gemini : creates
    cli ..> graph : load_prompts, build_graph
    cli ..> naming : load_names, load_keywords
    cli ..> CompiledStateGraph : invoke per PDF
    graph ..> StateGraph : assemble
    StateGraph ..> CompiledStateGraph : compile
    graph ..> State : reads and updates
    graph ..> Gemini : generate, twice per PDF
    graph ..> naming : naming rules
    graph ..> pdf : read_pdf, document_date
    graph ..> Document : opens, publishes, closes
    State o-- Document : document
    pdf ..> Page : reads and updates
    Document "1" *-- "1..*" Page
```

Dependency direction is unchanged since [epic 2](epic-2_code-wt.md): `cli` prepares everything and starts the graph; `graph` calls `naming`, `pdf` and `Gemini`, which do not know one another. Prompts are read by `graph`, their sole consumer.

**What changed since the epic 2 walkthrough:**

- the Gemini key can be read from local configuration as a fallback: the `GEMINI_API_KEY` variable still takes precedence;
- the API URL no longer has a default in code: `GEMINI_BASE_URL`, otherwise `gemini_base_url`, otherwise exit with code `2`;
- prompts are read from `prompts_file`, and each block must contain its variables (`load_prompts`, `PROMPT_VARIABLES`);
- text sent to Gemini is limited by the required `gemini_max_text_chars` setting instead of the `MAX_PROMPT_TEXT` constant; truncation is logged;
- **topics disappear**; only one keyword list remains, `keywords_file`. Gemini proposes one to five keywords; new keywords are appended to the file;
- the name becomes `YYYY MM DD Firstname1 Firstname2 Firstname3 word1 … word5.pdf`;
- a PDF requires **two Gemini calls**: Analyze, without the list, then the new Normalize node, without the document.

The code still fits in five files: `cli.py`, `graph.py` and `naming.py` are modified; `gemini.py` is unchanged since epic 2 and `pdf.py` since epic 1. This document refers to previous walkthroughs for unchanged code.

<a id="diagrammes-de-séquence-des-classes"></a>

### Class sequence diagrams

These three diagrams follow a complete run, class by class and function by function: preparation by `main`, then a PDF's passage through the graph's ten nodes. Nodes (`check_name`, `analyse`…) are grouped under “nodes”: these are `build_graph`'s inner functions, called by LangGraph through `step`, which writes the log's `début` and `fin` lines. Solid arrows are calls, dotted arrows returns.

Each `generate` call first waits until `gemini_min_call_interval_seconds` has elapsed since the previous call, regardless of which node calls it. A node error is logged by `step` and sends the state directly to `close`, bypassing subsequent nodes.

<a id="1-préparation-une-fois-par-lancement"></a>

#### 1. Preparation, once per run

```mermaid
sequenceDiagram
    autonumber
    participant cli as cli.main
    participant naming as naming
    participant graph as graph
    participant LG as StateGraph (LangGraph)
    participant G as Gemini
    participant F as Files
    cli->>F: reads config.toml, GEMINI_API_KEY, GEMINI_BASE_URL
    cli->>naming: load_names(names_file)
    naming->>F: reads names.toml
    naming-->>cli: first names
    cli->>naming: load_keywords(keywords_file)
    naming->>F: reads keywords.toml
    naming-->>cli: known keywords and synonyms
    cli->>graph: load_prompts(prompts_file)
    graph->>F: reads prompts.toml
    graph-->>cli: blocks intro, keywords, document, normalize
    cli->>G: Gemini(base_url, model, key, interval)
    cli->>graph: build_graph(output, …, gemini, names, keywords, prompts, max_text)
    graph->>LG: StateGraph(State)
    graph->>LG: add_node × 10, add_edge, add_conditional_edges
    graph->>LG: compile()
    LG-->>cli: CompiledStateGraph
```

<a id="2-un-pdf--lire-analyser-valider"></a>

#### 2. A PDF: read, analyze, validate

```mermaid
sequenceDiagram
    autonumber
    participant cli as cli.main
    participant LG as CompiledStateGraph (LangGraph)
    participant N as build_graph nodes
    participant graph as graph
    participant naming as naming
    participant pdf as pdf
    participant D as Document / Page (PyMuPDF)
    participant G as Gemini
    cli->>LG: invoke({source, run})
    LG->>N: check_name(state)
    N->>naming: dated_name(filename)
    naming-->>N: False: to process
    LG->>N: extract(state)
    N->>D: pymupdf.open(source), get_text() per page
    D-->>N: Document
    LG->>N: ocr(state)
    N->>pdf: read_pdf(document, language, tessdata)
    pdf->>D: Page.get_text(), get_textpage_ocr() if needed
    pdf-->>N: text, warnings
    LG->>N: analyse(state)
    N->>graph: prompt(text[:max_text], ["keywords"], prompts)
    N->>G: generate(request without the known list)
    G-->>N: JSON: proposed keywords
    N->>graph: parse(response)
    LG->>N: validate(state)
    N->>graph: valid("keywords", value)
    graph->>naming: clean(keyword)
    alt invalid response, first time
        LG->>N: correct(state)
        N->>G: generate(request for invalid fields only)
        G-->>N: requested fields
        LG->>N: validate(state)
    end
```

<a id="3-un-pdf--normaliser-nommer-publier"></a>

#### 3. A PDF: normalize, name, publish

```mermaid
sequenceDiagram
    autonumber
    participant cli as cli.main
    participant LG as CompiledStateGraph (LangGraph)
    participant N as build_graph nodes
    participant graph as graph
    participant naming as naming
    participant pdf as pdf
    participant D as Document (PyMuPDF)
    participant G as Gemini
    participant F as Files
    LG->>N: normalise(state)
    N->>graph: listing(known keywords)
    N->>G: generate(proposals and list, without the document)
    G-->>N: JSON: keywords mapped to the list
    N->>graph: parse(response), valid(…)
    LG->>N: name(state)
    N->>naming: detect_names(text, names)
    N->>naming: resolve_entries(keywords, list, keywords_file, "keyword")
    naming->>F: appends new keywords to keywords.toml
    N->>pdf: document_date(text, creationDate, stat)
    N->>naming: semantic_name(date, first names, keywords)
    naming-->>N: YYYY MM DD Firstnames keywords.pdf
    LG->>N: publish_node(state)
    N->>graph: publish(document, target)
    graph->>D: save(temporary file)
    graph->>F: link to final name, without overwriting
    LG->>N: close(state)
    N->>D: close()
    LG-->>cli: final state: target or error
    cli->>F: summary in sensedoc.log
```

<a id="référence-des-fonctions"></a>

### Function reference

#### Module `cli` (`src/sensedoc/cli.py`)

| Function | Parameters | Return | Role | Errors |
|---|---|---|---|---|
| `main(argv=None)` | `argv`: command line arguments; `None` reads process arguments | `int`: `0` without failure, `1` if at least one PDF failed | Reads TOML, then key and URL (environment variable first, configuration second), first names, keywords, prompts and Gemini settings; creates client and graph; runs graph on each PDF; writes summary. | Missing key or URL, invalid configuration, list or prompt, missing `gemini_max_text_chars` or value other than a positive integer: exits with code `2` before processing. A graph error on one PDF is logged and the batch continues. |

#### Module `graph` (`src/sensedoc/graph.py`)

| Function | Parameters | Return | Role | Errors |
|---|---|---|---|---|
| `publish(document, target)` | In-memory PDF, final path | nothing | Unchanged, see [epic 2](epic-2_code-wt.md#module-graph-srcsensedocgraphpy). | `FileExistsError` if `target` exists. |
| `load_prompts(path)` | Prompt TOML file | `dict`: block → text | Reads prompts and checks that `intro`, `keywords`, `document` and `normalize` are nonempty strings containing their variables. | `ValueError` naming the block and missing variable; TOML and read errors. |
| `listing(entries)` | Known keywords and synonyms | `str` | Writes the known list, one `- name (synonyms: …)` line per keyword, or `(aucun)`. | none |
| `prompt(text, fields, prompts)` | Already truncated text, requested fields, prompts | `str`: request | Assembles `intro` (with `{fields}`), requested field blocks and `document` (with `{text}`). Never sends the known list. | none |
| `parse(reply)` | Text returned by Gemini | `dict` | Unchanged: anything other than a JSON object produces `{}`. | none |
| `valid(field, value)` | Field name, received value | `bool` | A list of one to five strings, nonempty after cleaning. | none |
| `build_graph(output, language, tessdata, gemini, names, keywords, keywords_path, prompts, max_text)` | Output folder, Tesseract languages and folder, Gemini client, first names, keywords and their file path, prompts, text limit | Compiled graph | Defines ten nodes, wraps them in logging, connects them and compiles the graph. | none during construction |

The nodes. Bold rows are new or modified.

| Node | Function | Role | Raised error (becomes `error` in state) |
|---|---|---|---|
| Check name | `check_name` | Unchanged. | none |
| Extract | `extract` | Unchanged. | unreadable or protected PDF |
| OCR | `ocr` | Unchanged. | insufficient text |
| **Analyze** | `analyse` | First call: keywords based on text limited to `max_text` characters. Logs truncation as `WARNING`. | HTTP error, quota refusal |
| **Validate** | `validate` | Same logic, on the `keywords` field alone. | invalid response after correction |
| **Correct** | `correct` | Same logic, with limited text and file-based prompts. | HTTP error, quota refusal |
| **Normalize** | `normalise` | New. Second call, without the document: maps each proposal to a known keyword or keeps it. No call without a known list. Invalid response leaves proposals unchanged. | HTTP error, quota refusal |
| **Name** | `name` | People, keywords, date, name; appends new keywords to the file. | keyword file write error |
| Publish | `publish_node` | Unchanged. | occupied output path |
| Close | `close` | Unchanged. | none |
| — | `step`, `then` | Unchanged. | none |
| — | **`after_validation`** | A valid PDF now goes to Normalize instead of Name. | none |

<a id="classe-gemini-srcsensedocgeminipy"></a>

#### Class `Gemini` (`src/sensedoc/gemini.py`)

Unchanged: `__init__` and `generate` are described in the [epic 2 reference](epic-2_code-wt.md#classe-gemini-srcsensedocgeminipy).

#### Module `naming` (`src/sensedoc/naming.py`)

| Function | Parameters | Return | Role | Errors |
|---|---|---|---|---|
| `dated_name`, `clean`, `load_entries`, `load_names`, `detect_names` | — | — | Unchanged, see [epic 2](epic-2_code-wt.md#module-naming-srcsensedocnamingpy). | — |
| `load_keywords(path)` | Keyword file | list of `(name, synonyms)` | `load_entries` on `[[keyword]]` tables. Replaces `load_themes`. | same as `load_entries` |
| `resolve_entries(proposed, entries, path, table)` | Proposed terms, known terms, file, table name | `(selected terms, added terms)` | Generalized `resolve_themes`: maps a synonym or different case to the known term; appends an unknown term as `[[table]]` to the file and in-memory list. | file write errors |
| `semantic_name(day, people, keywords)` | Date, people, keywords | `str` | Assembles cleaned parts, without topics. | none |

#### Module `pdf` (`src/sensedoc/pdf.py`)

Unchanged: see the [epic 1 reference](epic-1_code-wt.md#module-pdf-srcsensedocpdfpy).

<a id="constantes"></a>

#### Constants

| Name | Module | Content |
|---|---|---|
| `LOGGER` | `cli`, `graph` | the `sensedoc` logger, written to `sensedoc.log` |
| `FIELDS` | `graph` | the sole field requested from Gemini: `keywords` |
| `PROMPT_VARIABLES` | `graph` | variables each prompt block must contain |
| `DATE_PREFIX`, `FORBIDDEN` | `naming` | unchanged |
| `MONTHS`, `MONTH_PATTERN`, `CONTENT_DATE` | `pdf` | unchanged, see epic 1 |

Removed: `GEMINI_BASE_URL` from `cli` (no default URL) and `MAX_PROMPT_TEXT` from `graph` (replaced by `gemini_max_text_chars`).

<a id="diagramme-de-la-logique-de-traitement"></a>

### Processing logic diagram

The first diagram shows the batch, the second a PDF's workflow. Questions use everyday language; graph node names appear in italics.

```mermaid
flowchart TD
    A([Run SenseDoc AI<br/>with a configuration file]) --> B[Read configuration:<br/>key, Gemini address, folders,<br/>first names, keywords, prompts]
    B --> C{Is everything<br/>present and valid?}
    C -- no --> X2([Stop, nothing is processed])
    C -- yes --> E{Is there another PDF<br/>in the input folder?}
    E -- yes --> G[[Process this PDF]]
    G --> H{Failure?}
    H -- yes --> H1[Count it] --> E
    H -- no --> E
    E -- no --> S([Display summary:<br/>failures, Gemini calls,<br/>quota refusals, duration])
```

```mermaid
flowchart TD
    S([A PDF]) --> N1{Does its name already<br/>start with a date?<br/><i>Check name</i>}
    N1 -- yes --> N10
    N1 -- no --> N2[Open the PDF<br/><i>Extract</i>]
    N2 --> N3[Recognize text<br/>on scanned pages<br/><i>OCR</i>]
    N3 --> N4[Gemini reads the document<br/>and proposes 1 to 5 keywords<br/><i>Analyze</i>]
    N4 --> N5{Valid response?<br/><i>Validate</i>}
    N5 -- no, once --> N6[Request again<br/><i>Correct</i>] --> N5
    N5 -- yes --> N7[Gemini maps proposals<br/>to the known list<br/><i>Normalize</i>]
    N7 --> N8[Date, first names, name;<br/>learn new keywords<br/><i>Name</i>]
    N8 --> N9[Save the copy<br/>without overwriting<br/><i>Publish</i>]
    N9 --> N10([Close and record the result<br/><i>Close</i>])
```

Any error (unreadable PDF, empty text, Gemini refusal, invalid response twice, occupied name) leads directly to *Close*, which records failure; the next PDF is processed normally. An invalid *Normalize* response is not an error: the PDF continues with proposed keywords. Each step is wrapped by `step`, which writes a `début` and a `fin` line with duration and result.

For the 2018 letter, the path is: Check name → Extract (14 pages) → OCR (nothing to recognize) → Analyze → Validate (valid on first attempt) → Normalize (five keywords mapped) → Name → Publish → Close. Two Gemini calls.

---

<a id="pas-à-pas--le-code-et-la-lettre-2018"></a>

## Step by step: the code and the 2018 letter

<a id="étape-0--préparer-les-outils-au-chargement-des-modules"></a>

### Step 0 — Prepare tools (when modules load)

`cli.py`, lines 1 to 15

```python
import argparse
import logging
import math
import os
from pathlib import Path
import time
import tomllib
import uuid

from .gemini import Gemini
from .graph import build_graph, load_prompts
from .naming import load_keywords, load_names


LOGGER = logging.getLogger("sensedoc")
```

`cli.py` imports `load_prompts` from `graph` and `load_keywords` from `naming`. The `GEMINI_BASE_URL` constant is gone: the code no longer knows any API address.

`graph.py`, lines 1 to 23

```python
"""LangGraph orchestration of one PDF: check name, extract, OCR, analyse, validate, correct, normalise, name, publish, close."""

import json
import logging
import os
from pathlib import Path
import tempfile
import time
import tomllib
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
import pymupdf

from .gemini import Gemini
from .naming import clean, dated_name, detect_names, resolve_entries, semantic_name
from .pdf import document_date, read_pdf


LOGGER = logging.getLogger("sensedoc")
FIELDS = ("keywords",)
# Each prompt block and the variable it must contain, so a typo cannot silently drop the document or the fields.
PROMPT_VARIABLES = {"intro": ("{fields}",), "keywords": (), "document": ("{text}",), "normalize": ("{known}", "{proposed}")}
```

1. `tomllib` reads the prompt file.
2. `resolve_entries` replaces `resolve_themes`.
3. `FIELDS` now contains only `keywords`.
4. `PROMPT_VARIABLES` specifies the required variables for each prompt block. The comment explains why: a typo must not silently remove the document or field list from the request.
5. `State` is unchanged: keywords live in `analysis`, as before.

`naming.py` changes only its docstring; its imports and constants are those of [epic 2 step 0](epic-2_code-wt.md#étape-0--préparer-les-outils-au-chargement-des-modules).

**For the 2018 letter:** nothing has been read yet.

---

<a id="étape-1--lire-la-configuration-la-clé-et-lurl-main"></a>

### Step 1 — Read configuration, key and URL (`main`)

`cli.py`, lines 18 to 58

```python
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Nommer et rendre recherchables les PDF d’un dossier.")
    parser.add_argument("--config", type=Path, required=True, help="Fichier de configuration TOML")
    args = parser.parse_args(argv)
    config_path = args.config.resolve()
    try:
        with config_path.open("rb") as file:
            config = tomllib.load(file)
        # The environment variable wins over the local, git-ignored config file.
        key = os.environ.get("GEMINI_API_KEY", "").strip() or str(config.get("gemini_api_key", "")).strip()
        if not key:
            raise ValueError("clé Gemini absente : définir GEMINI_API_KEY ou gemini_api_key dans la configuration")
        base_url = os.environ.get("GEMINI_BASE_URL", "").strip() or config.get("gemini_base_url", "")
        source = (config_path.parent / config["input_dir"]).resolve()
        output = (config_path.parent / config["output_dir"]).resolve()
        language = config.get("ocr_languages", "eng")
        tessdata = config.get("tessdata_dir")
        if not isinstance(language, str) or not language.strip():
            raise ValueError("ocr_languages doit contenir au moins une langue")
        if tessdata is not None:
            tessdata = str((config_path.parent / tessdata).resolve())
        names = load_names((config_path.parent / config["names_file"]).resolve())
        keywords_path = (config_path.parent / config["keywords_file"]).resolve()
        keywords = load_keywords(keywords_path)
        prompts = load_prompts((config_path.parent / config["prompts_file"]).resolve())
        model = config["gemini_model"]
        interval = config.get("gemini_min_call_interval_seconds", 0)
        max_text = config["gemini_max_text_chars"]
        if not isinstance(model, str) or not model.strip() or not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("gemini_model et gemini_base_url (ou GEMINI_BASE_URL) doivent être des textes non vides")
        if isinstance(interval, bool) or not isinstance(interval, (int, float)) or not 0 <= interval < math.inf:
            raise ValueError("gemini_min_call_interval_seconds doit être un nombre positif ou nul")
        if isinstance(max_text, bool) or not isinstance(max_text, int) or max_text <= 0:
            raise ValueError("gemini_max_text_chars doit être un entier strictement positif")
        if not source.is_dir() or source == output:
            raise ValueError("Le dossier d’entrée doit exister et être distinct du dossier de sortie")
        output.mkdir(parents=True, exist_ok=True)
        files = sorted(source.iterdir())
        handler = logging.FileHandler(output / "sensedoc.log", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"sensedoc : {error}\n")
```

1. TOML is read **before** the key, since the key may be stored there.
2. The key: `GEMINI_API_KEY` if set and nonempty, otherwise configuration's `gemini_api_key`. Without a key, exit with code `2`.
3. The URL follows the same rule: `GEMINI_BASE_URL`, otherwise `gemini_base_url`, otherwise an empty string, rejected below together with the model.
4. `keywords_file` replaces `themes_file`, and `prompts_file` is new. A missing key raises `KeyError`, hence code `2`. An old `themes_file` still present is simply ignored.
5. `gemini_max_text_chars` is required (`config[...]`, not `config.get`) and must be a strictly positive integer; `True` is rejected, as for the interval.
6. Paths are relative to the configuration file: `corpus/corpus.toml` therefore points to `corpus/input` and `corpus/output`.

Keywords are read by `load_entries`, described in [epic 2 step 1](epic-2_code-wt.md#étape-1--lire-la-clé-et-la-configuration-main):

`naming.py`, lines 75 to 76

```python
def load_keywords(path: Path) -> list[tuple[str, list[str]]]:
    return load_entries(path, "keyword", "synonyms")
```

Prompts:

`graph.py`, lines 53 to 61

```python
def load_prompts(path: Path) -> dict[str, str]:
    with path.open("rb") as file:
        prompts = tomllib.load(file)
    for block, variables in PROMPT_VARIABLES.items():
        value = prompts.get(block)
        missing = [variable for variable in variables if not isinstance(value, str) or variable not in value]
        if not isinstance(value, str) or not value.strip() or missing:
            raise ValueError(f"{path.name} : {block} doit être un texte non vide" + (f" contenant {', '.join(missing)}" if missing else ""))
    return prompts
```

1. For each expected block, the function checks that it exists, is a nonempty string and contains its variables. The `keywords` block has no variable; `normalize` has two, `{known}` and `{proposed}`.
2. The error names the file, block and missing variables, for example `prompts.toml : normalize doit être un texte non vide contenant {known}`. The run stops before any processing.

The prompt file used for the trial:

`prompts.example.toml`, lines 1 to 27

```toml
# Prompts envoyés à Gemini, relus à chaque lancement.
# Premier appel (analyse) : intro, keywords et document, sans la liste des mots-clés connus.
# Second appel (normalisation) : normalize seul, sans le document.
# Variables remplacées par SenseDoc AI : {fields} dans intro, {text} dans document,
# {proposed} (mots-clés proposés) et {known} (mots-clés connus et leurs synonymes) dans normalize.

intro = "Réponds uniquement par un objet JSON contenant le ou les champs : {fields}."

keywords = '''
"keywords" : liste d’un à cinq mots-clés distincts qui décrivent le sujet de ce document, du plus au moins important.
Chaque mot-clé est court (un ou deux mots), au singulier.'''

document = '''
Document :
{text}'''

normalize = '''
Réponds uniquement par un objet JSON {"keywords": [...]}.
Mots-clés proposés pour un document, dans l’ordre : {proposed}
Pour chacun, si la liste ci-dessous contient un mot-clé ou un synonyme de même sens, remplace-le par ce mot-clé de la liste, écrit comme dans la liste ; sinon garde-le tel quel.
Renvoie autant de mots-clés, dans le même ordre.
Liste :
{known}'''
```

**For the batch:** model `gemini-flash-lite-latest`, interval `6`, limit `200000`. The keyword list starts from the example, with a single entry:

`keywords.example.toml`, lines 1 to 7

```toml
# Mots-clés de référence et leurs synonymes, comparés sans tenir compte de la casse.
# Gemini reçoit cette liste pour réutiliser les mêmes mots-clés d’un PDF à l’autre.
# SenseDoc AI ajoute les mots-clés appris en fin de fichier, sans modifier les lignes existantes.

[[keyword]]
name = "inflation"
synonyms = ["hausse des prix", "price increase"]
```

---

<a id="étape-2--créer-le-client-gemini-et-le-graphe-main-suite"></a>

### Step 2 — Create the Gemini client and graph (`main`, continued)

`cli.py`, lines 60 to 66

```python
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    LOGGER.setLevel(logging.INFO)
    LOGGER.addHandler(handler)
    gemini = Gemini(base_url, model.strip(), key, float(interval))
    graph = build_graph(output, language, tessdata, gemini, names, keywords, keywords_path, prompts, max_text)
    errors = 0
    start = time.monotonic()
```

`build_graph` receives keywords and their path instead of topics, plus prompts and the text limit. The `Gemini` client is created as in [epic 2 step 2](epic-2_code-wt.md#étape-2--créer-le-client-gemini-et-le-graphe-main-suite). A single client serves the entire batch; the 6-second interval therefore applies between Analyze and Normalize, and from one PDF to the next.

**For the batch:** the client retains the URL `…/models/gemini-flash-lite-latest:generateContent`.

---

<a id="étape-3--assembler-le-graphe-build_graph"></a>

### Step 3 — Assemble the graph (`build_graph`)

`graph.py`, lines 194 to 231

```python
    def step(node, action):
        def run(state):
            pdf, run_id = state["source"].name, state["run"]
            LOGGER.info("%s | %s | %s | début", pdf, run_id, node)
            start = time.monotonic()
            try:
                update, result, level = action(state)
            except Exception as error:
                update, result, level = {"error": str(error) or type(error).__name__}, f"erreur : {error}", logging.ERROR
            LOGGER.log(level, "%s | %s | %s | fin | %.3f s | %s", pdf, run_id, node, time.monotonic() - start, result)
            return update
        return run

    def then(following):
        return lambda state: "Clore" if state.get("error") or state.get("skipped") else following

    def after_validation(state):
        if state.get("error"):
            return "Clore"
        return "Corriger" if state["invalid"] else "Normaliser"

    nodes = [
        ("Vérifier le nom", check_name), ("Extraire", extract), ("OCR", ocr), ("Analyser", analyse),
        ("Valider", validate), ("Corriger", correct), ("Normaliser", normalise), ("Nommer", name), ("Publier", publish_node),
        ("Clore", close),
    ]
    graph = StateGraph(State)
    for node, action in nodes:
        graph.add_node(node, step(node, action))
    graph.add_edge(START, "Vérifier le nom")
    for node, following in [
        ("Vérifier le nom", "Extraire"), ("Extraire", "OCR"), ("OCR", "Analyser"), ("Analyser", "Valider"),
        ("Corriger", "Valider"), ("Normaliser", "Nommer"), ("Nommer", "Publier"), ("Publier", "Clore"),
    ]:
        graph.add_conditional_edges(node, then(following), [following, "Clore"])
    graph.add_conditional_edges("Valider", after_validation, ["Corriger", "Normaliser", "Clore"])
    graph.add_edge("Clore", END)
    return graph.compile()
```

`step` and `then` are those of [epic 2 step 3](epic-2_code-wt.md#étape-3--assembler-le-graphe-build_graph). Three lines change:

1. `after_validation` sends a valid PDF to Normalize instead of Name.
2. The node list includes `("Normaliser", normalise)`, between Correct and Name.
3. A Normalize → Name edge is added; like the others, it goes through `then`, which routes to Close on error.

**For the batch:** the graph is built once, before the first PDF.

---

<a id="étape-4--lancer-le-graphe-sur-chaque-pdf-main-suite"></a>

### Step 4 — Run the graph on each PDF (`main`, continued)

The loop is unchanged (`cli.py`, lines 67 to 77); it is described in [epic 2 step 4](epic-2_code-wt.md#étape-4--lancer-le-graphe-sur-chaque-pdf-main-suite).

**For the 2018 letter:** files are sorted by name; the previous four letters run first. The first, the 2014 letter, finds a list containing only `inflation`: nothing is mapped, and its five keywords are learned.

```
2026-01-01 00:00:07,176 INFO 01_berkshire_hathaway_2014_shareholder_letter.pdf | run-02 | Normaliser | fin | 4.044 s | ramenés : aucun
2026-01-01 00:00:07,177 INFO 01_berkshire_hathaway_2014_shareholder_letter.pdf | run-02 | Nommer | début
2026-01-01 00:00:07,221 INFO 01_berkshire_hathaway_2014_shareholder_letter.pdf | run-02 | Nommer | fin | 0.044 s | 2015 02 27 Charlie Warren Berkshire Hathaway investissement action entreprise rapport.pdf ; mots-clés ajoutés : Berkshire Hathaway, investissement, action, entreprise, rapport
```

The 2015 letter teaches `performance`, the 2017 letter `acquisition`. The 2018 letter starts with run identifier `run-03` and a known list of eight keywords.

---

<a id="étape-5--vérifier-le-nom-extraire-ocr-check_name-extract-ocr"></a>

### Step 5 — Check name, extract, OCR (`check_name`, `extract`, `ocr`)

The first three nodes are unchanged: see epic 2 [steps 5](epic-2_code-wt.md#étape-5--vérifier-le-nom-check_name), [6](epic-2_code-wt.md#étape-6--extraire-extract) and [7](epic-2_code-wt.md#étape-7--ocr-ocr).

**For the 2018 letter:** the name does not start with a date. The PDF has 14 pages and 50,953 native characters. OCR adds only 13 characters, in 48 milliseconds.

```
2026-01-01 00:00:43,905 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Vérifier le nom | début
2026-01-01 00:00:43,905 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Vérifier le nom | fin | 0.000 s | à traiter
2026-01-01 00:00:43,906 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Extraire | début
2026-01-01 00:00:43,942 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Extraire | fin | 0.036 s | 14 page(s), 50953 caractères natifs
2026-01-01 00:00:43,943 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | OCR | début
2026-01-01 00:00:43,991 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | OCR | fin | 0.048 s | 50966 caractères
```

---

<a id="étape-6--analyser-sans-la-liste-connue-analyse-prompt"></a>

### Step 6 — Analyze without the known list (`analyse`, `prompt`)

`graph.py`, lines 129 to 134

```python
    def analyse(state):
        # shortcut: text beyond gemini_max_text_chars is not sent; split it into several calls if names miss late content.
        reply = gemini.generate(prompt(state["text"][:max_text], list(FIELDS), prompts))
        if len(state["text"]) > max_text:
            return {"analysis": parse(reply)}, f"réponse reçue ; texte tronqué à {max_text} caractères sur {len(state['text'])}", logging.WARNING
        return {"analysis": parse(reply)}, "réponse reçue", logging.INFO
```

1. Text is cut to `max_text` characters **before** composing the request. The `shortcut:` comment identifies the limitation: beyond that point, text is not sent; story 6 plans to split it across multiple calls.
2. If text was cut, the node logs a `WARNING` with the limit and actual length.
3. The response is read by unchanged `parse`.

The request:

`graph.py`, lines 71 to 77

```python
def prompt(text: str, fields: list[str], prompts: dict[str, str]) -> str:
    # str.replace rather than str.format: a prompt may contain JSON braces.
    # The known keywords are never sent with the document: seeing them, Gemini copies them instead of reading the text.
    lines = [prompts["intro"].replace("{fields}", ", ".join(fields))]
    lines += [prompts[field] for field in FIELDS if field in fields]
    lines.append(prompts["document"].replace("{text}", text))
    return "\n".join(lines)
```

1. `str.replace` replaces variables rather than `str.format`: a prompt may contain JSON braces, as in the `normalize` block.
2. The second comment states story 5's rule: the known list is **never** sent with the document. Indeed, `prompt` has no parameter for it.
3. The request combines `intro`, the `keywords` block and `document`.

The call itself goes through unchanged `Gemini.generate` ([epic 2 step 8](epic-2_code-wt.md#étape-8--analyser-analyse-prompt-geminigenerate-parse)).

**For the 2018 letter:** 50,966 characters, below the limit: no truncation. The request was produced by a script calling repository functions `load_prompts` and `prompt`; the letter's text is replaced here by a marker:

```
Réponds uniquement par un objet JSON contenant le ou les champs : keywords.
"keywords" : liste d’un à cinq mots-clés distincts qui décrivent le sujet de ce document, du plus au moins important.
Chaque mot-clé est court (un ou deux mots), au singulier.
Document :
<les 50 966 caractères de la lettre, non reproduits>
```

None of the eight known keywords appears in it. Gemini responds in 5.8 seconds, including the interval wait after normalization of the 2017 letter:

```
2026-01-01 00:00:43,992 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Analyser | début
2026-01-01 00:00:49,841 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Analyser | fin | 5.849 s | réponse reçue
```

---

<a id="étape-7--valider-validate-valid"></a>

### Step 7 — Validate (`validate`, `valid`)

`graph.py`, lines 136 to 142

```python
    def validate(state):
        invalid = [field for field in FIELDS if not valid(field, state["analysis"].get(field))]
        if not invalid:
            return {"invalid": []}, "valide", logging.INFO
        if state.get("corrected"):
            raise ValueError(f"réponse invalide après correction : {', '.join(invalid)}")
        return {"invalid": invalid}, f"relance : {', '.join(invalid)}", logging.WARNING
```

`graph.py`, lines 88 to 90

```python
def valid(field: str, value: Any) -> bool:
    return (isinstance(value, list) and 1 <= len(value) <= 5
            and all(isinstance(item, str) and clean(item) for item in value))
```

1. `validate` now checks only `keywords`.
2. `valid` accepts a list of **one to five** strings, nonempty after cleaning.
3. An invalid response goes to Correct, which requests keywords once more:

`graph.py`, lines 144 to 149

```python
    def correct(state):
        invalid = state["invalid"]
        reply = parse(gemini.generate(prompt(state["text"][:max_text], invalid, prompts)))
        # Only the faulty fields are replaced: valid fields of the first answer are kept.
        analysis = {**state["analysis"], **{field: reply.get(field) for field in invalid}}
        return {"analysis": analysis, "corrected": True}, f"redemandé : {', '.join(invalid)}", logging.WARNING
```

The remainder is described in [epic 2 step 10](epic-2_code-wt.md#étape-10--corriger-correct).

**For the 2018 letter:** Gemini proposes five keywords, `berkshire`, `hathaway`, `investment`, `earnings`, `stocks`; valid on the first attempt. Correct was never used across the 74 PDFs in the batch.

```
2026-01-01 00:00:49,842 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Valider | début
2026-01-01 00:00:49,842 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Valider | fin | 0.000 s | valide
```

---

<a id="étape-8--normaliser-avec-la-liste-connue-sans-le-document-normalise-listing"></a>

### Step 8 — Normalize with the known list, without the document (`normalise`, `listing`)

`graph.py`, lines 151 to 165

```python
    def normalise(state):
        proposed = state["analysis"]["keywords"]
        if not keywords:
            return {}, "liste vide : rien à ramener", logging.INFO
        # Second call without the document: Gemini only maps the proposals onto the known list.
        # shortcut: every known keyword is sent, so the prompt grows with the list; trim it if quota or cost suffers.
        request = prompts["normalize"].replace("{known}", listing(keywords))
        mapped = parse(gemini.generate(request.replace("{proposed}", json.dumps(proposed, ensure_ascii=False)))).get("keywords")
        if not valid("keywords", mapped) or len(mapped) != len(proposed):
            return {}, "réponse invalide : mots-clés proposés gardés", logging.WARNING
        known = {term.casefold() for name, synonyms in keywords for term in (name, *synonyms)}
        # Only a known keyword may replace a proposal, so this call cannot bring in a term of its own.
        chosen = [new if new.strip().casefold() in known else old for old, new in zip(proposed, mapped)]
        changes = [f"{old} → {new}" for old, new in zip(proposed, chosen) if old != new]
        return {"analysis": {**state["analysis"], "keywords": chosen}}, "ramenés : " + (", ".join(changes) or "aucun"), logging.INFO
```

1. If the known list is empty, nothing can be mapped: no call.
2. Otherwise, the request is the `normalize` block, where `{known}` receives the known list written by `listing` and `{proposed}` receives proposals as JSON. **The document is not sent.** The `shortcut:` comment notes that the entire list is sent every time: the request grows with it.
3. The response must be valid and contain as many keywords as proposals; otherwise the node keeps proposals and logs a `WARNING`.
4. `known` combines all known keywords and synonyms in lowercase.
5. At each position, Gemini's response replaces the proposal **only if it is a known term**. Gemini therefore cannot introduce its own term at this step.
6. The result lists replacements as `old → new`, or `aucun`.

`graph.py`, lines 64 to 68

```python
def listing(entries: list[tuple[str, list[str]]]) -> str:
    known = "\n".join(
        f"- {name}" + (f" (synonymes : {', '.join(synonyms)})" if synonyms else "") for name, synonyms in entries
    )
    return known or "(aucun)"
```

`listing` writes one line per known keyword, with its synonyms.

**For the 2018 letter:** the list as it stood then can be read in the first 28 lines of `keywords.toml`; the file is never rewritten, only appended to:

Corpus `keywords.toml` (local file, ignored by Git), lines 1 to 28

```toml
# Mots-clés de référence et leurs synonymes, comparés sans tenir compte de la casse.
# Gemini reçoit cette liste pour réutiliser les mêmes mots-clés d’un PDF à l’autre.
# SenseDoc AI ajoute les mots-clés appris en fin de fichier, sans modifier les lignes existantes.

[[keyword]]
name = "inflation"
synonyms = ["hausse des prix", "price increase"]

[[keyword]]
name = "Berkshire Hathaway"

[[keyword]]
name = "investissement"

[[keyword]]
name = "action"

[[keyword]]
name = "entreprise"

[[keyword]]
name = "rapport"

[[keyword]]
name = "performance"

[[keyword]]
name = "acquisition"
```

The request, produced by a script calling repository functions `load_prompts`, `load_entries` and `listing` on those 28 lines:

```
Réponds uniquement par un objet JSON {"keywords": [...]}.
Mots-clés proposés pour un document, dans l’ordre : ["berkshire", "hathaway", "investment", "earnings", "stocks"]
Pour chacun, si la liste ci-dessous contient un mot-clé ou un synonyme de même sens, remplace-le par ce mot-clé de la liste, écrit comme dans la liste ; sinon garde-le tel quel.
Renvoie autant de mots-clés, dans le même ordre.
Liste :
- inflation (synonymes : hausse des prix, price increase)
- Berkshire Hathaway
- investissement
- action
- entreprise
- rapport
- performance
- acquisition
```

All five proposals are mapped: `berkshire` and `hathaway` to `Berkshire Hathaway`, `investment` to `investissement`, `earnings` to `performance`, `stocks` to `action`. Most of the node's 5.9 seconds is the wait for the 6-second interval since the Analyze call.

```
2026-01-01 00:00:49,842 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Normaliser | début
2026-01-01 00:00:55,760 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Normaliser | fin | 5.918 s | ramenés : berkshire → Berkshire Hathaway, hathaway → Berkshire Hathaway, investment → investissement, earnings → performance, stocks → action
```

---

<a id="étape-9--nommer-name-resolve_entries-semantic_name"></a>

### Step 9 — Name (`name`, `resolve_entries`, `semantic_name`)

`graph.py`, lines 167 to 174

```python
    def name(state):
        document, text, analysis = state["document"], state["text"], state["analysis"]
        people = detect_names(text, names)
        terms, learnt = resolve_entries(analysis["keywords"], keywords, keywords_path, "keyword")
        day = document_date(text, document.metadata.get("creationDate", ""), state["source"].stat())
        target = output / semantic_name(day, people, terms)
        result = target.name + (f" ; mots-clés ajoutés : {', '.join(learnt)}" if learnt else "")
        return {"target": target}, result, logging.INFO
```

The node applies three rules: people, keywords and date. People are counted by unchanged `detect_names` ([epic 2 step 11](epic-2_code-wt.md#étape-11--nommer-name)).

**Keywords:**

`naming.py`, lines 79 to 98

```python
def resolve_entries(
    proposed: list[str], entries: list[tuple[str, list[str]]], path: Path, table: str
) -> tuple[list[str], list[str]]:
    """Map proposals to reference terms; append unknown ones to the end of the file as [[table]] entries."""
    index = {term.casefold(): name for name, synonyms in entries for term in (name, *synonyms)}
    resolved, added = [], []
    for term in proposed:
        term = term.strip()
        name = index.get(term.casefold())
        if name is None:
            name = index[term.casefold()] = term
            entries.append((term, []))
            added.append(term)
            # JSON string escapes are valid TOML basic-string escapes; TOML also forbids a raw DEL.
            with path.open("a", encoding="utf-8") as file:
                file.write(f"\n[[{table}]]\nname = {json.dumps(term, ensure_ascii=False).replace(chr(0x7F), chr(92) + "u007f")}\n")
        # shortcut: two proposals sharing a reference term leave fewer terms in the name, re-ask Gemini if it matters.
        if name not in resolved:
            resolved.append(name)
    return resolved, added
```

1. `index` maps each keyword and synonym, in lowercase, to its reference keyword.
2. A known term or synonym, regardless of case, becomes the reference keyword.
3. An unknown term is added to the index, the in-memory list (subsequent PDFs will see it) and **the end of the file**, opened in append mode.
4. The `shortcut:` comment notes a limitation: two proposals mapped to the same term count only once, leaving fewer keywords in the name.

**The date** follows epic 1: `document_date` first looks for a date in the text ([epic 1 step 9](epic-1_code-wt.md#5-choisir-la-date-document_date)).

**The name:**

`naming.py`, lines 101 to 103

```python
def semantic_name(day: date, people: list[str], keywords: list[str]) -> str:
    parts = [clean(part) for part in (*people, *keywords)]
    return " ".join([f"{day:%Y %m %d}", *filter(None, parts)]) + ".pdf"
```

**For the 2018 letter:**

- People: `Charlie Warren`. Charlie Munger is mentioned more often in the letter than Warren Buffett, who signs it.
- Keywords: all known, none added. The shortcut noted by `shortcut:` is visible here: since `berkshire` and `hathaway` both produced `Berkshire Hathaway`, the name carries only four keywords.
- Date: `2019 01 31`, the first complete date in the text, cited in a paragraph about an investment's value. The letter is signed February 23, 2019 at the end of the text. The date rule's defect is known and remains unresolved.

```
2026-01-01 00:00:55,761 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Nommer | début
2026-01-01 00:00:55,776 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Nommer | fin | 0.015 s | 2019 01 31 Charlie Warren Berkshire Hathaway investissement performance action.pdf
```

---

<a id="étape-10--publier-et-clore-publish_node-close"></a>

### Step 10 — Publish and close (`publish_node`, `close`)

Both nodes are unchanged: see epic 2 [steps 12](epic-2_code-wt.md#étape-12--publier-publish_node-publish) and [13](epic-2_code-wt.md#étape-13--clore-close).

```
2026-01-01 00:00:55,777 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Publier | début
2026-01-01 00:00:55,783 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Publier | fin | 0.006 s | publié
2026-01-01 00:00:55,784 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Clore | début
2026-01-01 00:00:55,784 INFO 05_berkshire_hathaway_2018_shareholder_letter.pdf | run-03 | Clore | fin | 0.000 s | publié : 2019 01 31 Charlie Warren Berkshire Hathaway investissement performance action.pdf
```

`05_berkshire_hathaway_2018_shareholder_letter.pdf` remains intact in `corpus/input`; the copy is in `corpus/output`.

---

<a id="étape-11--bilan-main-fin"></a>

### Step 11 — Summary (`main`, end)

The summary is unchanged ([epic 2 step 14](epic-2_code-wt.md#étape-14--bilan-main-fin)).

**For the batch:** one failure, `16_jpmorganchase_audited_financial_statements_2025.pdf`. Its analysis sends 200,000 out of 607,476 characters; two seconds after the interval ends, normalization is refused by the quota:

```
2026-01-01 00:03:11,136 INFO 16_jpmorganchase_audited_financial_statements_2025.pdf | run-04 | Analyser | début
2026-01-01 00:03:17,510 WARNING 16_jpmorganchase_audited_financial_statements_2025.pdf | run-04 | Analyser | fin | 6.374 s | réponse reçue ; texte tronqué à 200000 caractères sur 607476
2026-01-01 00:03:17,511 INFO 16_jpmorganchase_audited_financial_statements_2025.pdf | run-04 | Valider | début
2026-01-01 00:03:17,511 INFO 16_jpmorganchase_audited_financial_statements_2025.pdf | run-04 | Valider | fin | 0.000 s | valide
2026-01-01 00:03:17,512 INFO 16_jpmorganchase_audited_financial_statements_2025.pdf | run-04 | Normaliser | début
2026-01-01 00:03:19,659 ERROR 16_jpmorganchase_audited_financial_statements_2025.pdf | run-04 | Normaliser | fin | 2.147 s | erreur : Gemini : refus de quota (HTTP 429)
```

The batch continues and finishes in 20 minutes with exit code `1`:

```
2026-01-01 00:19:42,100 INFO bilan | Échecs : 1. Appels Gemini : 148. Refus de quota : 1. Durée : 1182.1 s.
```

---

<a id="mesurer-la-complexité-vous-même"></a>

## Measure complexity yourself

The program totals 589 lines, 494 excluding blank lines and comments (docstrings count as code, as in previous epics). A script measured the trial's code.

| File | Lines | Lines of code | Functions | Role |
|---|---|---|---|---|
| `cli.py` | 91 | 81 | 1: `main` | configuration, key and URL, batch loop, summary |
| `graph.py` | 231 | 189 | 7 at module level (`publish`, `load_prompts`, `listing`, `prompt`, `parse`, `valid`, `build_graph`), plus 14 inside `build_graph`: 10 nodes, `step` and its `run`, `then`, `after_validation`; 1 `State` class | graph, nodes, logging, prompts, validation, normalization |
| `gemini.py` | 44 | 40 | 2 methods of the `Gemini` class, unchanged | HTTP call, pacing, counters |
| `naming.py` | 103 | 79 | 8: `dated_name`, `clean`, `load_entries`, `load_names`, `detect_names`, `load_keywords`, `resolve_entries`, `semantic_name` | first names, keywords, name |
| `pdf.py` | 120 | 105 | 4, unchanged | native text, OCR, date |
| `tests/test_cli.py` | 507 | — | 29 tests | batch, OCR, name, correction, normalization, failures, tracing, pacing, key, URL, prompts, text limit |
| `tests/test_naming.py` | 110 | — | 14 tests | people, keywords, name |

Comparison with epic 2:

| Metric | Epic 2 | Epic 3 |
|---|---|---|
| Code files | 5 | 5 (3 modified: `cli.py`, `graph.py`, `naming.py`) |
| Lines / lines of code | 553 / 471 | 589 / 494 |
| Functions | 33 (including 13 inside `build_graph` and 2 methods) | 36 (including 14 inside `build_graph` and 2 methods) |
| Classes | 2: `Gemini`, `State` | 2, unchanged |
| Direct dependencies | 2: PyMuPDF, LangGraph | 2, unchanged |
| Gemini calls per PDF without correction | 1 | 2 |
| Tests | 28 (444 lines) | 43 (617 lines), all passing |

Some reference points for assessment:

- **Dependencies.** None new: `pyproject.toml` has not changed. Prompts are read by standard library `tomllib`.
- **Longest function.** `build_graph`, 139 lines (118 in epic 2), remains a container; its longest node is `normalise`, 15 lines. The longest standalone function is `main`, 70 lines (65 in epic 2).
- **Business logic.** The rule preventing the second call from inventing a term occupies one line of `normalise` (the choice between `new` and `old`). Separation of the two calls rests on an absence: `prompt` has no parameter for the known list.
- **Delicate areas.** Variable replacement with `str.replace`, leaving JSON braces in prompts intact. Variable checking by `load_prompts`. In `normalise`, the response must retain the number and order of proposals because it is read position by position.
- **Limitations seen on the corpus.** Incorrect dates (first complete date in text). Mixed French and English in the list. Excessive grouping by the second call, which can return only a known term but may choose the wrong one (`gpt-4 → GPT-3`). A list of 191 entries after 73 PDFs, sent in full for every normalization. Authors' first names counted as mentioned people. Fourteen texts truncated at 200,000 characters, and a quota refusal immediately after one of them. A learned keyword is written to the file before publication: it remains if publication fails.
- **What the code does not do yet.** Splitting long text across multiple calls (story 6). Delay before creation and in-place renaming (story 7). Collision suffixes ` 2`, ` 3` and the Windows service (story 3). No retry after quota refusal.

Ponytail is visible in the choices: no new module or dependency, a fifteen-line node instead of a local normalization mechanism, the topic function reused for keywords instead of duplicated, and prompts kept in a simple TOML file.
