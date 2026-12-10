---
title: The checks
description: How to run each of the nine user-flow checks, what present means at each stage, what counts as a gap, the gap kinds and how to rank them.
---

# The checks

## Contents

- [What "present" means at each stage](#what-present-means-at-each-stage)
- [1. Grid](#1-grid-things-x-actions-per-kind-of-user)
- [2. Connections](#2-connections)
- [3. Screens x actions](#3-screens-x-actions)
- [4. Can you get there](#4-can-you-get-there)
- [5. What happens elsewhere](#5-what-happens-elsewhere)
- [6. At each action](#6-at-each-action)
- [7. Things nobody asked for](#7-things-nobody-asked-for)
- [8. Split plans](#8-split-plans)
- [9. Common gaps list](#9-common-gaps-list)
- [Gap kinds](#gap-kinds)
- [Ranking](#ranking-how-much-it-blocks-everyday-use)

Run every check that the stage allows. Record each finding as a gap in `action-list.json` (fields in [action-list-format.md](action-list-format.md)). One gap per fix: if one button would close three cells, that is one gap that lists three actions.

| Check | idea | spec | mockups | plan |
|---|---|---|---|---|
| 1 Grid | draft | yes | yes | yes |
| 2 Connections | draft | yes | yes | yes |
| 3 Screens x actions | - | if screens are listed | yes | if screens are listed |
| 4 Can you get there | yes | yes | yes | yes |
| 5 What happens elsewhere | - | yes | if shown | yes |
| 6 At each action | - | partly | yes | partly |
| 7 Nobody asked for | yes | yes | yes | yes |
| 8 Split plans | - | - | - | if split |
| 9 Common gaps list | yes | yes | yes | yes |

## What "present" means at each stage

An action's `status` is always judged for the latest stage (the list's `stage`). Earlier stages are evidence that the job is needed, not that it is done: a "New" button in a mockup does not make create `present` at plan stage.

| Stage | `present` means |
|---|---|
| idea | The user's answers say the app will let them do it. |
| spec | The document says the user can do it. |
| mockups | A visible, enabled control does it, and the screen it leads to is also drawn. |
| plan | A named plan piece says it builds both the screen and the control. Set the action's `plan_piece`. |

- At spec stage the spec is the whole design: a needed job it never mentions is `missing` (you looked and it is not there), not `unknown`.
- At mockup stage, a button whose destination has no mockup is not `present`: the control is drawn but the job is not designed. Mark it `unknown` and record a `not-given` gap for the missing screen.
- When a plan adds to an app that is already running, set `built: true` on an action the plan or spec says already exists, and cite that line. Only `built` actions may be left out of every plan piece.

## 1. Grid: things x actions, per kind of user

For each kind of user, make the grid: things down the side, actions across the top (the object-and-action matrix from OOUX, and the CRUD matrix from software testing). For every cell marked `needed: yes`, find the screen and the control that do it, and record both on the action with evidence. A cell is:

- `present`: as defined for the stage above (cite it).
- `partial`: it exists for some fields, some users or one entry point only (Edit works in the table but not on the record page; only some fields can be changed).
- `missing`: no screen or no control.
- `unknown`: the material does not show it either way. A needed `unknown` action must get a gap with confidence `not-given`; `count` lists it as a `not-given` lead until it does.

The core jobs are create, view list, view one, edit and delete for every thing the brief asks for, plus link and see links for each connection the material states. Each needs a row. Leaving a row out or leaving it `unknown` does not finish the check: `count` lists a `core-job` lead for a missing create, view list, view one, edit or delete row, or a connection with no `link` row, a `not-given` lead for an `unknown` one, and a `core-job` lead for one left `undecided` (a question gap does not clear it). Clear a core job only with a row marked `needed: no` that gives a `reason` or a `decision`.

Watch for: a record type with a table but no page; a page with no Edit; no "New" anywhere; a field that is shown but cannot be changed anywhere; two fields squashed into one display, so neither can be edited alone.

## 2. Connections

For each connection between two things, check four parts and record each on the connection:

- `make`: can a user create or change the link, and from which side?
- `see_from_a` / `see_from_b`: is the link visible on both things' pages (or lists)? A link visible from one side only is a `one-sided-link` gap.
- `undo`: can the link be removed?

Set all four. A part left unset or `unknown` with no gap is a `link-part` lead in `count`; a part that is `missing` or `partial` with no gap is a `one-sided-link` lead.

Then check stored details. Record each field the data model or spec stores on a thing in that thing's `fields` list, with whether it is `shown` and `changeable` somewhere, or `system_set: true` when users are not meant to change it. A field that is not shown, or not changeable and not system-set, is a `hidden-detail` gap; list it in the gap's `fields` as `"<thing id>.<field name>"`. `count` lists any such field with no gap as a `hidden-detail` lead, and, from spec stage on, any asked-for thing with no `fields` list at all (`"fields": []` says it stores nothing worth checking). Details stored on a link (a person's role on a deal, the date a member joined a list) go on the thing that holds the link.

From a plan's data model, each foreign key or join table is a connection. Then look for the planned screens that show and change each one.

## 3. Screens x actions

For each screen: what leads to it (`reached_from`), where it leads (`leads_to`), and which actions it offers.

- A screen that cannot be reached from an entry screen is a `no-way-in-screen` gap. `count` walks from the entry screens, so two screens that only lead to each other are caught too.
- A screen with no way on, back or out (not a deliberate end) is a `dead-end` gap. Rows that do not open their record are the common case.
- A needed action with no screen at all is a `missing-screen` gap.

## 4. Can you get there

For each needed action, list what must exist or be true first (`requires`): to book a class there must be a class; to create a class there must be an instructor. Follow the chain back until you reach something a user can do from a start screen. The first link in the chain that is missing is the gap (kind `no-way-in`): it blocks everything after it, so rank it by the most important action it blocks. `count` marks the missing link furthest back with "(furthest back: fix this first)".

Also check roles: if only an admin can create the prerequisite, a member's job depends on an admin; say so.

## 5. What happens elsewhere

For each action that changes or removes data, ask what else changes:

- Delete: what happens to linked things? Cascading deletes (deleting a company deletes its people) are the classic surprise. From a plan, read its data model and deletion rules ("a class's bookings go with it").
- Edit: does changing one field change another (setting a referrer sets the lead source)? Is that stated, shown, and what the user expects?
- Status: does closing or archiving hide linked things, stop reminders, or change totals?
- Two stores of the same fact (a list inside a record and a separate link table) drift apart; flag which one each screen writes.

A surprising effect is a `knock-on` gap. An effect the user would expect but that does not happen is also a gap.

## 6. At each action

For each needed action on the main flows, walk through:

- **Who may**: which kinds of user; is it hidden or disabled for the others, and is that right? (`permission`)
- **How they get there**: which screen and control; how many steps from a start screen.
- **What must exist first**: and can they create it from here without leaving (inline create)?
- **Empty and error states**: what they see with no data, no results, or a failed save; does a failed form keep their input? (`missing-state`)
- **Where they land**: after saving, which screen, and does it show the result?
- **Go back or undo**: cancel, back, undo or restore. (`no-undo`)

### Rules, reversals, copies and failures

Reviews tend to confirm that a job has a button and stop there. For each main job, also look in the sources for these four answers. Search them for rule words (only, must, at most, limit, number, name, copy, rename, move, hide, undo, cancel, fail) near each record type.

- **Stated rule**: does a source set a rule for the job: how something is numbered or named, a limit, a required order, who may do it? Is the rule applied and shown where the job happens, before the user commits? (`missing-state`, or `permission` for who may)
- **Reverse**: what does undoing the job do (undo, unhide, restore, unlink, reopen)? What comes back, what stays lost, and where does the user find it? (`no-undo`)
- **Copy, rename or move**: what is carried over, what is reset, and what breaks (links, files, addresses or settings that point at the old one)? (`knock-on`)
- **Failure, refusal or cancel**: what happens to the user's input and to work already queued, what are they told, and where do they land? (`missing-state`)

If a source states the answer and the design or plan does not follow it, that is a gap: cite both. If no source answers it, record a `question` gap with a recommendation. Example: Acme's spec says a class holds at most 20 members, but the booking screen neither shows the places left nor says what a member sees when it is full.

## 7. Things nobody asked for

Judge "asked for" separately for three things, because they can differ:

- **The thing**: does the brief name this record type? (thing `asked_for`)
- **Its screens**: does the brief or the mockups call for this page or dialog? (screen `asked_for`)
- **Its menu entry**: does the brief or the mockups put it in the menu or sidebar? (screen `in_menu` and `menu_asked_for`)

A record type can be in the spec while nobody asked for it to have its own menu entry. A thing with `asked_for` left out counts as asked for. A menu entry with `menu_asked_for` not set is a lead until you judge it. Anything with no line in the brief is an `unasked` gap with severity `question`, raised as a question: "Gift cards is in the menu, but not in the spec. Keep it (and spec it), or remove it?" Never call it an error; it may be a good idea the owner has not seen yet. Also mark the thing or screen `asked_for: no` or `unclear`, or `menu_asked_for: no` or `unclear` for a menu entry.

**When mockups and a plan both exist**, compare what the plan builds with what the mockups show. Mark each screen's mockup coverage in `in_mockups` and record the piece that builds it in `plan_piece`.

- A requested job whose screen or interaction is missing from the mockups is a design gap. Cite the request and record the missing design under the job, action or plan piece. For a missing screen the plan covers, set the screen's `asked_for: "yes"` and `in_mockups: false`, and include its ID in the design gap.
- If a plan screen or menu entry cannot be traced to a request or to a requested job, ask whether to keep it (`unasked`, severity `question`).
- A screen the mockups show that no plan piece builds is a gap (`split-plan-missing`), ranked by what it blocks.

`count` lists both as leads.

**Left out on purpose.** When a source says something is out of scope, left for later or outside this plan, do not rank a gap about it as a blocker even if it stops a requested job. Record it as a `question` gap: cite the line that leaves it out and the job it stops, and recommend an answer (bring it into scope, or accept that the job waits). If it stops no requested job, set the action to `needed: no` with that line as its `reason`, and record no gap. This applies only to a stated non-goal: a core job the material never mentions stays a ranked gap.

## 8. Split plans

When a plan is split into pieces (PRs, stages, tickets), run [split-plan-check.md](split-plan-check.md). A plan that is not split counts as one piece: record it in `plan_pieces` as one piece listing every action it builds.

## 9. Common gaps list

Go through the 21 items in "Gaps that most often go missing" in [starter-list.md](starter-list.md), one by one, against the material. For each that applies, find the gap you already recorded or add one, and set its `common` field to the item's number (`"common": 7` for rows that do not open the record). An item that does not apply needs nothing. Note in the report's `checks_run` which items you could not check and why.

## Gap kinds

Use one of: `missing-action`, `missing-screen`, `one-sided-link`, `hidden-detail`, `dead-end`, `no-way-in-screen`, `no-way-in`, `knock-on`, `missing-state`, `no-undo`, `permission`, `unasked`, `split-plan-missing`, `split-plan-extra`, `other`.

The report's Checks run table counts each gap by kind. Check 1 covers `missing-action`, 2 covers `one-sided-link` and `hidden-detail`, 3 covers `missing-screen`, `dead-end` and `no-way-in-screen`, 4 covers `no-way-in`, 5 covers `knock-on`, 6 covers `missing-state`, `no-undo` and `permission`, 7 covers `unasked`, and 8 covers `split-plan-missing` and `split-plan-extra`. Kind `other` counts on the Other row. Use `checks` to list all applicable checks on a merged gap, and use `also_kinds` when the same fix clears a lead of another kind. The legacy `check` field overrides the gap's primary check. A gap with `common` set also counts under check 9.

## Ranking: how much it blocks everyday use

- `blocker`: a kind of user cannot do an everyday job at all (cannot create a person; cannot add a person to a list; no way to create the prerequisite).
- `major`: the job can be done only partly, from one side, or with a workaround; or data can be lost or changed by surprise (cascading delete; link visible from one side only; rows that do not open).
- `minor`: polish that does not stop the job (raw dates, an extra click, a missing count).
- `question`: needs the owner's decision (unasked things, unclear plan work, optional starter-list jobs nobody has decided on, a stated non-goal that stops a requested job).

A missing core job is not a question just because the material never mentions it. Rank it by what it blocks, like any other gap, and ask in the question round whether it is left out on purpose.

Within a severity, put first the gap that blocks the most other actions (a missing prerequisite before the actions that depend on it), then the one used most often. Set `rank` on each gap to record this order: `count` prints gaps by severity, then `rank`, then ID, and does not judge blocking itself.

Rate a `not-given` gap by what it would block if it turns out to be missing; its confidence already marks it unconfirmed. Fill its `settle` field with what would settle it.
