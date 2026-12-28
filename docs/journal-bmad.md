# BMAD Journal — SenseDoc AI

**Condensed version.** These twenty milestones draw on the existing work journal; they are not a new test campaign. Dates, failures and limitations are preserved. Where no precise date was recorded, this is stated. Agent names refer to BMAD roles.

<a id="moment-01"></a>
## 1. As of December 2, 2026 — Install and configure BMAD

The journal reports installing BMAD 7.1.0, Core Tools and Method modules, totaling 24 skills. A cloud environment interruption delays configuration. The user accepts the defaults: a single repository configured as `monorepo`, an empty design system. The startup check subsequently finds no local issues. The exact installation date is not recorded; it precedes the project state dated December 2. **Lesson:** distinguish tooling recovery from product progress.

<a id="moment-02"></a>
## 2. As of December 2, 2026 — Turn the need into a brief

BMAD help recommends Mary, the analyst. Her questions turn the need to find PDFs in the file manager into verifiable rules: compact names, OCR for scanned and mixed pages, content dates taking precedence over metadata and disk dates. The example of March 15 in the content versus March 20 in the metadata settles precedence. The Markdown brief and Word export are approved on December 2. **Lesson:** a concrete case clarifies a rule better than a general statement.

<a id="moment-03"></a>
## 3. December 2, 2026 — Define the workflow in the PRD

John, the BMAD product manager, writes the PRD from the brief. The user chooses automatic saving, a configurable directory, PDFs at its root only and a numeric suffix for collisions. Windows has priority; Linux and a comparable Rust implementation remain planned. **Lesson:** record decisions and shared scenarios before comparing technologies; the Python/Rust comparison has not yet been performed.

<a id="moment-04"></a>
## 4. December 2, 2026 — Choose Gemini and LangGraph

Winston, the BMAD architect, frames the Python architecture. Gemini is selected for analysis and LangGraph for orchestration. Each processing step becomes an observable node; call frequency must be limited, including retries. Filtering already dated names prevents reprocessing. **Lesson:** describe responsibilities and errors before adding components.

<a id="moment-05"></a>
## 5. December 2, 2026 — Test OCR before the service

Sofia, the BMAD backlog manager, proposes and revises the breakdown. The user chooses to implement the console with OCR first, then LangGraph and Gemini, and finally the Windows service. The service remains the planned final Windows deliverable. Sofia verifies that the first story is ready for Amelia. **Lesson:** test the uncertain document processing before adding service hosting.

<a id="moment-06"></a>
## 6. December 2, 2026 — Deliver the command and encounter a Windows failure

Amelia builds the Python package, command, OCR, publication and per-file log. The first integration tests pass on Linux. On Windows, a trial fails with Unicode errors during Tesseract discovery. Language folder discovery is adjusted; explicit configuration retains priority. Two tests of the installed version then pass on Windows with `TESSDATA_PREFIX`. The corrected automatic discovery still needs confirmation at this point. **Lesson:** Linux success does not validate Windows discovery paths.

<a id="moment-07"></a>
## 7. December 2, 2026 — Add full-page OCR fallback

A “no text recognized” failure shows that OCR of embedded images alone is not always enough. Amelia adds a second pass over the entire page when neither native nor recognized text is available. Four tests pass on Linux; one case checks an empty first result followed by recognition on the second pass. An additional Linux check confirms a searchable copy and preserved rendering; Windows confirmation remains open at this date. **Lesson:** retain the failure case and test the fallback path.

<a id="moment-08"></a>
## 8. December 5, 2026 — Align naming and close the first story

The user requires spaces between all filename elements, including the date and suffixes. Only a valid `AAAA MM JJ` prefix marks a file as processed; old names with hyphens are reprocessed. The brief, PRD and command are aligned. Four tests pass on Windows and a manual trial confirms the OCR layer; handwriting remains poorly recognized. The first story is closed and a code walkthrough is written. **Lesson:** distinguish printed text search from handwritten annotation recognition.

<a id="moment-09"></a>
## 9. December 5, 2026 — Replace a single author with people mentioned

After semantic naming is implemented, the user clarifies the need: find a PDF by the listed first names it mentions, up to three, from most to least mentioned, then by order of appearance for ties. BMAD retains story 2 as a record of the preceding delivery and creates a follow-up story. The user alone maintains the list, with no person selection by Gemini. **Lesson:** make a change of need after implementation visible rather than silently rewriting the initial decision.

<a id="moment-10"></a>
## 10. December 6, 2026 — Move Gemini settings out of the code

The key can be read from local configuration; the environment variable retains priority. The URL and prompts become configurable. Expected prompt variables are checked before processing. John updates the PRD and Sofia records FR-16 coverage in the epic without reopening the closed story. Thirty-three tests pass on Windows. **Lesson:** reflect an already delivered change in the specification and check incomplete configurations.

<a id="moment-11"></a>
## 11. December 6, 2026 — Identify overengineering and dictionary bias

