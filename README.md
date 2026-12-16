# user-flow-check

An agent skill for **Claude Code**, **OpenAI Codex** and **Gemini CLI** that plans and checks user flows before you build an app. Give your AI coding agent an app idea, spec, PRD, mockups or build plan, and it finds missing screens, missing CRUD actions, dead-end links and scope drift before you write code.

AI coding agents build what the plan says. If the plan never mentions a "New" button, an Edit form, a way to cancel a booking, or a way to get back something deleted, the agent won't build it. Code review and automated tests won't catch it either, because they only check the code that exists. You find out when someone tries to use the app. This skill checks the plan for those holes first.

## Works for any kind of app

The check starts from the jobs nearly every app needs for each kind of thing it stores (create, view, edit, move, change status, delete, restore, find, link, bulk actions, export, history, permissions) and app-wide (sign in, invite users, empty states, error messages, undo, notifications, import and export). It then adds the jobs for your kind of app, for example:

- Online stores: change the cart, guest checkout, order status, cancel and return
- Booking and scheduling: see availability, reschedule, cancel, reminders, time zones
- Content management: drafts, preview, publish and unpublish, schedule, revert
- Projects and tasks, messaging and communities, dashboards and reports, forms and surveys
- Marketplaces (buyer and seller jobs checked separately), internal admin tools, courses, billing and invoicing, CRMs

Anything your own spec asks for is added on top.

## How it works

Use `user-flow-check` for spec review, PRD review, mockup review (HTML or images), or checking a build plan split into pull requests.

1. **Lists users, records and everyday actions.** Maps each kind of user, the records the app stores, and the everyday CRUD jobs people do with them: create, view, edit, link to other records, delete, restore and find.
2. **Checks every step and link.** Verifies that every job has a way in, a screen, a button and somewhere to land. It flags missing features, actions with no screen or button, one-sided links, screens nothing leads to, knock-on effects from deleting or restoring data, things nobody asked for, and split PR plans that no longer add up to the original spec.
3. **Runs three checker passes.** Reviews the plan from three points of view (as subagents where the tool supports them):
   - A **new user** trying to finish each job from start to finish.
   - The **owner** comparing what was asked for against what was drawn or planned.
   - A **data check** inspecting stored details, record links, and delete or restore effects.
4. **Asks instead of guessing.** When your spec or user stories are ambiguous, it asks questions with a recommended answer and remembers your answers on later runs.

## What it produces

Each run writes a `user-flows/` folder beside your spec or plan:

| File | What it is |
|---|---|
| `report-YYYY-MM-DD.md` | A plain summary, questions for you with a recommended answer, then every gap ranked from "blocks everyday use" down to minor, each with a suggested fix |
| `user-flows.html` | An offline diagrams page with four tabs: **Map** (records and the links between them), **Flows** (step-by-step jobs, missing steps in red), **Grid** (every record type against every job, per user) and **Gaps** |
| `user-flows.md` | The same user flow diagrams as Mermaid in Markdown |
| `action-list.json` | The reusable action list: users, records, links, screens, actions, flows and gaps. Later runs update it, and once the app is built you can hand it to a testing step |

## Example: a CRM plan

A run on a planned CRM, checking a spec, mockups and a build plan.

[`examples/crm/`](examples/crm/) is a real run on the plan for stage 2 of a small agency's CRM: a written spec, 11 mockup screens and a build plan split into 10 pull requests. Company and people names are changed; everything else is as the skill wrote it.

The check found 47 gaps. Six block everyday use: for example, nobody could add a new person, company or deal on screen, and nobody could put a person on a list.

**Report summary**

![Top of the report: summary and counts](examples/crm/screenshots/report.png)

**Map tab:** records and links. Red dashed links can't be made or seen on any screen.

![Map tab](examples/crm/screenshots/map.png)

**Flows tab:** each everyday job step by step. Red boxes are steps with no screen or button.

![Flows tab](examples/crm/screenshots/flows.png)

**Grid tab:** every record type against every job, for each kind of user.

![Grid tab](examples/crm/screenshots/grid.png)

**Gaps tab:** gaps ranked, each with a fix.

![Gaps tab](examples/crm/screenshots/gaps.png)

To see the full page, download [`examples/crm/user-flows.html`](examples/crm/user-flows.html) and open it in a browser. It works offline.

