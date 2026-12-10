---
title: Diagram rules
description: What the user-flow-check diagrams show, how missing steps are drawn, and how to shape flows so the script draws them well.
---

# Diagram rules

`python3 scripts/flowmap.py render <action-list.json> --out <folder>` draws every diagram from the action list. Do not hand-write Mermaid; change the action list and render again, so the diagrams and the report never disagree.

## What gets drawn

1. **One map of things and connections.** Each thing is a box; each connection is an arrow labelled with the link. A connection with a missing part (cannot make it, cannot see it from one side, cannot undo it) is a dotted red arrow labelled "missing: ..."; partial is dotted amber. A thing nobody clearly asked for is a blue dashed box.
2. **One flowchart per main task per kind of user.** Steps top to bottom, starting from a rounded box naming the user and the task. A missing step is a red dashed box, and the arrow into it is dotted red. The script puts "MISSING:" in front of its label, so write the label without it (`validate` warns if a label already starts with it). A partial step is amber.

The HTML page has four views. Map shows record types and links, Flows shows a chart per task, Grid shows each role's record types and jobs with labeled statuses, and Gaps shows ranked open gaps and accepted fixes. Map and Flows use the full page width, with zoom buttons and Ctrl or Cmd with the scroll wheel. Click a red, amber or blue box or a row in Gaps to open its details over the page. Close details with the button or Esc.

The HTML works offline. `render` puts `assets/mermaid.tiny.js` inside the file (@mermaid-js/tiny 12.4.1, MIT licence in `assets/mermaid-LICENSE.txt`). Use the bundled copy so the page needs no outside requests.

The Markdown file has the same diagrams as Mermaid code blocks, plus the grid of things and actions per kind of user. In the grid, a blank cell means the list has no action row for that user and job: nobody has checked it. It does not mean the job is not needed. `count` lists a missing core job as a `core-job` lead, so fill the row (or mark it `needed: no` with a reason) rather than leaving it blank.

## Shaping flows

- One task, one kind of user, under about 15 steps. `count` warns above 15; split the task.
- Pick the flows that matter: the tasks each user does most, plus tasks that cross several things (add a person to a list; create a deal for a new company).
- Write step labels as what the user does: "Click New member", "Pick a class". Keep them short.
- Put missing steps where the user would expect them, so the red box shows exactly where the flow breaks. Link each missing step to its gap (`gap: "G-04"`); `count` lists a missing step with no gap id as a lead.
- At each decision point, draw the outcomes that apply: success, a rule or validation failure, permission refused, cancellation or leaving without saving, and nothing there yet. For example, set `next: ["s4", "s5"]` on a Save step and `next_labels: {"s4": "Saved", "s5": "Validation failed"}`. Show where each outcome lands, including any retry or return. End a terminal branch with `next: []`. Mark a missing outcome step `status: "missing"` and link its gap so the diagram draws a red dashed box.
- Give every `next` target a non-empty outcome label in `next_labels` when a step has more than one target. `validate` fails if any of those branches lacks a label.
- `count` flags a present or partial step labeled Save or Delete (including "Click Save") with fewer than two outcomes. Where none of the alternate outcomes applies, give the step a short `branch_reason` with evidence.
- When a later stage closes a gap, set the step's status to `present` with evidence; the red box goes away on the next render.
