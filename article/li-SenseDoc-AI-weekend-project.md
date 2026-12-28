# Goodbye scan_0042.pdf: my PDFs now rename themselves, with LangGraph & Gemini AI

scan_0042.pdf. scan_0043.pdf. scan_0044.pdf.

Whenever I need an invoice, I have to open them one by one.

I turned that into a weekend project with two goals: fix this small problem, and finally understand what agentic AI engines are for.

The result is called SenseDoc AI. It reads each PDF, including the text inside images, then renames it:

scan_0042.pdf\
→ 2026 11 14 Renaud invoice electricity.pdf

| Before | After |
| --- | --- |
| ![Windows Explorer: scan_0042.pdf to scan_0045.pdf](images/windows-avant.png) | ![Windows Explorer: the four invoices renamed by date, first name and keywords](images/windows-apres.png) |

The animation shows its journey, step by step.

<img src="images/scan-0042-journey-en.gif" alt="Animation: scan_0042.pdf goes through the graph and becomes 2026 11 14 Renaud invoice electricity.pdf" width="420">

My best discovery came from a failed attempt.

At first, I gave Gemini the document along with my keyword list. It found what I told it to look for, even when it had nothing to do with the document.

Looking into why, I learned something that will serve me well beyond this project: the way you ask the question shapes the answer.

So I asked two questions instead of one:

1. What does this document say? (without showing it my list)
2. Do these words have an equivalent in my list? (without showing it the document again)

Since then, the names describe the content much better. And the tool builds up its vocabulary as PDFs come in.

What I learned:

🔹 Start from something that really bothers you. When I know the problem well, I can judge the result.

🔹 A failed attempt is a lead. Mine took me to the right method.

🔹 Using AI well also means choosing what not to show it.

🔹 AI doesn't have to do everything. Out of 12 steps, 4 can call Gemini. The rest is ordinary code.

🔹 An oversized tool can be a good teacher. A script would have been enough, but LangGraph taught me how to chain steps, share a state and keep a trace of everything.

Today, the tool runs on its own on my PC and saves me real effort. The same principle works for contracts, letters or meeting notes.

The full article:\
https://github.com/renaudharduin/sense-doc-ai/blob/main/article/Goodbye-scan-0042-my-PDFs-now-rename-themselves-with-LangGraph-and-Gemini-AI.md

The code is in the same repository, free to access.

(The invoices in the demo are fictional and AI-generated.)

What about you: which failed attempt taught you the most?

#AI #LangGraph #Python #Automation #LearningByDoing
