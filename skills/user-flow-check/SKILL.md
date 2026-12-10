---
name: user-flow-check
description: Plan and check user flows before an app is built, from an idea, spec, mockups or build plan. Lists each kind of user, the app's things and their everyday actions, then finds what is missing - actions with no screen or button, one-sided links, screens nothing leads to, steps with no way in, knock-on effects, things nobody asked for, split plans that no longer add up. Writes a ranked gap report, Mermaid diagrams with an HTML page, and a reusable action list. Use when someone asks to check or draft user flows ("help me come up with the user flow"), find what is missing in a spec, mockups or plan, check users will be able to do their everyday jobs, run a CRUD or object/action check on planning documents, check a plan split into PRs still covers everything, or spot screens or record types nobody asked for. Not for checking an app that is already built, its code or the live app, and not for visual design reviews.
---

# User flow check

> **Bundled scripts require Python 3.** Run them with `python3` (or `python` if that is the only Python 3 your environment exposes).

Find what a person will not be able to do in an app, before it is built. Code review and automated tests check the code that exists; they do not notice a "New" button that was never built, a link you can make but never see, or a menu item nobody asked for. This skill starts from what each kind of user needs to do, every day, and checks that each of those jobs has a way in, a screen, a control and somewhere to land.

It works on planning material: an idea, a spec, mockups, or a build plan (whole or split into pieces). It does not read a built app's code or try the live app, and it does not review visual design; say so if asked. Once the app is built, hand the saved action list (the grid of record types and jobs, and the flows) to a verify or browser-testing step that tries each needed job, for each role listed on it, in the real app.

## What you produce

Keep every file you create for the run inside its `user-flows/` folder in the project (see step 1). Put helper scripts, notes, checker returns and temporary files in `user-flows/work/`. When a command you run writes temporary files, set `TMPDIR` to that folder's absolute path for it.

| File | What it is | Who reads it |
|---|---|---|
| `action-list.json` | The saved action list: users, things, connections, screens, actions, flows, gaps, decisions, plan pieces. Format: [references/action-list-format.md](references/action-list-format.md). | Later runs, a verify step on the built app, the split-plan check |
| `report-YYYY-MM-DD.md` | Ranked gap report with a short plain summary on top, written by the script from the action list. Contents: [references/report-format.md](references/report-format.md). | Agents first, the user second |
| `user-flows.md`, `user-flows.html` | Diagrams, written by the script. Rules: [references/diagrams.md](references/diagrams.md). | The user |

The action list is the source of truth. The report and diagrams are built from it, so record every finding there first.

## Step 1. Set up

1. **Look for an earlier run.** Search the project for `user-flows/action-list.json` (or any `action-list.json` whose `schema` is `user-flow-check/1`). If one exists, load it: keep its IDs, its `decisions` (questions the user already answered: do not ask them again) and its gap statuses. This run updates it. Clear the old `report.checks_run` before the first validation and record what ran this time.
2. **Name the stage and the sources.** List what you were given and tag each as `idea`, `spec`, `mockups` or `plan`. Set `stage` to the latest one. Record each in `sources`. If the user named a folder but not which files matter, read its index or README and pick the spec, mockups and plan yourself.
3. **Pick the folder.** Use the existing run's `user-flows/` folder if there is one. Otherwise create `user-flows/` beside the spec or plan (or in the project's docs folder). If you found an earlier list elsewhere, copy it into this folder and keep its IDs and decisions. Say where in your first message.

## Step 2. If there is only an idea, ask first

With only an idea, there is nothing to check yet; the job is to draft the flows with the user. Ask one round of plain questions before drafting:

- Who uses it? List the kinds of users (for example, member, front desk, admin).
- What does each one need to get done, in their own words?
- Which of these happen every day, and which rarely?

Send the questions, then end your turn. When they answer, draft the action list and flows from their answers plus the starter list (step 3), and continue at step 4 with the checks that make sense for a draft (grid, connections, "can you get there", things nobody asked for, common gaps).

**Nobody to answer** (you are running for another agent, or the user says "just report"): do not stop. Draft from the idea and the starter list, record each question as a gap with kind `other` and severity `question` (fill `question` and `recommend`), and still write all the files.

