---
title: "Product brief — sense-doc-ai"
template: brief
version: 1.4.0
status: final
created: "2026-11-30"
updated: "2026-12-05"
mode: freeform
sources:
  - sample/index.md
---

# Product brief — sense-doc-ai

## Executive summary

SenseDoc AI names incoming PDFs based on their content so that users can quickly find them by searching filenames in their file manager. The name combines a date, an author when identifiable, and keywords that are both consistent across documents and specific enough to distinguish topics.

## Problem

The user receives PDFs and wants to find them on disk based on what they discuss. The filename should serve as a compact index. An example of a current search and the time it takes still need to be specified.

## Solution

SenseDoc AI reads the PDF and constructs a name following the structure `YYYY MM DD Author (if found) up to 2 reference keywords 3 free keywords.pdf`. Spaces separate all elements, including the date components and collision suffix.

SenseDoc AI uses native text and applies OCR to image areas that need it. The saved PDF preserves native text and images, with recognized text embedded in the PDF so it can be searched or selected.

The repository provides an [index of 80 public PDFs in English](../sample/index.md), covering corporate results, technology developments, data, AI and economics. This corpus can be used to test the first selected use case.

## Differentiation

The filename carries searchable information. A search for `AI` should therefore find both documents using `AI` and those discussing `artificial intelligence`.

## Target audience

Target audience: the user, who receives PDFs and wants to find them in their file manager.

## Success criteria

- Windows has priority (P1) and the workflow runs as a Windows service, controlled through a configuration file and traceable through log files. Linux is planned for P2. On each supported system, the user can obtain a correctly named PDF, find it in their file manager and search recognized text when OCR was needed.
- The name starts with a date in `YYYY MM DD` format. Give priority to the document date stated in the PDF content. Otherwise use, in order, the creation date in PDF metadata, the file creation date on disk, then its last modification date. A report dated March 15 whose PDF was created on March 20 takes the March 15 date.
- The author is a person from a configurable list. Their name appears after the date when SenseDoc AI detects that person in the content. Different spellings of the same person's name map to a reference form. If several listed people are detected, select the most frequent.
- Select at most two main topics from the dictionary. Put the dominant topic first, then the secondary topic if relevant. For example, a document about AI uses `AI` as its first keyword, even if the text uses `artificial intelligence`. A document about economics uses `économie` as its first keyword.
- Three free keywords, chosen by SenseDoc AI from the content, make the subject more specific.
- In a saved mixed PDF, a search in the PDF reader finds both a word in the native text and a word appearing only in an image in the original PDF.
- Editing the configuration file allows authors, reference keywords and their variants to evolve.

## Scope

The first version covers incoming PDFs, filename construction and two editable dictionaries in a format such as JSON. The author dictionary retains reference forms and grows through use. The keyword dictionary maps synonyms to a reusable reference term.

The first version supports native, scanned and mixed PDFs, including pages combining native text and an image containing text.

## Implementation comparison

A clearly defined business need should allow a change of technology while delivering the same features. The project uses a shared, language independent business specification, followed by two successive implementations of SenseDoc AI, first in Python, then in Rust. Both implementations will be available for comparison as separate branches or versions.

The comparison will use the same reference corpus, dictionaries and acceptance scenarios for both implementations, on Windows in P1 and then Linux in P2. The scenarios will define expected results for naming, date precedence, normalization of authors and topics, and text search in native, scanned or mixed PDFs. Results will be used to verify functional parity and detect regressions. Actual performance of both versions will also be measured and compared on the same machine.
