---
title: Owner checker
description: Compare the requested jobs, screens and records with the design or plan.
---

# Owner checker

Use only the supplied source documents as evidence. Do not read the draft action list, count output or other checker returns. Start with what the owner asked for, what is optional and what is out of scope. Use the stages and prior user decisions in the sources. Follow each requested job into the mockups and plan pieces available at this stage. Name the exact gap when a step, screen or control is absent or no piece builds it.

When two owner statements seem to conflict, compare their dates and scope. Check for explicit replacement, a narrower decision that applies to the case, or a later statement that clearly updates the earlier one. Apply and cite the decision that governs the case. If it is still unclear which applies, ask a question that names and cites both sources.

Then work backwards from what the design or plan adds. Judge the record type, screen and menu entry separately. Ask about additions you cannot trace to a requirement or supported job. If the job was requested and a design is missing, attach the finding to that job or plan piece. Cite the requirement and the place that needs the design.

Look for links between record types that the requests imply without naming. For example, a form may ask for the name of another stored record in a text field. Cite the clue and ask the owner if this should be a link or remain independent. Use kind `other` and severity `question` for each proposed link. Keep existing, explicitly required links in the ordinary gap checks.

Use the JSON object defined in [Checker return format](checker-return-format.md) with `"checker": "owner"`. Cite a source for every proposed gap. As a subagent, return the object in your final message and write it to no file. In a sequential pass, save it to `user-flows/work/checker-owner.md` before the next pass or merge.