The system has topics and keywords in two dictionaries. Real calls show that Gemini can copy known terms unrelated to the document. The user observes that this structure goes beyond the need for a single normalized list. John rewrites the PRD as version 2.0.0; Sofia plans a follow-up, story 5. **Lesson:** an early assumption can propagate into the PRD, backlog and code; user feedback must be able to challenge it.

<a id="moment-12"></a>
## 12. December 6, 2026 — Acknowledge unrequested truncation

The 20,000-character limit comes from a code shortcut, not the user's specification. The user requests a parameter and analysis of the entire text. `gemini_max_text_chars` becomes mandatory; the code still reports truncation at this stage. John adds FR-17 to FR-19 to the PRD: long text, delay before publication and in-place renaming. Sofia plans stories 6 and 7. Thirty-five tests pass on Windows. **Lesson:** make a technical limitation explicit and distinguish delivered configuration from chunking still to be implemented.

<a id="moment-13"></a>
## 13. December 6, 2026 — The new prompt still fails; separate the calls

Amelia implements the single keyword list; forty tests pass. The real trial nevertheless reveals the same bias. Two models and several formulations reuse an inappropriate known term when the list accompanies the document; without the list, proposals describe the content. The user chooses two calls: analyze the document alone, then normalize proposals with the list alone. A Normalize node is added and 43 tests pass on Windows. **Lesson:** a simulated test does not prove that model responses are relevant.

<a id="moment-14"></a>
## 14. December 6, 2026 — Measure results on the public corpus

The kit retrieves 74 of the 80 public PDFs. The real trial takes 1,182 seconds and makes 148 calls: 73 PDFs published, including one with incomplete OCR, and one HTTP 429 failure during normalization; the exit code is 1. The third delivery's walkthrough is rewritten around Berkshire Hathaway's public letters. Misleading dates, excessive keyword grouping, a bilingual list and 14 truncated texts remain. **Lesson:** retain the complete results, including quota refusals and incorrect outputs.

<a id="moment-15"></a>
## 15. December 10, 2026 — Deliver the delay, then chunking

Stories 6 and 7, refined with Sofia, are approved. The user starts story 7 before story 6: in in-place mode, update the PDF then rename it after the delay. BMAD subsequently builds analysis of every chunk of a long text and recomposition of their results. The fourth delivery's walkthrough is extended to both stories. Avoiding a second OCR pass on existing text remains separate work. **Lesson:** separate independent changes and keep deferred limitations visible.

<a id="moment-16"></a>
## 16. December 12, 2026 — Build the service and avoid duplicates

After correcting the console trial configuration, Sofia refines the real Windows service: one PDF at a time, configurable polling and delays, unlimited retries. Preparing the plan reveals that with two separate folders, originals would be reprocessed on each restart. The user chooses a publication registry. BMAD builds the core that can be tested without Windows, the pywin32 wrapper, suffixes and `sensedoc-traites.json`. Eighty-two tests pass on Linux; actual Windows service installation remains to be confirmed. **Lesson:** verify recovery and idempotence before leaving continuous processing running.

<a id="moment-17"></a>
## 17. December 22, 2026 — Correct the guide

The first service trial fails with `No module named sensedoc.winservice`: the guide retrieved a branch without the service. The specified branch is corrected and an installation procedure is proposed. **Lesson:** verify that the guide actually retrieves the code it describes.

<a id="moment-18"></a>
## 18. December 22 and 23, 2026 — Prepare a public reproduction, which remains blocked

The user requests reproduction of the dictionary bias on public PDFs. The proposed protocol compares a list learned from Berkshire Hathaway letters, an empty list and the current code's two calls on documents covering other subjects. Sixty-seven of 80 PDFs are retrieved; several sites reject automatic downloads. Gemini rejects the key during the preflight check. The comparative experiment is therefore not run. **Lesson:** do not present a prepared protocol as an obtained result.

<a id="moment-19"></a>
## 19. December 25, 2026 — Test service installation and retain the limitations

The user drops a proposed additional checking node; behavior remains unchanged. The service guide is rewritten after problems are found: the service does not start from a `.venv`, French is missing from the specified OCR folder and the PowerShell 5.1 BOM is rejected. Under Wine, with Windows Python and simulated Gemini, full Python starts the service and processes PDFs, unlike the `.venv`. Eighty-two tests pass on Linux. **Lesson:** Wine and a simulated API do not yet validate the service on real Windows with real Gemini.

<a id="moment-20"></a>
## 20. December 25, 2026 — Accept the BOM and complete the instructions

A Windows trial rejects the configuration at its first character. Configuration and prompt reading now accepts the BOM; 83 tests pass on Linux. The guide then explains the PowerShell `&` operator, variables to redefine in a new window, the missing `recompose` block and testing on copies. The user reports apparent success, but details of generated names and startup of the service itself remain to be confirmed. **Lesson:** preserve the difference between favorable feedback and documented end-to-end validation.
