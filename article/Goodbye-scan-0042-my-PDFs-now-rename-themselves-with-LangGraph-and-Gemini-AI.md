# Goodbye scan_0042.pdf: my PDFs now rename themselves, with LangGraph & Gemini AI

December 28, 2026 · Renaud Harduin · [Version française](Adieu-scan-0042-mes-PDF-se-renomment-tout-seuls-avec-LangGraph-et-Gemini-AI.md)

## The need: finding a PDF from its name alone

I receive a lot of PDFs: invoices, scanned documents and so on. When I need one, I face a list of `scan_0042.pdf`, `scan_0043.pdf`, `scan_0044.pdf`. I have to open them one by one.

My need was simple: find my PDFs easily, if only by their name. That is how SenseDoc AI was born.

| Before | After |
| --- | --- |
| `scan_0042.pdf` | `2026 11 14 Renaud invoice electricity.pdf` |

Everything is in the name: the invoice date, the person concerned, then the keywords, from most to least important. Text inside images becomes searchable too: a search for “water heater” now finds this electricity invoice, although those words only appeared in an image.

Here is the result, seen in Windows Explorer, with the four invoices in my mini-sample. They are fictional data that I generated with AI for the demonstration.

| Before | After |
| --- | --- |
| ![Windows Explorer: scan_0042.pdf to scan_0045.pdf](images/windows-avant.png) | ![Windows Explorer: the four invoices renamed by date, first name and keywords](images/windows-apres.png) |

I had a second motivation: exploring agentic AI engines. So I built the tool with LangGraph rather than as a simple script.

## LangGraph: nodes, edges and a shared state

[LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) orchestrates a process as a graph. It combines hand-coded steps and steps handled by an AI model in the same graph. Three concepts are enough to get started:

- **The state**: the data that flows from one step to the next.
- **The nodes**: Python functions. Each one reads the state and returns only what it adds or changes.
- **The edges**: the order of the steps, with conditions if needed.

### A simple example