## Example: a tutoring app, from a one-line idea

[`examples/acme-tutors/`](examples/acme-tutors/) starts from nothing but this brief: "Office staff match tutors with families, families book weekly sessions, and tutors log each session's notes." Acme Tutors is a made-up company.

With no spec or mockups, the skill drafts everything around those three jobs, so a planning agent can start: the records, the links between them, the screens and buttons each kind of user needs, and the flows. It found 25 gaps, 6 of them blocking (for example, nobody can sign in, staff can't add the tutors and families they need to match, and families can't see when their tutor is free). It also asks 8 questions, each with a recommended answer, such as who may cancel a session and with how much notice.

**Map tab:** what the app stores and how it connects.

![Acme Tutors map tab](examples/acme-tutors/screenshots/map.png)

**Flows tab:** every step is still missing, because nothing is designed yet.

![Acme Tutors flows tab](examples/acme-tutors/screenshots/flows.png)

**Gaps tab:**

![Acme Tutors gaps tab](examples/acme-tutors/screenshots/gaps.png)

## Install

### Claude Code

Install as a Claude Code plugin:

```
/plugin marketplace add Creative-Instruments/user-flow-check
/plugin install user-flow-check@user-flow-check
```

Or copy the skill folder into your Claude Code skills folder:

```
git clone https://github.com/Creative-Instruments/user-flow-check.git
cp -R user-flow-check/skills/user-flow-check ~/.claude/skills/
```

### Codex

Install as an OpenAI Codex plugin:

```
codex plugin marketplace add Creative-Instruments/user-flow-check
codex plugin add user-flow-check@user-flow-check
```

Or copy the skill folder into your Codex skills folder:

```
git clone https://github.com/Creative-Instruments/user-flow-check.git
cp -R user-flow-check/skills/user-flow-check ~/.agents/skills/
```

Older Codex versions read `~/.codex/skills/` instead.

### Cursor

Cursor loads plugins in the Agent Plugins format, which this repository uses (see below). It is not listed in Cursor's plugin marketplace yet.

### Gemini CLI

```
gemini skills install https://github.com/Creative-Instruments/user-flow-check.git --path skills/user-flow-check
```

Then run `/skills list` in Gemini CLI to check it is there.

### Other agents (Agent Plugins)

The repository is also an [Agent Plugins 1.0](https://agent-plugins.org) plugin: `plugin.json` at the top and the skill in `skills/`. Tools that read that format can install the repository as a plugin. Tools that read Agent Skills (`SKILL.md`) folders can use a copy of `skills/user-flow-check/`.

If your tool can't start subagents, the skill runs its three checker passes one after another instead.

## Requirements

- Python 3, standard library only. The skill runs `scripts/flowmap.py` to check the action list and write the report and diagrams.
- Nothing else. Mermaid is bundled, so the HTML diagrams page works offline with no internet connection.

## How to run it

Point your coding agent at your planning documents: an app idea, a written spec or PRD, mockups (HTML or images), a build plan, or several of these together. For example:

- "Check the user flows in docs/spec.md and the mockups folder."
- "Here's the build plan split into PRs. Do the PRs still cover everything the spec asks for?"
- "Help me come up with the user flows for this app idea."
- "Can users do their everyday jobs with what's in these mockups? What's missing?"
- "Run the user flow check again; I've updated the plan."

If you only have an idea, it asks a few questions first. When it can't tell what you meant, it asks you, with a recommended answer. When you run it again, it updates `action-list.json` and doesn't repeat questions you already answered.

## Who it's for

- **Developers using AI coding agents** who want a pre-build UX audit on a build plan or PR breakdown before generating code.
- **Founders, PMs and designers** turning an idea, PRD, user stories or mockups into a complete screen and action list without missing everyday CRUD steps.

## What it doesn't do

- It doesn't check an app that is already built, read app code or test a live app. Once the app is built, give the saved `action-list.json` to a verify or browser-testing step that tries each job, for each kind of user, in the real app.
- It doesn't review visual design.

## License

MIT. See [LICENSE](LICENSE). The bundled Mermaid file is also MIT; see [THIRD_PARTY.md](THIRD_PARTY.md).

The skill in `skills/user-flow-check/` is copied from its source repository at the commit named in [SOURCE](SOURCE).
