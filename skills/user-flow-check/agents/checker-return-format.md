---
title: Checker return format
description: Shared inputs and JSON return format for the three user-flow checkers.
---

# Checker return format

Review the supplied source paths and honor decisions in those sources. Judge the latest stage using [the stage rules](../references/checks.md#what-present-means-at-each-stage). Cite the earlier stage separately when it establishes a requirement.

Return a single JSON object in this shape. Set `checker` to the name assigned in your prompt (`new-user`, `owner` or `data`), even when `gaps` is empty. In `gaps`, give one proposal per concrete fix and collect any affected jobs that fix would cover. Name any missing sources or limits in `coverage_note`.

```json
{
  "checker": "new-user",
  "coverage_note": "",
  "gaps": [
    {
      "title": "The front desk cannot find archived Acme bookings",
      "what": "The plan says staff can restore a booking, but gives them no way to reach archived bookings.",
      "kind": "missing-screen",
      "checks": [3, 4, 6],
      "evidence": ["docs/spec.md:18 (restore requirement)", "docs/plan.md#booking-screens (covers active bookings only)"],
      "confidence": "seen",
      "severity": "major",
      "fix": "Add an Archived bookings view with a Restore control per booking.",
      "covers": {"users": ["Front desk"], "things": ["Booking"], "actions": ["Booking: restore"], "screens": ["Bookings"], "fields": [], "connections": [], "plan_pieces": ["Booking screens"]}
    }
  ]
}
```

- Use the `kind`, `confidence` and `severity` values in the [action list format](../references/action-list-format.md#gaps). Include every applicable numbered check in `checks`.
- Use names from the source in `covers`. Include the thing and job in each action name, and both sides for a link. Use empty arrays where there is nothing to map. Name a missing job even if you were not given its ID.
- Add `settle` for a `not-given` proposal. Say what source would resolve it. For a question, add `question` and `recommend`, and use `severity: "question"`. Name both record types in implied-link questions, show what suggests the link and recommend a direction.
- Every proposed gap needs at least one source citation in `evidence`.
- **Where the return goes.** As a subagent, put the JSON object in your final message; that message is your return, so do not write it to a file. The main agent gives you the absolute path of the run's `user-flows/work/` folder. Write any scratch file only there, and set `TMPDIR` to that path for any command that makes temporary files. Never write to the system or runtime temp folder, the sources, the action list or the final outputs.
- When running as passes in order, save each pass's JSON return in its own file in that work folder before starting the next pass, even if `gaps` is empty.