This example is adapted from [one in the LangGraph documentation](https://docs.langchain.com/oss/python/langgraph/workflows-agents). The model writes a joke, a Python function looks for a punchline, and the model improves the text if there is none. The `llm` function stands for a call to the model of your choice.

![The example graph: write, then check; without a punchline, the joke goes through improve before the end](images/langgraph-example-en.png)

The same graph, in Python:

```python
from typing import TypedDict
from langgraph.graph import END, START, StateGraph

class State(TypedDict, total=False):
    topic: str
    joke: str

def write(state: State) -> dict:
    return {"joke": llm(f"Write a short joke about: {state['topic']}")}

def check(state: State) -> str:
    return "ok" if "?" in state["joke"] or "!" in state["joke"] else "needs work"

def improve(state: State) -> dict:
    return {"joke": llm(f"Add a punchline to this joke: {state['joke']}")}

graph = StateGraph(State)
graph.add_node("write", write)
graph.add_node("improve", improve)
graph.add_edge(START, "write")
graph.add_conditional_edges("write", check, {"ok": END, "needs work": "improve"})
graph.add_edge("improve", END)

app = graph.compile()
for step in app.stream({"topic": "invoices"}):
    print(step)
```

It is all there: two nodes that call the AI, a decision made by ordinary code, and a state passed from one to the other. `app.stream` shows what each node produced.

### Compared with other tools

The main difference is how you describe the work: a graph, events or a team of agents.

| Tool | Approach | When to consider it |
| --- | --- | --- |
| [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | Explicit graph: nodes, edges, state | Keeping control over every step |
| [CrewAI](https://docs.crewai.com/en/introduction) | Teams of autonomous agents (Crews), driven by Flows | Splitting open-ended work between several roles |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) | Few abstractions: agents, delegation, guardrails | Quickly building an assistant with tools |
| [LlamaIndex Workflows](https://developers.llamaindex.ai/python/llamaagents/workflows/) | Steps triggered by events | Querying your own documents (RAG) |
| [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/) | Agents and graph-based workflows; successor to AutoGen and Semantic Kernel | Working in .NET or the Microsoft ecosystem |

The last column is my own reading of their documentation: LangGraph is the only one I used on this project. Its approach suited me because my steps are known.

SenseDoc AI is not an autonomous agent that freely decides what to do. It is a deterministic *workflow* in which some steps are handed to an LLM. That combination is exactly what interested me: keeping control of the process while using AI where conventional rules reach their limits.

## SenseDoc AI: twelve nodes, four of which talk to Gemini

Every PDF goes through the same graph. Most nodes are ordinary code; only four use AI.

![The twelve nodes of SenseDoc AI; Analyze, Recompose, Correct and Normalize can call Gemini](images/sensedoc-graph-en.png)

For a typical document, two calls are enough: **Analyze** reads the text and suggests keywords, then **Normalize** matches them against the dictionary. **Recompose** only calls Gemini for a very long text, split into chunks. **Correct** only steps in if the answer is unusable.

The date and first names do not depend on Gemini. Python code looks for them in the text, using a list of first names that I maintain myself.

### The nodes, one by one

The code below is deliberately simplified: it shows the logic, not the error handling or every setting. Functions such as `gemini`, `read_images` or `find_date` hide the technical details. The [full code](https://github.com/renaudharduin/sense-doc-ai/blob/main/src/sensedoc/graph.py) is in the repository, where node names are in French.

Everything starts with the state, the record that nodes pass along and fill in:

```python
class State(TypedDict, total=False):
    file: Path                # the original PDF
    already_done: bool
    pdf: Any                  # the open document
    text: str
    suggestions: list         # one list of keywords per chunk of text
    keywords: list[str]
    valid: bool
    corrected: bool
    new_name: str
```

**1. Check name.** A file whose name already starts with a date does not need processing.

```python
def check_name(state):
    return {"already_done": starts_with_a_date(state["file"].name)}
```

**2. Extract.** The node opens the PDF and gets the text already in it.

```python
def extract(state):
    pdf = pymupdf.open(state["file"])
    return {"pdf": pdf, "text": "\n".join(page.get_text() for page in pdf)}
```

**3. OCR.** Tesseract reads the text in images, which is added to the rest.

```python
def ocr(state):
    return {"text": state["text"] + read_images(state["pdf"])}
```

**4. Analyze, with Gemini.** Gemini suggests keywords from the document alone. A very long text is split, with one call per chunk.

```python
def analyze(state):
    chunks = split(state["text"])
    return {"suggestions": [gemini(ANALYZE_PROMPT, chunk) for chunk in chunks]}
```

**5. Recompose, with Gemini if needed.** With a single chunk, there is nothing to do. Otherwise, Gemini picks the keywords that represent the whole.

```python
def recompose(state):
    suggestions = state["suggestions"]
    if len(suggestions) == 1:
        return {"keywords": suggestions[0]}
    return {"keywords": gemini(RECOMPOSE_PROMPT, suggestions)}
```

**6. Validate.** Ordinary code checks the AI's answer: there must be one to five keywords.

```python
def validate(state):
    return {"valid": 1 <= len(state["keywords"]) <= 5}
```

**7. Correct, with Gemini.** If the answer is unusable, the question is asked again, only once. `corrected` keeps track of that attempt.

```python
def correct(state):
    return {"keywords": gemini(ANALYZE_PROMPT, state["text"]), "corrected": True}
```

**8. Normalize, with Gemini.** Gemini matches the keywords against the dictionary, without seeing the document again. A replacement is accepted only if it really is in the dictionary.

```python
def normalize(state):
    suggested = state["keywords"]
    mapped = gemini(NORMALIZE_PROMPT, {"suggested": suggested, "known": dictionary})
    return {"keywords": [
        new if new in dictionary else old
        for old, new in zip(suggested, mapped)
    ]}
```

**9. Name.** The code looks for the date and first names in the text, then builds the name.

```python
def name(state):
    text = state["text"]
    parts = [find_date(text), *find_first_names(text), *state["keywords"]]
    return {"new_name": " ".join(parts) + ".pdf"}
```

**10. Delay.** An optional pause before writing the file. The node adds nothing to the state.

```python
def delay(state):
    time.sleep(DELAY)
    return {}
```

**11. Publish.** The PDF is saved under its new name, and unknown keywords join the dictionary.

```python
def publish(state):
    state["pdf"].save(OUTPUT_FOLDER / state["new_name"])
    dictionary.extend(word for word in state["keywords"] if word not in dictionary)
    return {}
```

**12. Close.** The last node closes the document and logs the result, even if the PDF was skipped.

```python
def close(state):
    if "pdf" in state:
        state["pdf"].close()
    print(state["file"].name, "→", state.get("new_name", "skipped or failed"))
    return {}
```

### Putting it together

The nodes know nothing about each other: the graph connects them. First, declare them:

```python
graph = StateGraph(State)
for node in [check_name, extract, ocr, analyze, recompose, validate,
             correct, normalize, name, delay, publish, close]:
    graph.add_node(node.__name__, node)
```

Next, draw the paths that never change:

```python
graph.add_edge(START, "check_name")
graph.add_edge("extract", "ocr")
graph.add_edge("ocr", "analyze")
graph.add_edge("analyze", "recompose")
graph.add_edge("recompose", "validate")
graph.add_edge("correct", "validate")        # the loop: check again
graph.add_edge("normalize", "name")
graph.add_edge("name", "delay")
graph.add_edge("delay", "publish")
graph.add_edge("publish", "close")
graph.add_edge("close", END)
```

That leaves the two decisions. A function reads the state and returns the name of the next node:

```python
def after_check(state):
    return "close" if state["already_done"] else "extract"

def after_validation(state):
    if state["valid"]:
        return "normalize"
    return "close" if state.get("corrected") else "correct"

graph.add_conditional_edges("check_name", after_check, ["close", "extract"])
graph.add_conditional_edges("validate", after_validation, ["normalize", "correct", "close"])
```

All that remains is to compile the graph and hand it a PDF:

```python
app = graph.compile()
app.invoke({"file": Path("sample/scan_0042.pdf")})
```

This is where LangGraph made the most sense to me: each node stays short, and the logic of the whole journey can be read in one place. In the real version, an error in any node also leads to **Close**, so a damaged PDF does not block the next ones.

### The journey of `scan_0042.pdf`

Here is what the relevant nodes produced for this fictional electricity invoice, with `gemini-2.5-flash` and a starting dictionary limited to `invoice` and `hotel`:

![Animation: scan_0042.pdf goes through the graph and becomes 2026 11 14 Renaud invoice electricity.pdf](images/scan-0042-journey-en.gif)

| Node | Result |
| --- | --- |
| Extract | 1 page, 698 native characters |
| OCR | 983 characters, including the text read in the image |
| **Analyze** (Gemini) | `invoice`, `electricity` |
| Validate | Valid answer |
| **Normalize** (Gemini) | `invoice` is already known, `electricity` is new |
| Name | `2026 11 14 Renaud invoice electricity.pdf` |
| Publish | PDF created, `electricity` added to the dictionary |

Each node also logs its start, duration and result. If a name surprises me, I can see which step produced it. The tool writes its log in French; this excerpt is shortened and translated:

```text
scan_0042.pdf | OCR | end | 0.572 s | 983 characters
scan_0042.pdf | Analyze | end | 0.631 s | answer received
scan_0042.pdf | Validate | end | 0.000 s | valid
scan_0042.pdf | Normalize | end | 5.860 s | mapped: none
```

The 5.9 seconds of Normalize mostly come from a deliberate pause: I enforce 6 seconds between two calls to stay within the Gemini quota.

## Lesson learned: tell it what to look for, and it will find it

My most useful discovery came from a failed attempt: I had given Gemini my keyword list right away, along with the document. The idea seemed logical: a supervised search that always yields the same vocabulary.

The result was misleading. Gemini found what I told it to look for, even when it had nothing to do with the document. In one trial, it returned only the keyword learned from the previous PDF. I changed models and reworded the prompt: the bias remained. Without the list, its suggestions described the content well.

So I split the work into two stages:

1. **Search without supervision.** Gemini sees the document, but not my list. It describes what it reads.
2. **Compare with the dictionary.** Gemini sees the list and its own suggestions, but no longer the document. It replaces a word with its known equivalent, if there is one.

A word without an equivalent is not thrown away: it joins the dictionary, which grows over time. The code also checks that this second call invents nothing: a replacement is accepted only if it is in the list.

### What this gives on four invoices

Starting from two keywords, the dictionary holds nine after four PDFs:

| PDF | Suggested keywords | After comparison | Words learned |
| --- | --- | --- | --- |
| Electricity | invoice, electricity | unchanged | electricity |
| Garage | invoice, car, repair, maintenance | unchanged | car, repair, maintenance |
| Hotel | invoice, hotel, stay, restaurant | unchanged | stay, restaurant |
| Bicycle | invoice, bicycle, repair, service | **service → maintenance** | bicycle |

The last row shows the value of the method: `service` became `maintenance`, a word learned two invoices earlier. A search for “maintenance” therefore finds both the garage and the bicycle invoices.

It is not perfect. `stay` adds little next to `hotel`, and nothing prevents it from entering the dictionary. I can review it and clean it up by hand: it is a plain text file.

## Try it on the mini-sample

The repository contains four fictional invoices, which I generated with AI, and their configuration: once the tool is installed, processing takes less than a minute.

You need Python 3.11 or later, Git, a [Gemini API key](https://aistudio.google.com/apikey) and Tesseract with English language data. On Windows, in PowerShell:

```powershell
# 1. Install Tesseract, if missing
winget install --id UB-Mannheim.TesseractOCR --exact

# 2. Get and install SenseDoc AI
git clone https://github.com/renaudharduin/sense-doc-ai
cd sense-doc-ai
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install .

# 3. Set the Gemini key and the Tesseract data folder
$env:GEMINI_API_KEY = '<your Gemini API key>'
$env:TESSDATA_PREFIX = 'C:\Program Files\Tesseract-OCR\tessdata'

# 4. Run on the four invoices
.\.venv\Scripts\python.exe -m sensedoc.cli --config config.mini-sample.toml
```

The command ends with a summary, in French: 0 failures, 8 Gemini calls, 0 quota refusals, 43.2 seconds.

```text
Traitement terminé. Échecs : 0. Appels Gemini : 8. Refus de quota : 0. Durée : 43.2 s.
```

The renamed PDFs and the `sensedoc.log` file are in `test-output/mini-sample`. The originals in `sample` do not change.

Four files drive the run:

| File | Role |
| --- | --- |
| `config.mini-sample.toml` | Folders, OCR language, Gemini model |
| `names.mini-sample.toml` | First names to look for: Paul and Renaud |
| `keywords.mini-sample.toml` | Starting dictionary: `invoice` and `hotel` |
| `prompts.mini-sample.toml` | Instructions sent to Gemini |

A second run skips PDFs that were already processed. To start over, delete the results and restore the dictionary:

```powershell
Remove-Item -Recurse test-output\mini-sample
git restore keywords.mini-sample.toml
```

### Your names will differ slightly from mine

Gemini does not always give the same answer. Here are two runs with the same files and the same settings:

| PDF | First run | Second run |
| --- | --- | --- |
| `scan_0042.pdf` | 2026 11 14 Renaud invoice electricity | 2026 11 14 Renaud invoice electricity utility energy bill |
| `scan_0043.pdf` | 2026 12 03 Paul invoice car repair maintenance | 2026 12 03 Paul invoice car repair service maintenance |
| `scan_0044.pdf` | 2026 12 20 Renaud invoice hotel stay restaurant | 2026 12 20 Renaud invoice hotel accommodation restaurant breakfast |
| `scan_0045.pdf` | 2026 12 22 invoice bicycle repair maintenance | 2026 12 22 invoice repair bicycle electricity workshop |

The date, first name and essential keywords are stable; secondary words vary. John’s name is missing from the bicycle invoice because it is not in my list of first names.

The second run also shows a limit: for the electric bike, the dictionary comparison replaced `electric` with `electricity`, learned from the electricity invoice. Working in two stages reduces the bias without eliminating it.

## What I take away

**A small project can be genuinely useful every day.** I look for a document by its date, a person or a subject, without opening it.

**This tool can be adapted to other uses.** It helps me with my invoices, but the same principle works for contracts, letters or meeting notes. Most of the adaptation happens in plain text files: the first names, the dictionary and the prompts.

**It is not that hard to build.** The code is about a thousand lines of Python. The trickiest part was not connecting the AI, but understanding what not to show it.

**LangGraph is a bit oversized here, and I stand by that choice.** A script could have chained these steps. But this project showed me in practice what LangGraph is for:

- chaining nodes and choosing the next one based on the result;
- passing information from one step to the next;
- keeping a trace of every step, since everything goes through well-defined nodes.

In the end, I have a product that runs on its own on my Windows PC. Installed as a service, it watches a folder and renames the PDFs that arrive there. Only the analysis leaves the PC: the text of the documents is sent to the Gemini API, which is worth weighing before dropping sensitive documents there.

The code is available on [GitHub](https://github.com/renaudharduin/sense-doc-ai), under the AGPL-3.0 license.
