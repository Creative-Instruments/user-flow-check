# user-flow-check

A skill for Claude Code and Codex that checks an app's plan before it is built. It lists each kind of user, the records the app stores, and the everyday jobs people do with them (create, view, edit, link, delete, restore, find). Then it checks that every job has a way in, a screen, a button and somewhere to land. It flags jobs nobody planned a screen for, links you can make but never see, screens nothing leads to, records nobody asked for, and plans split into pieces that no longer add up to the original.

Code review and automated tests check the code that exists. They don't notice a "New" button that was never planned. This skill does.

## What it produces

Each run writes a `user-flows/` folder beside your spec or plan:

| File | What it is |
|---|---|
| `report-YYYY-MM-DD.md` | A plain summary, questions for you with a recommended answer, then every gap ranked from "blocks everyday use" down to minor, each with a suggested fix |
| `user-flows.html` | A diagrams page with four tabs: **Map** (records and the links between them), **Flows** (step-by-step jobs, missing steps in red), **Grid** (every record type against every job, per user) and **Gaps** |
| `user-flows.md` | The same diagrams as Mermaid in Markdown |
| `action-list.json` | The saved action list: users, records, links, screens, actions, flows and gaps. Later runs update it, and once the app is built you can hand it to a testing step |

## Example: a CRM plan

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

## Install

### Claude Code

As a plugin:

```
/plugin marketplace add Creative-Instruments/user-flow-check
/plugin install user-flow-check@user-flow-check
```

Or copy the skill folder into your skills folder:

```
git clone https://github.com/Creative-Instruments/user-flow-check.git
cp -R user-flow-check/skills/user-flow-check ~/.claude/skills/
```

### Codex

Copy the skill folder into your Codex skills folder:

```
git clone https://github.com/Creative-Instruments/user-flow-check.git
cp -R user-flow-check/skills/user-flow-check ~/.agents/skills/
```

Older Codex versions read `~/.codex/skills/` instead.

## Requirements

- Python 3, standard library only. The skill runs `scripts/flowmap.py` to check the action list and write the report and diagrams.
- Nothing else. Mermaid is bundled, so the diagrams page needs no internet connection.

## How to run it

Point it at your planning documents: an idea, a spec, mockups, a build plan, or several of these. For example:

- "Check the user flows in docs/spec.md and the mockups folder."
- "Here's the build plan split into PRs. Do the PRs still cover everything the spec asks for?"
- "Help me come up with the user flows for this app idea."
- "Can users do their everyday jobs with what's in these mockups? What's missing?"
- "Run the user flow check again; I've updated the plan."

If you only have an idea, it asks a few questions first. When it can't tell what you meant, it asks you, with a recommended answer. When you run it again, it updates the same action list and doesn't ask the questions you already answered.

## What it doesn't do

- It doesn't read a built app's code or try the live app. Once the app is built, give the saved `action-list.json` to a verify or browser-testing step that tries each job, for each kind of user, in the real app.
- It doesn't review visual design.

## License

MIT. See [LICENSE](LICENSE). The bundled Mermaid file is also MIT; see [THIRD_PARTY.md](THIRD_PARTY.md).

The skill in `skills/user-flow-check/` is copied from its source repository at the commit named in [SOURCE](SOURCE).
