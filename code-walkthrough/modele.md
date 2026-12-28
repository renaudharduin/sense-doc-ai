# Epic code walkthrough template

This template describes the `epic-N_code-wt.md` document, produced on request for each epic. The reference example is [epic-1_code-wt.md](epic-1_code-wt.md).

## Rules

- The file is `code-walkthrough/epic-N_code-wt.md`, where `N` is the epic number.
- All quoted code is actual repository code, copied unchanged by a script, with the file and line numbers.
- The walkthrough follows a public document or a reproducible synthetic PDF. Example names are fictional, except for public figures mentioned in a public document. Each step distinguishes observed and expected results; no private document is reproduced.
- Diagrams use Mermaid so GitHub can display them. They are validated with the Mermaid command line tool, then their rendering is reviewed.
- Figures (lines, functions, dependencies) are measured rather than estimated.
- The [BMAD journal](../docs/journal-bmad.md) receives a dated entry if a new event is actually observed.

## Outline

```markdown
# <Product> step by step: the code and <the case being followed>

Introduction: the command or scenario executed, the case being followed, the code files,
and the document structure.

---

## Architecture

### Module and class diagram
Mermaid `classDiagram`: modules marked «module» when the code has no classes,
project classes, external classes used marked with their library, only the
members used. A sentence explaining dependency direction.

### Function reference
One table per module: Function | Parameters | Return | Role | Errors.
Then a constants table: Name | Module | Content.

### Processing logic diagram
Mermaid `flowchart TD` diagrams: the overview, then processing of one item.
A sentence tracing the path taken by the real case.

---

## Step by step: the code and <the case being followed>

### Step N — <Action> (`function`)
Actual code block, with `file`, lines A to B.
Explanation as a numbered list.
**For <the case being followed>:** what actually happened.

---

## Measure complexity yourself
Table: File | Lines | Lines of code | Functions | Role.
Reference points: dependencies, longest function, business logic, sensitive areas,
what the code does not do yet.
```
