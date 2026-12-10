---
title: Saved action list format
description: The JSON format of user-flows/action-list.json, field by field, with a small Acme example.
---

# Saved action list format

## Contents

- [Top level](#top-level)
- [things](#things)
- [connections](#connections)
- [screens](#screens)
- [actions](#actions)
- [flows](#flows)
- [gaps](#gaps)
- [report](#report)
- [Example](#example)

One JSON file, `user-flows/action-list.json`, carried across stages. `scripts/flowmap.py validate` checks it. Keep IDs stable across runs: add, never renumber. Unknown extra fields are allowed and kept, but the script ignores them.

## Top level

| Key | Required | Value |
|---|---|---|
| `schema` | yes | Always `"user-flow-check/1"`. |
| `app` | yes | App name. |
| `stage` | no | Latest stage checked: `idea`, `spec`, `mockups` or `plan`. |
| `updated` | no | Date of this run, `YYYY-MM-DD`. |
| `sources` | no | `[{id, kind, path, note}]`: what this run read. |
| `users` | yes | `[{id, name, note}]`: kinds of users. |
| `things` | yes | See below. |
| `connections` | no | See below. |
| `screens` | no | See below. |
| `actions` | yes | See below. |
| `flows` | no | See below. |
| `gaps` | no | See below. |
| `decisions` | no | `[{id, question, answer, date, gaps}]`: answers the user gave. Never ask these again. |
| `plan_pieces` | no | See [split-plan-check.md](split-plan-check.md). List pieces in build order. Each `extra_work` item may carry a `gap` ID, which clears the lead for that item only. |
| `report` | no | What the agent writes into the report. See below. |

Status values, used on actions, connection parts, fields and flow steps: `present`, `partial`, `missing`, `unknown`, `not-needed`. What `present` means depends on the stage: see [checks.md](checks.md#what-present-means-at-each-stage). A status is always for the latest stage; earlier stages are evidence that a job is needed.

## things

`{id, name, asked_for, evidence, fields}`. `asked_for`: `yes`, `no`, `unclear`, judged for the record type itself (its screens and menu entry are judged on the screens). Left out, it counts as `yes` (`validate` warns), so the core-job checks still run.

`fields`: one entry per stored detail, `{name, shown, changeable, system_set, evidence, gaps}`. `shown` and `changeable` are statuses. `system_set: true` means users are not meant to change it (created date, ID), so `changeable` is not required. `count` lists a field that is not shown, or not changeable and not system-set, as a `hidden-detail` lead until a gap covers it (through the field's `gaps` or the gap's `fields`). At spec stage or later, `count` also lists an asked-for thing with no `fields` key as a `hidden-detail` lead; an empty list (`"fields": []`) says it stores nothing worth checking and clears it.

## connections

`{id, from, to, label, make, see_from_a, see_from_b, undo, evidence, gaps}`. `from` and `to` are thing IDs; `see_from_a` is "visible on the `from` thing", `see_from_b` on the `to` thing. Each of `make`, `see_from_a`, `see_from_b`, `undo` is a status.

## screens

`{id, name, thing, entry, end, reached_from, leads_to, asked_for, in_menu, menu_asked_for, in_mockups, plan_piece, evidence}`.

- `entry: true` marks a start screen (in the menu, the home page). `end: true` marks a screen that is meant to finish a task. `reached_from` and `leads_to` are lists of screen IDs.
- `asked_for` (`yes`, `no`, `unclear`): did the brief or mockups ask for this screen, or does it serve a requested job? Cite the job if the screen itself is missing from the mockups.
- `in_menu: true`: the screen has its own menu or sidebar entry. `menu_asked_for` (`yes`, `no`, `unclear`) is judged separately from the thing and the screen: a record type can be in the spec while nobody asked for it in the menu. `count` lists a menu entry with `menu_asked_for` `no` or `unclear` as an `unasked` lead, and one with `menu_asked_for` not set as an `unasked` lead to judge it.
- `in_mockups` (true or false): the mockups draw this screen. Leave it out when there are no mockups.
- `plan_piece`: the plan piece ID or IDs that build this screen.

When there are plan pieces, `count` lists a screen with `in_mockups: true` and no `plan_piece` as a `split-plan-missing` lead. When a piece builds a screen missing from the mockups, a requested screen gets a `missing-screen` lead, and a screen with no clear request gets an `unasked` lead. Once any screen has `in_mockups` set, a piece that builds a screen with no `in_mockups` value gets a `mockup-coverage` lead until you set it.

## actions

| Field | Value |
|---|---|
| `id` | Such as `A01`. |
| `thing` | Thing ID. |
| `action` | The verb, using the bold names in [starter-list.md](starter-list.md) where one fits (`create`, `edit`, `link`, ...). |
| `target` | For `link` and `see links`: the other thing's ID. |
| `users` | Kinds of user who need it. One row may list several users when the job, screen and control are the same for all of them. |
| `needed` | `yes`, `no`, `undecided`. Core jobs (create, view list, view one, edit, delete, and link and see links for each stated connection) of a thing the brief asks for start `yes`; optional starter-list jobs start `undecided`. `count` lists a core job of an asked-for thing left `undecided` as a `core-job` lead, even when a question gap names it. |
| `reason`, `decision` | Required when `needed` is `no`: a short reason citing the material, or the ID of the `decisions` entry. `validate` fails without one. |
| `status` | A status (above), judged for the latest stage. Use `not-needed` only with `needed: no`. |
| `built` | `true` when the plan adds to an app that is already running and this action already exists there (cite the plan or spec line that says so in `evidence`). At plan stage, only a `built` action may be in no plan piece. |
| `screen`, `control` | Where it happens and the button, link or field that does it. |
| `evidence` | Spec or plan line, or mockup file and element. Required when `present`: `validate` fails without it. |
| `requires` | Action IDs that must be possible first. |
| `lands_on` | Screen ID the user ends on. |
| `effects` | Knock-on effects, as short sentences. |
| `plan_piece` | Plan piece ID or IDs. At plan stage a `present` action needs one (or `built: true`); `validate` warns otherwise. |
| `gaps` | Gap IDs. |

## flows

`{id, user, title, steps}`. Each step: `{id, label, status, screen, action, gap, note, next, next_labels, branch_reason}`. Steps run in order unless `next` lists step IDs (use `next: []` for a step that ends a branch). `next_labels` maps a step ID to an outcome label (`{"s5": "class is full"}`). When `next` has multiple targets, each needs a non-empty text label. Use `branch_reason` only when a save or delete step has no applicable alternate outcome, and cite why. Keep flows under about 15 steps and split longer ones.

## gaps

| Field | Value |
|---|---|
| `id` | Such as `G-01`. Number in rank order on the first run. |
| `title` | One line, what a user cannot do. |
| `kind` | One of the kinds in [checks.md](checks.md). |
| `check` | Optional, 1-9. Overrides the primary check inferred from `kind`. |
| `checks` | Optional list of check numbers, 1-9. Use it to keep every check the fix covers. The report credits a gap once per applicable check. |
| `also_kinds` | Optional list of secondary gap kinds the same fix covers. Use when merging findings that clear leads of different kinds. Keep a scope or split-plan question's own kind as its primary `kind` for report placement. |
| `distinct_from` | Optional list of gap IDs on the same action. Use after reviewing a duplicate lead and confirming that these gaps need separate fixes. |
| `common` | Optional, 1-21. The item number in "Gaps that most often go missing" in [starter-list.md](starter-list.md). The report counts these under check 9. |
| `what` | What is missing, in a sentence or two. |
| `evidence` | List of citations. At least one. |
| `confidence` | `seen`, `inferred`, `not-given`. |
| `severity` | `blocker`, `major`, `minor`, `question`. |
| `rank` | Optional number to order gaps within a severity (lower first). `count` orders gaps by severity, then `rank`, then ID. |
| `fix` | The change that closes it, specific enough to build or to write into the plan. |
| `plan_piece` | Which plan piece the fix belongs to, when there is a plan. |
| `actions`, `things`, `screens` | IDs this gap covers. A `count` lead clears only when a gap that is not `fixed` covers it; screen and thing leads need a gap of the same kind as the lead (such as `no-way-in-screen`, `dead-end`, `unasked` or `split-plan-missing`) listing that ID. |
| `fields` | Stored details this gap covers, as `"<thing id>.<field name>"` (`"person.job_title"`). |
| `question` | For gaps with severity `question`: the question to put to the owner, in plain words. |
| `recommend` | For gaps with severity `question`: your recommended answer and a one-line reason. |
| `status` | `open`, `deliberate` (the user said it is on purpose), `accepted` (fix written into the plan, not built yet), `fixed` (new evidence shows it is done), `merged` (folded into another gap; keep it so its ID stays traceable). |
| `merged_into` | Required for `merged` gaps: the ID of the gap that now holds this finding. `validate` fails without one and warns when anything still refers to a merged gap or when gap numbers skip an ID. |
| `decision` | Required for `deliberate` gaps: the ID of the `decisions` entry that says it is on purpose (or list the gap in that entry's `gaps`). `validate` warns without one. |
| `fixed_evidence` | Required for `fixed` gaps: the new evidence that shows it is done (`mockups/members.html:12: New member button`). `validate` warns without it. |
| `note` | Optional. Where an accepted fix was written, or why a gap is deliberate. |
| `settle` | Optional, for `not-given` gaps: what would settle it. |

## report

The parts of the report only the agent can write. `python3 scripts/flowmap.py report` builds the rest from the list ([report-format.md](report-format.md)).

| Key | Value |
|---|---|
| `summary` | 3-6 plain sentences for the user: can each kind of user do their everyday jobs, how many gaps, how many block everyday use, and the two or three that matter most. No IDs, no jargon. |
| `earlier_run` | Path of the action list loaded in step 1, or `"none found"`. |
| `first_leads` | Number of leads on the first `count` of this run. |
| `checks_run` | Keys `"1"` to `"9"` and `"new-user"`, `"owner"`, `"data"`. Each entry has `ran` (`yes`, `no` or `n/a`) and optional `note` (required for `no`). Each completed checker has `gaps_added` (its retained new gap IDs, empty for zero) and `mode` (`subagents`, `sequential` or `unverified`). Credit each new gap to at most one checker. For `subagents`, include its distinct runtime `child_id` and `returned_by` copied from the completed return's `checker`. A missing mode displays as **Not verified**. See [report format](report-format.md#what-you-write-first-the-report-object) for evidence by mode. |
| `not_checked` | List of what this run could not see and why ("no mockup for Lists", "plan for Payments not given"). |

## Example

This example is cut short to show the format: running `count` on it lists `core-job` leads for the jobs it leaves out. A real list has a row for every core job of every asked-for thing.

```json
{
  "schema": "user-flow-check/1",
  "app": "Acme Studio bookings",
  "stage": "mockups",
  "users": [{"id": "desk", "name": "Front desk"}, {"id": "member", "name": "Member"}],
  "things": [
    {"id": "member", "name": "Member", "asked_for": "yes", "evidence": "docs/spec.md:12"},
    {"id": "booking", "name": "Booking", "asked_for": "yes", "evidence": "docs/spec.md:24"}
  ],
  "connections": [
    {"id": "C1", "from": "member", "to": "booking", "label": "books",
     "make": "present", "see_from_a": "present", "see_from_b": "missing", "undo": "present", "gaps": ["G-02"]}
  ],
  "screens": [
    {"id": "members", "name": "Members table", "thing": "member", "entry": true, "leads_to": ["member-page"]},
    {"id": "member-page", "name": "Member page", "thing": "member", "reached_from": ["members"], "end": true}
  ],
  "actions": [
    {"id": "A01", "thing": "member", "action": "create", "users": ["desk"], "needed": "yes",
     "status": "missing", "screen": "members", "evidence": "mockups/members.html: toolbar has Search and Export only", "gaps": ["G-01"]}
  ],
  "flows": [
    {"id": "F1", "user": "desk", "title": "Sign up a walk-in", "steps": [
      {"id": "s1", "label": "Open Members", "screen": "members", "status": "present"},
      {"id": "s2", "label": "Click New member", "action": "A01", "status": "missing", "gap": "G-01"}
    ]}
  ],
  "gaps": [
    {"id": "G-01", "title": "Front desk cannot add a member", "kind": "missing-action",
     "what": "No New member button or form on any screen.",
     "evidence": ["mockups/members.html: toolbar has Search and Export only"],
     "confidence": "seen", "severity": "blocker",
     "fix": "Add New member to the Members toolbar, opening a form for name, email and plan.",
     "actions": ["A01"], "status": "open"},
    {"id": "G-02", "title": "A member's page does not list their bookings", "kind": "one-sided-link",
     "what": "Bookings show their member, but the member page shows no bookings.",
     "evidence": ["mockups/member.html: no Bookings panel"],
     "confidence": "seen", "severity": "major",
     "fix": "Add a Bookings panel to the member page, newest first, each opening its booking.",
     "status": "open"}
  ],
  "decisions": []
}
```
