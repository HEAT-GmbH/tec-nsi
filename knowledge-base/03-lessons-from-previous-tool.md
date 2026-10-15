# Lessons from the earlier NSI tool (TIIT / Copilot Studio proof of concept)

Sources: `sources/notes/TEC_NSI_Mapping_Tool_Assessment.docx` (NDE Germany, 9 Mar 2026, Gambia mock test) and `NSI_AI_Enhancement_Plan.md`.

## What it was
- Version 1 was the TIIT (Technology Innovation Implementation Tool): React and Tailwind, with Google Gemini. It had four stages (welcome, sector, assessment, results) and rated the 7 functions from 1 to 5.
- The UNFCCC proof of concept was a Microsoft Copilot Studio chatbot on SharePoint with Adaptive Cards. Users picked a country and sector, set High/Medium/Low priority for F1–F7, then answered yes/no barrier questions for the High functions. The output was a "Catalyst Action Plan".

## Findings
- The methodological basis is sound, and it could become a flagship TEC product.
- The landing page described the method but did not invite users in. The six sectors were not named or justified.
- The "max 2 High" rule appeared only on the landing page, not in the tool.
- All 7 functions sat on one card, so users had to scroll inside a chat bubble.
- The yes/no barrier questions were too coarse.
- The output was inline text only: no visuals, no download, no email, no shareable link.
- A single AI model, no external data (NDCs, LT-LEDS, BTRs, TNAs, CTCN), and a generic, non-contextualised output.

## Carried into this repo
Built-in guidance and validation · sector justifications · graded barrier scoring · exportable, evidence-linked plans · the portfolio lens · a plan structure ready for a CTCN request.
