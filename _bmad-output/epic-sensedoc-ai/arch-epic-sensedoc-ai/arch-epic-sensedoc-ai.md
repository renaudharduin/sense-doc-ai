---
title: "SenseDoc AI architecture — LangGraph orchestration"
template: arch-epic
version: 1.0.0
status: draft
created: "2026-12-02"
updated: "2026-12-05"
---

# SenseDoc AI architecture — LangGraph orchestration

## Context

Windows P1, Linux P2. The service processes PDFs on arrival after a configurable delay. It preserves originals and writes results and logs to designated locations. The business specification is shared by the Python and Rust versions. [Approved PRD](../prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md)

## Repository state

The repository provides the PRD, public demonstration corpus and BMAD tooling. The application components and interfaces below are the proposal for the first implementation.

## Proposed breakdown

- **Windows service** — Detect arrivals, apply the configured delay and verify that the PDF is ready to read. Log per-file results and continue after errors.
- **Document processing** — Extract native text and perform OCR where needed. Apply PRD rules for date precedence, reference forms, naming and collisions. The service controls output writing and preserves the original.
- **Semantic analysis** — Receive extracted text and dictionary candidates. Return ordered topics and three free keywords in a structured form the service can validate. Analysis may also identify date clues and people from the author list present in the text. Precedence and writing rules remain under service control.

## Python architecture choice and demonstration

The Python version will use LangGraph to orchestrate every PDF processing step, including semantic analysis. Its explicit graph makes processing steps and decisions visible. The graph can check an initial response, then resume analysis of a targeted field if incomplete. To illustrate this orchestration's effect, the demonstration may compare the graph with a single call using the same model, extracted text and dictionaries. Naming and publication nodes call service components responsible for constructing the name and writing the PDF.

| Measure | Verification |
|---|---|
| Naming quality | Compare topics, authors, dates and keyword relevance against expected answers or a shared review rubric. |
| Processing robustness | Run PRD scenarios, including a collision, mixed PDF and OCR failure. Also test an invalid model response or timeout. |
| Orchestration cost | Measure time per document, model call count and cost if charged by the provider. |

Measurements will explain the graph's benefits and costs. The Rust version may choose its own orchestration and will be evaluated against the same business scenarios.

## Technical workflow (Windows P1)

The Windows service loads configuration, monitors the directory and submits one PDF per graph run. The first node applies the deadline calculated from detection. The service manages graph startup and shutdown.

| LangGraph node | Action |
|---|---|
| Wait and check | Respect the arrival delay and verify the PDF is available before reading. |
| Check name | If the name starts with an `YYYY MM DD` date, log the file as skipped and close its processing. |
| Extract | Read native PDF text. |
| Apply OCR | Recognize text in necessary areas and apply FR-14 fallback on failure. |
| Analyze | Call Gemini through the client enforcing configured pacing. |
| Validate | Check the structured response and determine whether correction is necessary. |
| Correct | Retry only fields needing correction once, through the same client, then return to validation. |
| Name | Apply business rules and select an available name. |
| Publish | Write the prepared PDF into output without overwriting and preserve the original. If a collision occurs during publication, try the next suffix. |
| Close | Record the per-file result, including warnings or the error ending its processing. |

### Standard logging

Use Python's standard `logging` module, configured by the service. A standard file handler writes logs. Each node records the start and end of its action, including time, run identifier, relevant PDF, node name, completed action duration and result. Use `INFO` for normal execution, `WARNING` for retry or fallback and `ERROR` for failure. The API key and extracted PDF text remain out of logs.

Verify on a success and a retry followed by failure that logs allow reconstructing executed nodes in order for the relevant PDF.

## Component contracts

| Producer → consumer | Data transferred | Verification |
|---|---|---|
| Monitoring → PDF processing | PDF path, detection time and processing deadline | A PDF at the root is handled after the specified delay and when readable. |
| Extraction → analysis | Native text, available OCR text and OCR status | A mixed PDF preserves native text. OCR failure follows FR-14. |
| LangGraph → naming | Date and author clues, ranked topics, free keywords and status | The service checks format, required fields and dictionary compliance before constructing the name. |
| Naming → publication | Windows-compliant base name and prepared PDF path | Publish in output without overwriting. On collision, try the next suffix. |

## Publication and recovery

```mermaid
flowchart TD
    A[PDF submitted by service] --> B[Wait and check]
    B --> N[Check date prefix]
    N -- Prefix present --> L[Close and log]
    N -- Prefix absent --> C[Extract]
    C --> D[Apply OCR if necessary]
    D -- Usable text --> F[Analyze]
    D -- Insufficient text after OCR failure --> L
    F --> G[Validate]
    G -- Correction available --> H[Correct once]
    H --> G
    G -- Persistent failure --> L
    G -- Valid result --> J[Name]
    J --> K[Publish]
    K --> L
```

After a persistent failure preventing publication, log the cause, preserve the source PDF and continue processing other files. The PDF remains eligible for a later attempt, particularly during the startup scan. When OCR fails and native text suffices for naming, carry the warning through to publication as specified in the PRD.

Both on startup and PDF arrival, the `YYYY MM DD` date prefix is the sole criterion for recognizing an already compliant name. The check applies to the beginning of the name before extraction or any Gemini call. An original retained in input whose name does not start with this date remains eligible on restart, even if an output copy has already been produced.

## Model provider for the trial

Text extracted from test PDFs may be sent to a cloud model. The Python version will use a model from the Gemini API's free offering for the demonstration. If a single call serves as a baseline, it will use the same model. The API base URL and model identifier will be configurable. The API key will be supplied separately through `GEMINI_API_KEY` and stay out of the repository and logs.

### Gemini call rate limiting

The configuration file exposes `gemini_min_call_interval_seconds`, the minimum interval in seconds between the start of two Gemini requests. The Gemini client applies this limit across the entire service, including between PDFs and during LangGraph retries. Ready requests wait their turn. The configured PDF arrival delay applies separately.

Verify across several PDFs, including one causing a LangGraph retry, that successive requests remain separated by at least the configured value. Repeat with a second value.

If the free quota is reached, record the case in trial results. Model and quota availability will be checked before starting the comparison.

## Architecture decisions and verification

| Decision | Status | Rule and expected evidence |
|---|---|---|
| AD-1 · Windows service | Agreed | Observe PDF arrival, respect the configured delay and process in the background. Verify startup and shutdown through Windows. |
| AD-2 · LangGraph for Python | Agreed | Orchestrate every processing step, log each node and bound retries. Verify the graph with controlled model responses and illustrate its operation using Gemini on the public corpus. |
| AD-3 · Configurable Gemini | Agreed for the trial | Separate URL, model and key. Check available quota and the interval between initial requests and retries. |
| AD-4 · Preserve files | Agreed | Preserve originals, write to output and assign suffixes on collision. Verify no partial or overwritten output is published. |
| AD-5 · Functional parity | Agreed | Test both versions against the same business scenarios. Windows is P1, Linux P2. |

The exact Gemini model, dependency versions, OCR engine and actual Windows Service Control Manager integration will be chosen based on Windows checks. Prioritize testing OCR on a page combining native text and an image. For the demonstration, record quality differences, duration and consumed calls, including quota refusals.

## Recovery checks

- Verify a PDF with a leading date is skipped without a Gemini call.
- Cause a persistent failure, verify other PDFs continue processing, then verify the failed file is retried on restart if its name remains eligible. Runtime retry pacing remains to be defined.
