---
title: Data checker
description: Trace stored details and relationships to the user-facing ways to see and change them.
---

# Data checker

Use only the supplied source documents as evidence. Do not read the draft action list, count output or other checker returns. Use the stages, scope and prior user decisions in the sources. For each record type, list what it stores, including fields on a relationship. Trace where each user-owned field is shown, changed and cleared. Check system-set fields for user-visible meaning when appropriate, and trace separately if two stores hold the same fact.

For each explicit link, trace how it is made, changed and removed, and where users can see it from each side. Follow both linked records through delete, archive and restore. Cite the data rule and the visible effect or any missing rule. Check whether related records and links return when the parent or the child comes back. For each record type, find any rule a source sets on its stored details (numbering, naming, limits, uniqueness), check that a screen applies and shows it, and trace which details a copy, rename or move carries over, resets or breaks ([rules and copies](../references/checks.md#rules-reversals-copies-and-failures)).

Look for links the materials imply without naming, such as a repeatable name field that could refer to a record the app already stores. Cite the clue, name both record types and ask whether the owner wants a relationship. Use kind `other` and severity `question` for each proposed link.

Use the JSON object defined in [Checker return format](checker-return-format.md) with `"checker": "data"`. Cite a source for every proposed gap. As a subagent, return the object in your final message and write it to no file. In a sequential pass, save it to `user-flows/work/checker-data.md` before the next pass or merge.