## Step 3. Draft the action list

If fresh subagents are available, start the three checkers first and draft while they run ([when and how](#run-three-fresh-checks)). Build the inventory in `action-list.json`. Read [references/reading-sources.md](references/reading-sources.md) for how to pull each part out of a spec, mockups or a plan.

1. **Kinds of users** (`users`): every role the material names. If it names none, use one user and say so.
2. **Things** (`things`): every kind of record or object a user works with (customer, class, booking, page, invoice). Mark `asked_for` from the brief or spec: `yes`, `no` or `unclear`. List each stored detail in the thing's `fields`.
3. **Connections** (`connections`): every link between two things (a booking belongs to a member and a class).
4. **Screens** (`screens`): every page, panel or dialog, with what leads to it and where it leads, whether it has a menu entry (`in_menu`), whether the mockups draw it (`in_mockups`) and which plan piece builds it (`plan_piece`).
5. **Actions** (`actions`): for each thing and each kind of user, the jobs they need. Start from [references/starter-list.md](references/starter-list.md): layer 1 for every app, plus the layer 2 extras for this kind of app. Add the jobs the material itself names. Set `needed`:
   - **Core jobs start `yes`**: create, view list, view one, edit and delete for every thing the brief asks for, plus link and see links for each connection the material states, even when the material never mentions them. A missing core job is a normal gap, ranked by what it blocks.
   - **Optional jobs start `undecided`**: move, duplicate, change status, restore, find, bulk, export, history and the layer 2 extras, unless the material makes them clearly needed.
   - **`no` only with a `reason`** citing the material, or a `decision` ID from a past answer. `validate` fails without one.
6. **Main tasks as flows** (`flows`): one flow per main task per kind of user, each under about 15 steps. Pick the tasks a user does most and the ones that cross several things (add a person and put them on a list). At each decision point, draw the applicable outcomes using `next` and `next_labels`: success, a rule or validation failure, permission refused, cancellation or leaving without saving, and an empty state. Show where each outcome lands and how the user can continue or stop. Mark each missing outcome as a missing step and give it a gap ID, so it draws as a red dashed box. See [diagram rules](references/diagrams.md#shaping-flows).

When mockups exist, work backwards from them too: list what is there, then ask what each thing on screen needs to be useful. Do not trust the spec alone: the failure this skill exists for is a spec that never mentioned "add a person to a list", so nobody built it and every review passed.

**Write a large list in parts.** With more than a handful of things, write the users, things and connections first, then the actions and screens one thing at a time, and run `validate` (step 4) after each part. Do not trim rows to make the file shorter: one action row may list several users when the job, screen and control are the same for all of them.

## Step 4. Run the checks

Read [references/checks.md](references/checks.md) and run each check that applies to the stage. Judge every status for the latest stage, using the per-stage meaning of `present` in checks.md: a button in a mockup is evidence the job is needed, not proof the plan builds it. In short:

1. **Grid**: each thing x each action, per kind of user. Every needed cell has a screen and a control (button, menu item, link, form).
2. **Connections**: for each link, can a user make it, see it from both sides, change it and undo it? Is every stored detail (thing `fields`) shown and changeable somewhere?
3. **Screens x actions**: dead ends (a screen with no way on) and screens nothing leads to.
4. **Can you get there**: follow each action's prerequisites back to the start. The first step with no way in is the gap.
5. **What happens elsewhere**: knock-on effects of each action (deleting a company deletes its people?).
6. **At each action**: who may do it, how they get there, what must exist first and whether they can create it from here, the empty and error states, where they land, and how they go back or undo. For each main job, also find any stated rule and what reversing, copying or failing it does.
7. **Things nobody asked for**: judge the scope of each record type, screen and menu entry separately. Ask about additions the brief does not support. When both mockups and a plan exist, also check drawing coverage: put a requested job's missing design under its action or plan piece, and flag any drawn screen that no piece builds.
8. **Split plans**: every needed action lands in at least one piece; work in a piece that traces to no action and is not in the brief is flagged. Details: [references/split-plan-check.md](references/split-plan-check.md).
9. **Common gaps list**: go through the 21 "Gaps that most often go missing" in [references/starter-list.md](references/starter-list.md) and set `common` on each gap that matches one.

Record each finding in `action-list.json` with an ID, the evidence (spec or plan line, or mockup file and element), a confidence level and a fix. Keep one gap per affected action and concrete fix. If one fix covers several actions, list them together. Merge repeat findings, keep the evidence and references, and list every applicable check in `checks`. Confidence is one of:

- `seen`: you looked where it should be and it is not there (no "New" button in the toolbar markup).
- `inferred`: you reasoned to it from what is there (the plan's data model stores this field, but no planned screen edits it).
- `not-given`: the material you were given does not cover it (there is no mockup for Lists). Say what would settle it.

Then run the script to validate and to surface leads you missed. `scripts/` is in this skill's folder; run it by its full path, and point it at the `user-flows/` folder picked in step 1.

```bash
python3 scripts/flowmap.py validate user-flows/action-list.json
python3 scripts/flowmap.py count user-flows/action-list.json
```

`validate` must PASS before you go on. `count` lists **leads** for omissions, open questions, missing flow branches and possible duplicates. Write down how many leads the first `count` listed (`report.first_leads`).

### Run three fresh checks

**When.** With fresh subagents, start the checkers as soon as step 1 has named the sources (at idea stage, once the user's answers are saved), and draft the list while they run. They never see the draft, so starting them early keeps them independent and saves time. Merge their returns only after the first `count`, so `first_leads` measures your own draft. Passes in order cannot overlap with drafting: run them after the first `count`.

Give each checker its prompt file, the paths to the sources in scope, and the absolute path of `user-flows/work/` as the only place it may write. The prompt links to the [checker return format](agents/checker-return-format.md): the checker returns its JSON in its final message. If the idea or relevant prior user decisions exist only in chat or in an earlier action list, save just that source material in a note under `user-flows/work/` and supply its path. Keep the draft action list and all `count` output out of checker inputs. Save each return in `user-flows/work/` as `checker-new-user.md`, `checker-owner.md` or `checker-data.md`.

| Checker | What to read |
|---|---|
| New user | [New user prompt](agents/new-user-prompt.md) |
| Owner | [Owner prompt](agents/owner-prompt.md) |
| Data | [Data prompt](agents/data-prompt.md) |

- **Claude Code** — Start a new subagent in parallel for each checker. Give it only its prompt file, the source document paths and the work folder path. Wait for each return.
- **Codex** — Start the three checkers in parallel with `spawn_agent`. Pass `fork_turns: "none"` on every checker call so it starts without the main agent's history. If `spawn_agent` is missing, whoever starts Codex can turn it on for one run with `codex exec --enable multi_agent_v2`.
- **Passes in order** — Use these if fresh subagents are unavailable or a dispatch fails. Re-read the sources for each pass. Save each return as above before starting the next pass or merging, even if it found no gaps. Use the same return format for every checker.

Only the main agent writes `action-list.json`. Check each proposal against its source and the latest stage. Add supported new gaps and update the action, field, connection, screen, flow or plan references they cover. Keep one ID when findings describe the same fix: set the other gap to `status: "merged"` with `merged_into` naming the kept gap, never delete it, and move its references to the kept ID. Use `distinct_from` only after confirming that each gap sharing an action needs its own fix. Keep existing decisions and IDs when you merge a new proposal into an older gap. When two checkers find the same new gap, credit it once in the table's order. Evidence added to an existing gap does not count as a new gap.

Record each completed checker and its retained new gap IDs in `report.checks_run`. Use `mode: "subagents"` only when the runtime gives you the child's ID and you receive a completed return from that child whose `checker` matches the assigned checker. Save the observed ID in `child_id` and the return's `checker` in `returned_by`. Use `mode: "sequential"` for a completed pass with its own saved return, or `mode: "unverified"` if neither can be shown. Note any sources the checker could not cover.

Run `validate` and `count` again. Turn each unresolved lead into a gap, a question or a correction to the list. Repeat until `count` lists no leads, using step 5 for questions that require an answer.

## Step 5. Ask what you cannot tell

Some gaps may be deliberate: the spec might leave out "restore" on purpose. When you cannot tell whether a gap is a mistake or a choice, ask the user in one round. Keep the questions plain and broad; do not ask what you can look up.

- **Resolve apparent conflicts first.** Before recording or asking a question about conflicting owner statements, compare their dates and scope. Check whether one explicitly replaces the other, whether a more specific statement covers this case, or whether a later statement clearly updates the earlier one. Apply the decision that governs the case and cite it. If the conflict remains unclear, name and cite both sources in the question.
- **Group them.** Never ask one question per undecided action. Group undecided actions that share an answer into one broad question ("Should deleted things be restorable, or is delete final, for all record types?"). Aim for a handful of questions, most blocking first.
- **Recommend an answer.** Recommend the starter-list default (needed) unless the material shows the omission is deliberate (a stated non-goal, a read-only thing, a later-stage note), and say which in the one-line reason.
- **Missing core jobs stay gaps.** List them in one grouped question ("These core jobs are missing: ... Say so if any are on purpose."); their gaps keep their severity. Never record a grouped question as its own gap when its items are already open gaps: put its `question` and `recommend` on the most blocking of those gaps.

Send this, then end your turn:

```text
Before I write the report I need <n> answers. Each has my recommendation; reply "go" to accept them all, or give the numbers you want to change.

1. <question> Recommended: <answer>. <reason> (settles <gap or action IDs>)
2. ...
```

Record each answer in `decisions` (question, answer, date, gap IDs). Set the actions' `needed` to `yes`, or to `no` with `decision` set to that entry's ID. Set the gaps to `deliberate` (with `decision`) or keep them `open`. Later runs read `decisions` and do not ask again.

If nobody can answer (you are running for another agent, or the user says "just report"), leave optional actions `undecided`. Record each unanswered question group as an open gap with severity `question`, filling `question` and `recommend` and using the kind that fits. Missing core jobs stay ranked gaps. Every unresolved question appears under "Questions for you", with a link to its details when they appear in another section. Include scope questions, split-plan questions and questions about implied connections.

## Step 6. Write the outputs

1. Fill the `report` object in `action-list.json`: the plain `summary`, `checks_run` (checks 1 to 9 and the three checker passes), `not_checked`, `earlier_run` and `first_leads`. Details: [references/report-format.md](references/report-format.md). Then run `validate` and `count` once more.
2. Draw the diagrams and write the report:

   ```bash
   python3 scripts/flowmap.py render user-flows/action-list.json --out user-flows
   python3 scripts/flowmap.py report user-flows/action-list.json --out user-flows
   ```

   `render` writes `user-flows.md` (Mermaid and the action grid) and `user-flows.html` (offline Map, Flows, Grid and Gaps tabs). Zoom the diagrams and click a gap box or row to open its details over the page ([references/diagrams.md](references/diagrams.md)). `report` writes `report-YYYY-MM-DD.md` from the list, with the counts and gap order from the script. If it shows a placeholder, fill the `report` object and generate it again.
3. Tell the user, in this shape:

   ```text
   <n> gaps, <n> block everyday use.
   Most important: <plain title> (<id>); <plain title> (<id>); <plain title> (<id>)
   Still open for you: <n> questions (in the report).
   Report: <path> · Diagrams: <path>
   ```

## Step 7. Apply the fixes the user picks

After the report, ask which fixes to apply ("all blockers", "G-01, G-04", "none"). Write only those into the spec or plan the gaps belong to, each in that document's own style, and set those gaps to `accepted` with a note of where the change went. Do not edit code: this skill plans and checks; building is someone else's step. Do not change anything the user did not pick.

Then run `render` and `report` again, so the diagrams and report match the list. Accepted gaps show as "in the plan, not built yet".

## Running again later

Each run updates the same action list, so the stages build on each other: the actions settled at spec stage become the checklist for mockups, then for the plan. On a re-run:

- Keep IDs stable. Add new ones; never renumber.
- Re-check every `open` and `accepted` gap against the new material. Mark a gap `fixed` only with new evidence, recorded in its `fixed_evidence` (`mockups/members.html:12: New member button`).
- Do not re-ask anything in `decisions`.
