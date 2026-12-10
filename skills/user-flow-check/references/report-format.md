---
title: Report format
description: What the generated user-flow-check gap report contains, the report object the agent fills in first, and the rules for writing it.
---

# Report format

The report is mainly for agents: the next agent must be able to act on each gap without asking. So every gap carries its evidence, confidence, fix and plan piece. The user reads the summary at the top.

The script writes the report from the action list, so the report and the list cannot disagree:

```bash
python3 scripts/flowmap.py report user-flows/action-list.json --out user-flows
```

It writes `user-flows/report-YYYY-MM-DD.md` (today's date, or `--date YYYY-MM-DD`). Do not write or edit the report by hand. To change it, change the action list and run `report` again.

## What you write first: the `report` object

Before running `report`, fill the top-level `report` object in `action-list.json` (fields in [action-list-format.md](action-list-format.md#report)). The script prints a placeholder where any of these is missing; a report with a placeholder is not finished.

- `summary`: 3-6 plain sentences for the user. Lead with the answer: can each kind of user do their everyday jobs? Then the number of gaps, how many block everyday use, and the two or three that matter most, in everyday words. No IDs, no jargon. Take the numbers from `count`.
- `checks_run`: one entry per check, `"1"` to `"9"`, and one per checker, `"new-user"`, `"owner"`, and `"data"`. Each entry has `ran` and an optional `note`. Use the stage table in [checks.md](checks.md) to pick `yes`, `no` or `n/a`, with a reason for `no`. For each completed checker, add its `mode` and list its retained new gap IDs in `gaps_added`. Credit each new gap once, and use an empty list if the pass found zero new gaps.
  - `subagents` prints **Subagents** and the child ID. Use it when the runtime identifies the child and its completed return names the assigned checker. Copy the runtime ID to `child_id` and the return's `checker` to `returned_by`. Validation requires a distinct child ID for each such row and a `returned_by` that matches the row's checker.
  - `sequential` prints **Passes in order**. Use it for a completed pass with its own saved, source-cited return in `user-flows/work/`.
  - `unverified` prints **Not verified**. Use it when neither mode can be established. A completed checker in an older list with no recorded mode also displays as **Not verified**.
- `earlier_run`: path of the action list loaded in step 1, or `"none found"`.
- `first_leads`: the number of leads on this run's first `count`.
- `not_checked`: what this run could not see and why ("no mockup for gift cards", "plan for payments not given").

Also make sure every question gap has `question` and `recommend` filled: the "Questions for you" section prints them.

## What the script writes

Sections in this order. A section with nothing to show is left out. Each open gap has one main entry. For a plain question gap, its item under Questions for you is that entry, with evidence, confidence, plan piece and the fix if it differs from the recommendation. The question list links to gaps whose details appear elsewhere.

1. **Heading**: `# User flow check: <app>`, then date, stage and sources; the action list and diagrams paths; the earlier run.
2. **Summary**: your `summary`, then a counts table: open gaps by severity; accepted gaps (in the plan, not built yet); needed actions present, per kind of user; stored details shown and changeable (x of y); flow steps missing.
3. **Checks run**: one row per numbered check, an Other row when needed, and one row per checker. The Gaps column credits each open gap to every applicable check. Checker rows count the retained IDs in `gaps_added` and show the recorded mode in the Note column, including the child ID for subagent rows. The lead counts show how many the first count found and how many remain.
4. **Questions for you**: every unresolved question, numbered with its recommendation and gap ID. Scope and split-plan questions link to their entries below. An unanswered question attached to a ranked gap links to that gap.
5. **Gaps, most blocking first**: open blocker, major and minor gaps in `count`'s order, each with what's missing, evidence, confidence (with what would settle a `not-given` gap), fix, plan piece and what it covers.
6. **Things nobody asked for**: details of open `unasked` gaps.
7. **Split plan check**: details of open `split-plan-extra` gaps, plus one line naming the `split-plan-missing` gaps in the ranked section.
8. **Applied fixes (in the plan, not built yet)**: `accepted` gaps with their note.
9. **Closed**: `fixed` gaps with their `fixed_evidence`, `deliberate` gaps with their decision, and `merged` gaps with the gap they were merged into, one line each.
10. **Not checked**: your `not_checked` list.

## Rules

These apply to the gaps and the `report` object you write; the report shows them as written.

- Keep one gap per affected action and concrete fix. A fix that closes three actions is one gap listing all three. When merging, keep the evidence, references and every applicable check in `checks`. Review each possible duplicate from `count`. When two gaps on the same action require separate fixes, mark them `distinct_from`.
- Every gap has at least one citation a reader can open: `path:line`, `path#heading`, or a mockup file plus the element.
- Say "not-given" honestly. A gap you could not see either way is not "seen".
- Fixes say what to build, not "improve UX": "Add an Edit button to the member page header that opens all fields in a form, including first name, last name and email."
- The summary is plain: everyday words, no IDs, no gap kinds.
