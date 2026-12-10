---
title: Split-plan check
description: How to check that a plan split into pieces (PRs, stages, tickets) still covers every needed action, and flag work in a piece that nobody asked for.
---

# Split-plan check

A plan split into pieces can lose work between the pieces: each piece looks complete on its own, but the job that crossed two pieces is in neither. It can also gain work nobody asked for. This check runs in both directions, using the action IDs as the thread that ties the pieces back to the original.

## Record the pieces

Add each piece to `plan_pieces` in the action list:

```json
{"id": "P2", "name": "PR 2: Booking", "source": "docs/plan.md#pr-2",
 "actions": ["A05", "A06"],
 "extra_work": [
   {"what": "Booking confirmation email", "traced_to": "A05"},
   {"what": "Gift card balance table", "evidence": "docs/plan.md:40", "gap": "G-09"},
   {"what": "Shared table component", "in_brief": true, "note": "groundwork for A02 and A05"}
 ]}
```

- `actions`: every action ID the piece builds or changes. Also set `plan_piece` on those actions.
- `extra_work`: work in the piece that is not itself an action: infrastructure, emails, new tables, menu items. Give each a `traced_to` action ID when it serves one, or `in_brief: true` when the brief asks for it directly. Leave both off when you cannot trace it, and put the ID of the `split-plan-extra` gap you raise for it in its `gap` field. Each item clears its own lead, so one question about a piece does not hide the piece's other untraced work.
- Screens and menu entries: set `plan_piece` on each screen the piece builds, and `in_menu: true` when the piece adds a menu or sidebar entry for it.

A plan that is not split counts as one piece: record it in `plan_pieces` as one piece (`P1`) with every action it builds, so the plan-stage checks still run.

## Check forwards: every needed action lands somewhere

At plan stage, every action with `needed: yes` must be in at least one piece, whatever its status, unless it is marked `built: true` (the plan says it already exists in the running app). A button drawn in a mockup does not count: if no piece says it builds it, it will not be built. A needed action in no piece is a `split-plan-missing` gap; its fix names the piece it most naturally belongs to. Pay special attention to actions that need two pieces (a link between things built in different pieces), to "tables" pieces that build view list only, and to pieces that say "follows the mockup" and then list their parts: they cover only the parts listed.

Do the same for screens: a screen the mockups show (`in_mockups: true`) that no piece builds is a `split-plan-missing` gap listing that screen.

## Check backwards: every piece's work ties to something

Every `extra_work` item with no `traced_to` and no `in_brief` is a `split-plan-extra` gap, raised as a question (severity `question`): "PR 1 adds a gift card balance table, which no action or brief line needs. Keep, move to a later stage, or drop?"

When a piece adds a screen or menu entry the mockups do not show (`in_mockups: false`), trace it back to the brief. If it is a requested screen or serves a requested job, record the missing design against the action or piece. If the screen or menu entry lacks clear scope support, ask whether to keep it (`unasked`, severity `question`). Judge a screen's menu entry separately using `menu_asked_for`.

## Check the pieces still add up

- Compare the pieces' combined actions with the action list from the previous stage (the spec-stage list). Any action that was needed there and is in no piece now has been dropped: flag it, even if someone dropped it on purpose, unless a `decisions` entry says so.
- Check order: a piece that needs an action from a later piece cannot be finished on its own (`requires` crosses pieces the wrong way). Report it as `no-way-in` with both pieces named.

`python3 scripts/flowmap.py count` lists needed work in no piece (`split-plan-missing`), extras with no trace (`split-plan-extra`), missing requested designs (`missing-screen`), scope questions (`unasked`), unchecked mockup coverage (`mockup-coverage`) and work in the wrong order (`no-way-in`). Turn each lead into a gap, a question or a correction to the mapping.
