---
id: 1
type: story
title: "Process native and scanned PDFs from the command line"
parent: epic-sensedoc-ai
covers: [R1, R3, R5, R7]
after: []
refined: true
hitl: false
risk: high
---

# Process native and scanned PDFs from the command line

## Description

The user runs a command on a folder of PDFs and obtains copies with searchable OCR text and per-file logs.

## Requirements

1. **OCR and preservation (R3, FR-5)**
   **Given** a native PDF, a scan and a mixed PDF,
   **when** the user runs the command,
   **then** OCR text is searchable and selectable. Native text and images are preserved in the output, and originals remain intact.

2. **Selection, date and publication (R1, FR-1/7/8/10/13)**
   **Given** configured folders, a PDF dated March 15 in its content and March 20 in its metadata, a PDF prefixed with a date and a PDF in a subdirectory,
   **when** the command examines the folder,
   **then** the eligible PDF's output bears the March 15 date. The other PDFs are skipped. An occupied output path is preserved and the case is logged pending suffix handling.

3. **Fallbacks and logs (R3/R5/R7, FR-11/14)**
   **Given** an OCR failure with sufficient native text and another with insufficient text,
   **when** the command processes the folder,
   **then** it publishes with a warning in the first case, retains only the original in the second, then continues. Logs identify steps and errors per PDF and cases can be replayed.

## Boundaries

The console is launched manually. The same document processing will be reused in the graph, then in the service.

## References

- parent — _bmad-output/epic-sensedoc-ai/epic-sensedoc-ai.md

- PRD — _bmad-output/epic-sensedoc-ai/prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md
- Architecture — _bmad-output/epic-sensedoc-ai/arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md
