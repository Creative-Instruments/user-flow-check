---
title: Reading each kind of source
description: How to pull users, things, connections, screens and actions out of an idea, a spec, mockups or a build plan, with what to cite as evidence.
---

# Reading each kind of source

Read every source you were given before checking anything. When several stages exist, read them all and compare: a gap that is in the spec and the mockups but fixed in the plan is a different finding from one that is missing everywhere.

## Idea

There is nothing to cite yet. Ask the questions in SKILL.md step 2, then draft from the answers plus the starter list. For each thing the user needs, the core jobs (create, view list, view one, edit, delete, plus link and see links for each connection the answers state) start as `needed: yes`. The other starter-list jobs (move, duplicate, change status, restore, find, bulk, export, history) start as `undecided` unless the answers make them clearly needed; confirm them in the question round. Evidence is "user answer, <date>". If nobody can answer, draft from the idea and the starter list and record the questions as question gaps (SKILL.md step 2).

## Spec or brief

- **Users**: roles, permissions sections, "as a ..." lines.
- **Things**: nouns the user creates, keeps or links (record types, data model, "fields" sections).
- **Connections**: "linked to", "belongs to", "on a list", "with a role on".
- **Actions**: verbs. Note what the spec says users do. For every thing the spec asks for, the core jobs (create, view list, view one, edit, delete, plus link and see links for each connection the spec states) are `needed: yes` even when the spec never mentions them; a core job the spec is silent on is `missing` at spec stage, a normal gap ranked by what it blocks. Ask in the question round whether any is left out on purpose. Add the optional starter-list jobs (move, duplicate, change status, restore, find, bulk, export, history) as `undecided`.
- **Stored details**: "fields" sections and data models list what is stored on each thing. Record them in the thing's `fields`.
- **Asked for**: the spec is the brief. Things, screens and menu entries later stages add that the spec does not name are `unasked` candidates. Judge the thing, its screens and its menu entry separately.

Cite as `path:line` or `path#heading`.

## Mockups

Mockups are usually HTML, images, or a design file export. For HTML, read the markup; for images, look at them.

- **Screens**: each file or frame. Note its title, menu entry, and every link or button that leads elsewhere. Set `in_mockups: true` on each, and record the menu or sidebar entries the mockups show (`in_menu`).
- **Controls**: buttons, menu items, row actions, links, form fields. A field shown as text is not a field that can be edited.
- **Clickable or not**: a table row or name with no link or click handler is not a way to open the record. In HTML, a control hidden or disabled in the markup (`hidden`, `display:none`, `disabled`) is not a working control. A form, panel or dialog marked `hidden` that a button opens is different: it is the drawn destination of that button, not a broken control.
- **A button whose destination has no mockup** (a "New member" button with no form drawn) shows the control is there, but the job is not designed. The action is `unknown`, with a `not-given` gap for the screen it should open.
- **Images**: you usually cannot tell from a picture whether something is clickable or editable. Record those as `not-given`, not `seen`, unless the image shows it plainly.
- **What a mockup leaves out is not proof it is missing.** If a record type has no mockup at all, its actions are `unknown` and the gap is `not-given`: the plan has no design for it, which is itself the gap.
- Check any acceptance checklist that came with the mockups (a CHECKS file or similar): items there are things someone already expects.

Cite as `file:line` for HTML, or `file` plus the element ("toolbar", "row 3") for images.

## Build plan

A plan lists pieces of work. For each piece, note which actions and screens it builds, and any work that is not tied to an action.

- Map every needed action to the piece that builds it. An action no piece builds is a `split-plan-missing` gap, whatever the mockups showed, unless it is already `built`.
- Work that traces to no action and no line of the brief is `split-plan-extra` (as a question).
- A plan that says "tables for X, Y, Z" builds view list, nothing more. Do not assume create, edit or link come with it.
- A piece that says it "follows the mockup" and then lists its parts covers only the parts it lists. A job the mockup shows that is not in the list is not covered.
- Read the plan's data model: each table is a thing, each foreign key or join table is a connection, each column is a stored detail (thing `fields`), and lines such as "a class's bookings go with it" are knock-on effects.
- Record the screens and menu entries each piece adds (`plan_piece` on the screen; `in_menu` when the piece adds a menu or sidebar entry). When mockups also exist, compare the two (checks.md check 7): a screen the plan builds that the mockups do not show is a missing design when it serves a requested job, and a scope question when it does not; a screen the mockups show that no piece builds is a gap.

Cite as `path#piece` or `path:line`.
