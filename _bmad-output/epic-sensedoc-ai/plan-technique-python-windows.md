# Technical plan — SenseDoc AI, Python on Windows (P1)

The [PRD](prd-epic-sensedoc-ai/prd-epic-sensedoc-ai.md) and [architecture note](arch-epic-sensedoc-ai/arch-epic-sensedoc-ai.md) remain the reference documents. The console is used to test the same document processing that will later run as a Windows service.

## 1. Executable skeleton and console OCR

[Story 1](tickets/story-traiter-les-pdf-natifs-et-scannes-en-ligne-de-commande.md)

- Create the Python package, console entry point, example configuration and test fixtures. Provide simple modules for PDF reading and OCR, naming and publication.
- Choose the OCR engine on Windows after testing a mixed page. Integrate OCR and its two fallbacks, then verify that the saved PDF preserves images and native text and makes recognized text searchable.
- Implement manual folder processing, the dated filename filter, date precedence, publication without overwriting and standard per-PDF logging. At this stage, the output filename is used to verify processing and the date. Full semantic naming comes in step 2.
- Run the command on a native PDF, a scan and a mixed page before moving on to orchestration.

## 2. LangGraph and Gemini, still in the console

[Story 2](tickets/story-retrouver-un-pdf-par-auteur-theme-et-mots-cles.md)

- Connect the functions tested in the console to the LangGraph nodes for checking, extraction, OCR, naming, publication and closure. Add analysis, validation and targeted retry nodes.
- Load the dictionaries, connect Gemini and apply the configurable delay between calls. Add full semantic naming and per-node logging through Python's standard `logging` module.
- Rerun the OCR tests from step 1 and verify pacing and retries with controlled responses. Demonstrate the workflow on a public PDF with Gemini.

## 3. Windows service using the tested workflow

[Story 3](tickets/story-executer-le-traitement-comme-service-windows.md)

- Connect the same processing entry point to the Windows Service Control Manager. Add arrival monitoring and the configurable delay.
- Complete publication with collision suffixes and verify recovery on restart. Preserve originals and protect existing files.
- Verify startup and shutdown through Windows, processing without a user session and the same business scenarios as in the console.
