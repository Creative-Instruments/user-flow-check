#!/usr/bin/env python3
"""Check, count and draw a user-flow-check action list.

Usage:
    python3 scripts/flowmap.py validate <action-list.json>
    python3 scripts/flowmap.py count <action-list.json> [--json]
    python3 scripts/flowmap.py render <action-list.json> --out <folder>
    python3 scripts/flowmap.py report <action-list.json> --out <folder> [--date YYYY-MM-DD]

validate  Checks the file against the format in references/action-list-format.md.
          Exit code 1 when there are errors.
count     Prints totals (actions, gaps, flow steps) and "leads": places the
          file itself shows a likely gap that has no gap entry yet.
render    Writes <folder>/user-flows.md (Mermaid and the action grid) and
          <folder>/user-flows.html (Map, Flows, Grid and Gaps views; click a
          red box or gap row to see the gap).
          The page carries its own copy of Mermaid (assets/mermaid.tiny.js), so it
          works offline and makes no outside requests.
report    Writes <folder>/report-YYYY-MM-DD.md from the action list alone: the
          summary text, checks run and gap sections all come from the file, so
          the report cannot drift from the list.

Python 3 standard library only.
"""

import argparse
import html
import json
import os
import re
import sys
from collections import Counter, defaultdict, OrderedDict
from datetime import datetime
from itertools import combinations
from pathlib import Path
from urllib.parse import quote

SCHEMA = "user-flow-check/1"
STAGES = {"idea", "spec", "mockups", "plan"}
# Stages this skill no longer checks: a built app goes to a verify step instead.
RETIRED_STAGES = {"code": "built app code is no longer checked here; hand the action list to a verify step that tries each job in the real app"}
STATUSES = {"present", "partial", "missing", "unknown", "not-needed"}
NEEDED = {"yes", "no", "undecided"}
ASKED = {"yes", "no", "unclear"}
CONFIDENCE = {"seen", "inferred", "not-given"}
SEVERITY = ["blocker", "major", "minor", "question"]
GAP_STATUS = {"open", "deliberate", "accepted", "fixed", "merged"}
GAP_KINDS = {
    "missing-action", "missing-screen", "one-sided-link", "hidden-detail",
    "dead-end", "no-way-in-screen", "no-way-in", "knock-on", "missing-state",
    "no-undo", "permission", "unasked", "split-plan-missing", "split-plan-extra",
    "other",
}
QUESTION_KINDS = {"unasked", "split-plan-extra"}
# The renderer adds this prefix to missing flow steps, so a label must not carry it already.
MISSING_PREFIX = re.compile(r"^\s*missing\s*:\s*", re.IGNORECASE)
LINK_PARTS = ("make", "see_from_a", "see_from_b", "undo")
MAX_FLOW_STEPS = 15
# Jobs every thing the brief asks for needs; they start as needed: yes.
CORE_JOBS = ("create", "view list", "view one", "edit", "delete")
DETAIL_STAGES = ("spec", "mockups", "plan")  # stages where stored details can be read
CHECK_NAMES = OrderedDict([
    ("1", "1 Grid"), ("2", "2 Connections"), ("3", "3 Screens x actions"),
    ("4", "4 Can you get there"), ("5", "5 What happens elsewhere"),
    ("6", "6 At each action"), ("7", "7 Nobody asked for"), ("8", "8 Split plans"),
    ("9", "9 Common gaps list"),
])
CHECKERS = {
    "new-user": "New user checker", "owner": "Owner checker", "data": "Data checker",
}
CHECKER_MODES = {"subagents": "Subagents", "sequential": "Passes in order", "unverified": "Not verified"}
KIND_CHECK = {
    "missing-action": "1", "one-sided-link": "2", "hidden-detail": "2",
    "missing-screen": "3", "dead-end": "3", "no-way-in-screen": "3", "no-way-in": "4",
    "knock-on": "5", "missing-state": "6", "no-undo": "6", "permission": "6",
    "unasked": "7", "split-plan-missing": "8", "split-plan-extra": "8",
}
COMMON_GAPS = 21  # numbered list in references/starter-list.md
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SAVE_OR_DELETE = re.compile(r"^(?:(?:click|tap|press|choose|select|confirm)\s+)?(?:save|delete)\b", re.I)

EXAMPLES = """examples:
  python3 scripts/flowmap.py validate user-flows/action-list.json
  python3 scripts/flowmap.py count user-flows/action-list.json
  python3 scripts/flowmap.py render user-flows/action-list.json --out user-flows
  python3 scripts/flowmap.py report user-flows/action-list.json --out user-flows
"""


# ---------------------------------------------------------------- loading

def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        sys.exit(f"error: no file at {path}")
    except IsADirectoryError:
        sys.exit(f"error: {path} is a folder; give the path of the action-list.json file")
    except UnicodeDecodeError:
        sys.exit(f"error: {path} is not UTF-8 text; save it as UTF-8 and try again")
    except json.JSONDecodeError as exc:
        sys.exit(f"error: {path} is not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}")
    except OSError as exc:
        sys.exit(f"error: cannot read {path}: {exc.strerror or exc}")


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def is_id(value):
    return isinstance(value, str) and value.strip() != ""


def ids(value):
    """The string IDs in a field that holds one ID or a list of them."""
    return [v for v in as_list(value) if isinstance(v, str)]


def in_enum(value, allowed):
    return isinstance(value, str) and value in allowed


def is_date(value):
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def index(items):
    """Objects with a string id, keyed by id. Anything else is skipped."""
    return OrderedDict((i["id"], i) for i in as_list(items) if isinstance(i, dict) and is_id(i.get("id")))


def records(data, key):
    return list(index(data.get(key)).values())


def steps_of(flow):
    steps = flow.get("steps")
    if not isinstance(steps, list):
        return []
    return [s for s in steps if isinstance(s, dict) and is_id(s.get("id"))]


def asked(thing):
    """A thing counts as asked for unless it is marked no or unclear (unset counts as yes)."""
    return thing.get("asked_for") not in ("no", "unclear")


def is_fixed(gap):
    """Fixed gaps and gaps merged into another no longer cover anything themselves."""
    return gap.get("status", "open") in ("fixed", "merged")


def id_key(value):
    """Sort key that puts G-9 before G-10 (numbers compared as numbers)."""
    return [(0, int(p), "") if p.isdigit() else (1, 0, p) for p in re.split(r"(\d+)", str(value)) if p != ""]


def field_ref(thing_id, field):
    return f"{thing_id}.{field.get('name')}"


# ---------------------------------------------------------------- validate

def validate(data):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["the file must hold one JSON object"], warnings
    if data.get("schema") != SCHEMA:
        errors.append(f'schema must be "{SCHEMA}"')
    for key in ("app", "users", "things", "actions"):
        if key not in data:
            errors.append(f"missing top-level key: {key}")
    if isinstance(data.get("stage"), str) and data.get("stage") in RETIRED_STAGES:
        warnings.append(f"stage '{data.get('stage')}': {RETIRED_STAGES[data.get('stage')]}")
    elif data.get("stage") is not None and not in_enum(data.get("stage"), STAGES):
        warnings.append(f"stage '{data.get('stage')}' is not one of {sorted(STAGES)}")
    if data.get("updated") is not None and not is_date(data.get("updated")):
        warnings.append(f"updated '{data.get('updated')}' is not a date in YYYY-MM-DD form")

    seen_ids = Counter()
    lists = ("sources", "users", "things", "connections", "screens", "actions",
             "flows", "gaps", "decisions", "plan_pieces")
    for key in lists:
        val = data.get(key, [])
        if not isinstance(val, list):
            errors.append(f"{key} must be a list")
            continue
        for n, item in enumerate(val):
            if not isinstance(item, dict) or not is_id(item.get("id")):
                errors.append(f"{key}[{n}] needs an id (a non-empty string)")
                continue
            seen_ids[(key, item["id"])] += 1
    for (key, ident), count in seen_ids.items():
        if count > 1:
            errors.append(f"{key}: id {ident} is used {count} times")

    users = index(data.get("users"))
    things = index(data.get("things"))
    screens = index(data.get("screens"))
    actions = index(data.get("actions"))
    gaps = index(data.get("gaps"))
    pieces = index(data.get("plan_pieces"))
    placed = {x for p in pieces.values() for x in ids(p.get("actions"))}
    decisions = index(data.get("decisions"))

    def check_ref(where, ref, pool, label):
        if ref is None or ref == "":
            return
        if not isinstance(ref, str):
            errors.append(f"{where}: {label} reference {json.dumps(ref)} must be an ID (a string)")
        elif ref not in pool:
            errors.append(f"{where}: unknown {label} {ref}")
        elif label == "gap" and pool[ref].get("status") == "merged":
            warnings.append(f"{where}: refers to {ref}, which is merged into {pool[ref].get('merged_into')}; "
                            "point it at that gap")

    def check_enum(where, field, value, allowed, required=True):
        if value is None:
            if required:
                errors.append(f"{where}: missing {field}")
            return
        if not in_enum(value, allowed):
            errors.append(f"{where}: {field} '{value}' is not one of {sorted(allowed)}")

    for src in records(data, "sources"):
        if isinstance(src.get("kind"), str) and src.get("kind") in RETIRED_STAGES:
            warnings.append(f"source {src['id']}: kind '{src.get('kind')}': {RETIRED_STAGES[src.get('kind')]}")
        elif not in_enum(src.get("kind"), STAGES):
            warnings.append(f"source {src['id']}: kind '{src.get('kind')}' is not one of {sorted(STAGES)}")

    for t in things.values():
        check_enum(f"thing {t['id']}", "asked_for", t.get("asked_for"), ASKED, required=False)
        if t.get("asked_for") in (None, ""):
            warnings.append(f"thing {t['id']}: asked_for not set; treated as yes (set yes, no or unclear)")
        raw_fields = t.get("fields")
        if raw_fields is not None and not isinstance(raw_fields, list):
            errors.append(f"thing {t['id']}: fields must be a list")
            continue
        for n, fd in enumerate(as_list(raw_fields)):
            fw = f"thing {t['id']} fields[{n}]"
            if not isinstance(fd, dict) or not is_id(fd.get("name")):
                errors.append(f"{fw}: needs a name (a non-empty string)")
                continue
            for part in ("shown", "changeable"):
                check_enum(fw, part, fd.get(part), STATUSES, required=False)
            for g in as_list(fd.get("gaps")):
                check_ref(fw, g, gaps, "gap")

    for c in records(data, "connections"):
        where = f"connection {c['id']}"
        check_ref(where, c.get("from"), things, "thing")
        check_ref(where, c.get("to"), things, "thing")
        for part in LINK_PARTS:
            check_enum(where, part, c.get(part), STATUSES, required=False)
        for g in as_list(c.get("gaps")):
            check_ref(where, g, gaps, "gap")

    for s in screens.values():
        where = f"screen {s['id']}"
        check_ref(where, s.get("thing"), things, "thing")
        for ref in as_list(s.get("reached_from")) + as_list(s.get("leads_to")):
            check_ref(where, ref, screens, "screen")
        check_enum(where, "asked_for", s.get("asked_for"), ASKED, required=False)
        check_enum(where, "menu_asked_for", s.get("menu_asked_for"), ASKED, required=False)
        for p in as_list(s.get("plan_piece")):
            check_ref(where, p, pieces, "plan piece")

    for a in actions.values():
        where = f"action {a['id']}"
        if not a.get("thing"):
            errors.append(f"{where}: missing thing")
        check_ref(where, a.get("thing"), things, "thing")
        if not a.get("action"):
            errors.append(f"{where}: missing action (the verb, such as create)")
        elif not isinstance(a.get("action"), str):
            errors.append(f"{where}: action must be text (the verb, such as create)")
        check_enum(where, "needed", a.get("needed"), NEEDED)
        check_enum(where, "status", a.get("status"), STATUSES)
        if not as_list(a.get("users")):
            warnings.append(f"{where}: no users, so it is left out of the per-user counts and grid")
        for u in as_list(a.get("users")):
            check_ref(where, u, users, "user")
        check_ref(where, a.get("screen"), screens, "screen")
        check_ref(where, a.get("lands_on"), screens, "screen")
        for r in as_list(a.get("requires")):
            check_ref(where, r, actions, "action")
        for p in as_list(a.get("plan_piece")):
            check_ref(where, p, pieces, "plan piece")
        for g in as_list(a.get("gaps")):
            check_ref(where, g, gaps, "gap")
        if a.get("status") == "present" and not a.get("evidence"):
            errors.append(f"{where}: marked present with no evidence (cite the screen and control: "
                          "spec line, mockup element or file:line)")
        if a.get("needed") == "no" and not a.get("reason") and not a.get("decision"):
            errors.append(f"{where}: needed is no with no reason or decision (say why, or name the decision ID)")
        check_ref(where, a.get("decision"), decisions, "decision")
        if a.get("needed") == "yes" and a.get("status") == "not-needed":
            warnings.append(f"{where}: needed is yes but status is not-needed; set one of them right")
        if (a.get("action") in CORE_JOBS and a.get("needed") == "undecided"
                and a.get("thing") in things and asked(things[a.get("thing")])):
            warnings.append(f"{where}: {a.get('action')} is a core job of a thing the brief asks for, "
                            "so it starts as needed: yes, not undecided")
        if (data.get("stage") == "plan" and a.get("status") == "present"
                and not ids(a.get("plan_piece")) and a["id"] not in placed and not a.get("built")):
            warnings.append(f"{where}: present at plan stage means a named plan piece builds it; "
                            "set plan_piece, or built: true if the plan says it already exists in the running app")

    for f in records(data, "flows"):
        where = f"flow {f['id']}"
        check_ref(where, f.get("user"), users, "user")
        raw = f.get("steps")
        if raw is None or raw == []:
            errors.append(f"{where}: no steps")
            continue
        if not isinstance(raw, list):
            errors.append(f"{where}: steps must be a list")
            continue
        step_ids = Counter()
        for n, s in enumerate(raw, start=1):
            if not isinstance(s, dict):
                errors.append(f"{where}: step {n} must be an object with id, label and status")
            elif not is_id(s.get("id")):
                errors.append(f"{where}: step {n} needs an id (a non-empty string)")
            else:
                step_ids[s["id"]] += 1
        for sid, count in step_ids.items():
            if count > 1:
                errors.append(f"{where}: step id {sid} is used {count} times")
        for s in steps_of(f):
            sw = f"{where} step {s['id']}"
            if not s.get("label"):
                errors.append(f"{sw}: missing label")
            elif isinstance(s.get("label"), str) and MISSING_PREFIX.match(s["label"]):
                warnings.append(f"{sw}: label starts with \"MISSING:\"; leave it out, the diagram adds it to missing steps")
            check_enum(sw, "status", s.get("status"), STATUSES)
            check_ref(sw, s.get("screen"), screens, "screen")
            check_ref(sw, s.get("action"), actions, "action")
            check_ref(sw, s.get("gap"), gaps, "gap")
            targets = as_list(s.get("next"))
            labels = s.get("next_labels")
            for nxt in targets:
                if not isinstance(nxt, str) or nxt not in step_ids:
                    errors.append(f"{sw}: next step {json.dumps(nxt)} is not in this flow")
                elif len(targets) > 1 and (not isinstance(labels, dict) or not is_id(labels.get(nxt))):
                    errors.append(f"{sw}: next_labels needs a non-empty label for target {json.dumps(nxt)}")
            if s.get("status") == "missing" and not s.get("gap"):
                warnings.append(f"{sw}: missing step with no gap id")
        if len(raw) > MAX_FLOW_STEPS:
            warnings.append(f"{where}: {len(raw)} steps; split flows over {MAX_FLOW_STEPS} steps")

    decided_gaps = set()
    for d in decisions.values():
        decided_gaps.update(ids(d.get("gaps")))
    for g in gaps.values():
        where = f"gap {g['id']}"
        for field in ("title", "fix"):
            if not g.get(field):
                errors.append(f"{where}: missing {field}")
        check_enum(where, "kind", g.get("kind"), GAP_KINDS)
        check_enum(where, "confidence", g.get("confidence"), CONFIDENCE)
        check_enum(where, "severity", g.get("severity"), set(SEVERITY))
        check_enum(where, "status", g.get("status", "open"), GAP_STATUS)
        if in_enum(g.get("kind"), QUESTION_KINDS) and g.get("severity") != "question":
            warnings.append(f"{where}: kind {g.get('kind')} is a question for the owner, so its severity should be question")
        if not as_list(g.get("evidence")):
            errors.append(f"{where}: no evidence (cite a spec line, mockup or file:line)")
        for a in as_list(g.get("actions")):
            check_ref(where, a, actions, "action")
        for t in as_list(g.get("things")):
            check_ref(where, t, things, "thing")
        for sc in as_list(g.get("screens")):
            check_ref(where, sc, screens, "screen")
        for p in as_list(g.get("plan_piece")):
            check_ref(where, p, pieces, "plan piece")
        for fr in as_list(g.get("fields")):
            if not isinstance(fr, str) or fr.split(".", 1)[0] not in things:
                errors.append(f"{where}: field reference {json.dumps(fr)} must be \"<thing id>.<field name>\"")
        for gid in as_list(g.get("distinct_from")):
            check_ref(where, gid, gaps, "gap")
        for kind in as_list(g.get("also_kinds")):
            check_enum(where, "also_kinds item", kind, GAP_KINDS)
        check_ref(where, g.get("decision"), decisions, "decision")
        for check in as_list(g.get("check")) + as_list(g.get("checks")):
            if str(check) not in CHECK_NAMES:
                warnings.append(f"{where}: check '{check}' is not a check number 1-9")
        common = g.get("common")
        if common is not None and not (isinstance(common, int) and not isinstance(common, bool) and 1 <= common <= COMMON_GAPS):
            warnings.append(f"{where}: common '{common}' is not a number 1-{COMMON_GAPS} from the starter list")
        if g.get("status") == "deliberate" and not g.get("decision") and g["id"] not in decided_gaps:
            warnings.append(f"{where}: deliberate with no decision (record the user's answer in decisions and name it)")
        if g.get("status") == "fixed" and not g.get("fixed_evidence"):
            warnings.append(f"{where}: fixed with no fixed_evidence (cite where it is now done)")
        if g.get("status") == "merged":
            into = g.get("merged_into")
            if not is_id(into) or into not in gaps or into == g["id"]:
                errors.append(f"{where}: merged needs merged_into naming the other gap that now holds it")
            elif gaps[into].get("status") == "merged":
                errors.append(f"{where}: merged_into {into} is itself merged; name the gap that holds it now")
        elif g.get("merged_into") is not None:
            warnings.append(f"{where}: merged_into is set but status is not merged")
    numbered = defaultdict(set)
    for gid in gaps:
        m = re.fullmatch(r"(\D*?)(\d+)", str(gid))
        if m:
            numbered[m.group(1)].add(int(m.group(2)))
    for prefix, nums in numbered.items():
        width = min(len(str(gid)) - len(prefix) for gid in gaps if re.fullmatch(re.escape(prefix) + r"\d+", str(gid)))
        holes = [n for n in range(min(nums), max(nums)) if n not in nums]
        if holes:
            shown = ", ".join(f"{prefix}{n:0{width}d}" for n in holes[:10]) + (" ..." if len(holes) > 10 else "")
            warnings.append(f"gap IDs skip {shown}: keep a gap merged into another as status merged with merged_into, "
                            "never delete it (IDs stay stable)")

    for d in records(data, "decisions"):
        where = f"decision {d['id']}"
        for g in as_list(d.get("gaps")):
            check_ref(where, g, gaps, "gap")
        if not d.get("answer"):
            errors.append(f"{where}: missing answer")
        if d.get("date") is not None and not is_date(d.get("date")):
            warnings.append(f"{where}: date '{d.get('date')}' is not a date in YYYY-MM-DD form")

    for p in pieces.values():
        for a in as_list(p.get("actions")):
            check_ref(f"plan piece {p['id']}", a, actions, "action")
        for n, w in enumerate(as_list(p.get("extra_work"))):
            if not isinstance(w, dict) or not w.get("what"):
                errors.append(f"plan piece {p['id']} extra_work[{n}]: needs what")
            else:
                if w.get("traced_to"):
                    check_ref(f"plan piece {p['id']} extra_work[{n}]", w["traced_to"], actions, "action")
                check_ref(f"plan piece {p['id']} extra_work[{n}]", w.get("gap"), gaps, "gap")

    rep = data.get("report")
    if rep is not None:
        if not isinstance(rep, dict):
            errors.append("report must be an object")
        else:
            cr = rep.get("checks_run")
            if cr is not None and not isinstance(cr, dict):
                errors.append('report.checks_run must be an object keyed by check number or checker name')
            elif cr:
                credited = set()
                child_ids = set()
                for k, v in cr.items():
                    if k not in CHECK_NAMES and k not in CHECKERS:
                        warnings.append(f"report.checks_run: '{k}' is not a check number 1-9 or checker name")
                    elif not isinstance(v, dict) or v.get("ran") not in ("yes", "no", "n/a"):
                        errors.append(f'report.checks_run.{k}: needs ran: "yes", "no" or "n/a"')
                    else:
                        where = f"report.checks_run.{k}"
                        if v.get("ran") == "no" and not v.get("note"):
                            warnings.append(f"{where}: a check that did not run needs a note saying why")
                        if k in CHECKERS:
                            check_enum(where, "mode", v.get("mode"), CHECKER_MODES, required=False)
                            if v.get("mode") == "subagents":
                                child_id = v.get("child_id")
                                if not is_id(child_id) or child_id.strip() in child_ids:
                                    errors.append(f"{where}: subagents mode needs a distinct, non-empty child_id")
                                else:
                                    child_ids.add(child_id.strip())
                                if v.get("returned_by") != k:
                                    errors.append(f"{where}: subagents mode needs returned_by to match the checker name '{k}'")
                            added = v.get("gaps_added", [])
                            if not isinstance(added, list) or (added and v["ran"] != "yes"):
                                errors.append(f"{where}: gaps_added must be a list, empty if the checker did not run")
                                continue
                            for gid in added:
                                check_ref(where, gid, gaps, "gap")
                                if not is_id(gid) or gid in credited:
                                    errors.append(f"{where}: each gap added must be a non-empty ID credited once")
                                else:
                                    credited.add(gid)
            if rep.get("not_checked") is not None and not isinstance(rep.get("not_checked"), list):
                errors.append("report.not_checked must be a list")

    return errors, warnings


# ---------------------------------------------------------------- count

def open_gaps(data):
    return [g for g in records(data, "gaps") if g.get("status", "open") == "open"]


def live_refs(gaps, field, kind=None):
    """IDs in `field` of gaps that are not fixed, optionally of one kind only."""
    out = set()
    for g in gaps.values():
        if not is_fixed(g) and (kind is None or g.get("kind") == kind or kind in ids(g.get("also_kinds"))):
            out.update(ids(g.get(field)))
    return out


def action_coverage(actions, gaps):
    """(actions a non-fixed gap covers, actions any gap names at all)."""
    live, named = set(), set()
    for g in gaps.values():
        for aid in ids(g.get("actions")):
            named.add(aid)
            if not is_fixed(g):
                live.add(aid)
    for a in actions.values():
        for gid in ids(a.get("gaps")):
            if gid in gaps:
                named.add(a["id"])
                if not is_fixed(gaps[gid]):
                    live.add(a["id"])
    return live, named


def duplicate_gap_leads(data, actions):
    """Suggest merges for live findings that share an action or repeat a fix on a thing."""
    gaps = {g["id"]: g for g in records(data, "gaps") if g.get("status", "open") in ("open", "accepted")}
    by_action = defaultdict(set)
    by_fix = defaultdict(set)
    action_gaps = defaultdict(set)
    for a in actions.values():
        for gid in ids(a.get("gaps")):
            action_gaps[gid].add(a["id"])
    for gid, gap in gaps.items():
        affected = set(ids(gap.get("actions"))) | action_gaps[gid]
        things = set(ids(gap.get("things")))
        for aid in affected:
            by_action[aid].add(gid)
            thing = actions.get(aid, {}).get("thing")
            if thing:
                things.add(thing)
        fix = " ".join(str(gap["fix"]).casefold().split())
        for thing in things:
            by_fix[(thing, fix)].add(gid)

    seen, out = set(), []
    for buckets, reason in ((by_action, "the same action"), (by_fix, "the same thing and fix")):
        for group in buckets.values():
            for left, right in combinations(sorted(group, key=lambda gid: (id_key(gid), gid)), 2):
                pair = (left, right)
                if pair in seen or right in ids(gaps[left].get("distinct_from")) or left in ids(gaps[right].get("distinct_from")):
                    continue
                seen.add(pair)
                out.append(("duplicate-gap", f"{left} and {right} cover {reason}: merge them if one fix closes both, "
                                             "or record distinct_from if each needs a different fix"))
    return sorted(out)


def grouped_question_leads(data, actions):
    """A question gap whose actions are all held by open ranked gaps only repeats them."""
    live = [g for g in records(data, "gaps") if g.get("status", "open") == "open"]
    held = defaultdict(set)
    for a in actions.values():
        for gid in ids(a.get("gaps")):
            held[gid].add(a["id"])
    for g in live:
        held[g["id"]].update(ids(g.get("actions")))
    out = []
    for q in live:
        if q.get("severity") != "question" or q.get("kind") in QUESTION_KINDS or not held[q["id"]]:
            continue
        others = {g["id"] for g in live if g["id"] != q["id"] and g.get("severity") != "question"
                  and held[q["id"]] & held[g["id"]]}
        if not others or not held[q["id"]] <= set().union(*(held[o] for o in others)):
            continue
        if others <= set(ids(q.get("distinct_from"))):
            continue
        names = ", ".join(sorted(others, key=id_key))
        out.append(("duplicate-question", f"{q['id']} only asks about actions open gaps {names} already hold: "
                                          f"set {q['id']} to merged (merged_into the most blocking one) and put its "
                                          "question and recommend on that gap, or record distinct_from if it asks something else"))
    return sorted(out)


def leads(data):
    """Places the file shows likely omissions, questions or duplicate findings."""
    out = []
    things = index(data.get("things"))
    screens = index(data.get("screens"))
    actions = index(data.get("actions"))
    gaps = index(data.get("gaps"))
    pieces = records(data, "plan_pieces")
    covered, named = action_coverage(actions, gaps)

    for a in actions.values():
        aid, status = a["id"], a.get("status")
        what = f"{aid} ({a.get('thing')} / {a.get('action')})"
        if a.get("needed") == "yes" and status in ("missing", "partial") and aid not in covered:
            if aid in named:
                out.append(("missing-action", f"action {what} is still {status} but its gaps are marked fixed or merged"))
            else:
                out.append(("missing-action", f"action {what} is {status} with no gap"))
        if a.get("needed") == "yes" and status == "unknown" and aid not in covered:
            out.append(("not-given", f"action {what} is needed but unknown: record a not-given gap saying what would settle it"))
        if (a.get("needed") == "undecided" and a.get("action") in CORE_JOBS
                and a.get("thing") in things and asked(things[a.get("thing")])):
            # A core job of an asked-for thing starts as needed: yes; a question gap does not clear it.
            out.append(("core-job", f"action {what} is a core job left undecided: "
                                    "set needed: yes, or no with a reason"))
        elif a.get("needed") == "undecided" and aid not in covered:
            out.append(("ask", f"action {what} is undecided: ask the user"))

    # Core jobs: every thing the brief asks for needs a row for each one.
    rows = set()
    for a in actions.values():
        rows.add((a.get("thing"), a.get("action")))
        if a.get("action") == "link" and is_id(a.get("target")):
            rows.add(("link", a.get("thing"), a.get("target")))
            rows.add(("link", a.get("target"), a.get("thing")))
    for t in things.values():
        if not asked(t):
            continue
        lost = [job for job in CORE_JOBS if (t["id"], job) not in rows]
        if lost:
            out.append(("core-job", f"thing {t['id']} has no action row for {', '.join(lost)}: add them "
                                    "(needed: yes, or needed: no with a reason)"))
    for c in records(data, "connections"):
        if ("link", c.get("from"), c.get("to")) not in rows:
            out.append(("core-job", f"connection {c['id']} ({c.get('from')} - {c.get('to')}) has no link action "
                                    "(an action link with target set): add one"))

    out += chain_leads(actions, covered)

    no_way_in = live_refs(gaps, "screens", "no-way-in-screen")
    dead_end = live_refs(gaps, "screens", "dead-end")
    reached = reachable_screens(screens)
    for s in screens.values():
        if s["id"] not in reached and s["id"] not in no_way_in:
            if not s.get("entry") and not as_list(s.get("reached_from")) and not any(
                    s["id"] in ids(o.get("leads_to")) for o in screens.values()):
                text = f"screen {s['id']} has nothing leading to it (set entry: true if it is a start screen)"
            else:
                text = f"screen {s['id']} cannot be reached from any entry screen (only from screens that are themselves unreachable)"
            out.append(("no-way-in-screen", text))
        if not s.get("end") and not as_list(s.get("leads_to")) and s["id"] not in dead_end:
            out.append(("dead-end", f"screen {s['id']} leads nowhere (set end: true if that is intended)"))

    for c in records(data, "connections"):
        where = f"connection {c['id']} ({c.get('from')} - {c.get('to')})"
        missing = [p for p in LINK_PARTS if c.get(p) in ("missing", "partial")]
        unset = [p for p in LINK_PARTS if c.get(p) in (None, "", "unknown")]
        link_gaps = [gaps[g] for g in ids(c.get("gaps")) if g in gaps]
        live = [g for g in link_gaps if not is_fixed(g)]
        if missing and link_gaps and not live:
            out.append(("one-sided-link", f"{where}: {', '.join(missing)} still not done but its gaps are marked fixed or merged"))
        elif missing and not link_gaps:
            out.append(("one-sided-link", f"{where}: {', '.join(missing)} not covered by a gap"))
        if unset and not live:
            out.append(("link-part", f"{where}: {', '.join(unset)} not checked or unknown: check it, or record a not-given gap"))

    field_gaps = live_refs(gaps, "fields")
    for t in things.values():
        if data.get("stage") in DETAIL_STAGES and asked(t) and t.get("fields") is None:
            out.append(("hidden-detail", f"thing {t['id']} has no fields list: record its stored details "
                                         "(an empty list says it stores none)"))
        for fd in as_list(t.get("fields")):
            if not isinstance(fd, dict) or not is_id(fd.get("name")):
                continue
            ref = field_ref(t["id"], fd)
            if ref in field_gaps or any(g in gaps and not is_fixed(gaps[g]) for g in ids(fd.get("gaps"))):
                continue
            bad = []
            if fd.get("shown") not in ("present", "not-needed"):
                bad.append(f"shown: {fd.get('shown') or 'not set'}")
            if not fd.get("system_set") and fd.get("changeable") not in ("present", "not-needed"):
                bad.append(f"changeable: {fd.get('changeable') or 'not set'}")
            if bad:
                out.append(("hidden-detail", f"field {ref} ({'; '.join(bad)}) has no gap"))

    unasked_things = live_refs(gaps, "things", "unasked")
    unasked_screens = live_refs(gaps, "screens", "unasked")
    design_gaps = (live_refs(gaps, "screens", "missing-screen") | live_refs(gaps, "screens", "split-plan-missing"))
    mockups_marked = any("in_mockups" in s for s in screens.values())
    for t in things.values():
        if t.get("asked_for") in ("no", "unclear") and t["id"] not in unasked_things:
            out.append(("unasked", f"thing {t['id']} was not clearly asked for: raise as a question"))
    for s in screens.values():
        in_plan = pieces and ids(s.get("plan_piece"))
        lacks_mockup = in_plan and s.get("in_mockups") is False
        if lacks_mockup and s.get("asked_for") == "yes" and s["id"] not in design_gaps:
            out.append(("missing-screen", f"screen {s['id']} was requested and is in the plan but has no mockup"))
        if in_plan and mockups_marked and s.get("in_mockups") not in (True, False):
            out.append(("mockup-coverage", f"screen {s['id']} is built by a plan piece but in_mockups is not set"))
        if s["id"] in unasked_screens:
            continue
        if s.get("asked_for") in ("no", "unclear"):
            out.append(("unasked", f"screen {s['id']} was not clearly asked for: raise as a question"))
        elif s.get("in_menu") and s.get("menu_asked_for") in ("no", "unclear"):
            out.append(("unasked", f"screen {s['id']} has a menu entry nobody clearly asked for: raise as a question"))
        elif s.get("in_menu") and s.get("menu_asked_for") in (None, ""):
            out.append(("unasked", f"screen {s['id']} has a menu entry with menu_asked_for not set: judge it"))
        elif lacks_mockup and s.get("asked_for") != "yes":
            out.append(("unasked", f"screen {s['id']} is built by {', '.join(ids(s.get('plan_piece')))} but is not in the mockups: judge scope first"))

    for f in records(data, "flows"):
        for st in steps_of(f):
            if (st.get("status") in ("present", "partial") and SAVE_OR_DELETE.match(str(st.get("label", "")))
                    and len(set(ids(st.get("next")))) < 2 and not st.get("branch_reason")):
                out.append(("flow-branch", f"flow {f['id']} step {st['id']} has no alternate outcome: "
                                           "draw its branches or give a branch_reason"))
            if st.get("status") != "missing":
                continue
            gid = st.get("gap")
            if not gid:
                out.append(("missing-step", f"flow {f['id']} step {st['id']} ('{st.get('label')}') is missing with no gap id"))
            elif gid in gaps and is_fixed(gaps[gid]):
                out.append(("missing-step", f"flow {f['id']} step {st['id']} ('{st.get('label')}') is still missing but its gap {gid} is marked fixed"))

    if pieces:
        out += split_plan_leads(screens, actions, gaps, pieces)
    out += duplicate_gap_leads(data, actions)
    out += grouped_question_leads(data, actions)
    return out


def reachable_screens(screens):
    """Screens reached by walking from the entry screens along leads_to and reached_from."""
    nxt = {sid: set() for sid in screens}
    for s in screens.values():
        for t in ids(s.get("leads_to")):
            if t in nxt:
                nxt[s["id"]].add(t)
        for f in ids(s.get("reached_from")):
            if f in nxt:
                nxt[f].add(s["id"])
    seen = {sid for sid, s in screens.items() if s.get("entry")}
    todo = list(seen)
    while todo:
        for t in nxt[todo.pop()]:
            if t not in seen:
                seen.add(t)
                todo.append(t)
    return seen


def chain_leads(actions, covered):
    """Prerequisite chains: a present or partial action that needs something missing.

    One search from every present or partial action at once, so it stays fast on a
    large, busy `requires` web. Each missing link with no gap is reported once, with
    the shortest chain that reaches it. The link furthest back (nothing it needs is
    a reported missing link) is the real cause, so it is listed first and marked.
    """
    parent, order = {}, []
    todo = []
    for a in actions.values():
        if a.get("status") in ("present", "partial"):
            parent[a["id"]] = None
            todo.append(a["id"])
    head = 0
    while head < len(todo):
        cur = todo[head]
        head += 1
        for r in ids(actions.get(cur, {}).get("requires")):
            if r in actions and r not in parent:
                parent[r] = cur
                todo.append(r)
                order.append(r)
    bad = [r for r in order if actions[r].get("status") == "missing" and r not in covered]
    if not bad:
        return []
    # A missing link is not furthest back when anything it needs, directly or
    # further back through `requires`, is also a reported missing link.
    bad_set, has_bad_below = set(bad), set()
    for r in bad:
        seen, todo = {r}, [r]
        while todo:
            for q in ids(actions[todo.pop()].get("requires")):
                if q in actions and q not in seen:
                    if q in bad_set:
                        has_bad_below.add(r)
                        todo = []
                        break
                    seen.add(q)
                    todo.append(q)

    def chain(r):
        path = [r]
        while parent[path[-1]] is not None:
            path.append(parent[path[-1]])
        return " -> ".join(reversed(path))

    out = []
    for r in sorted(bad, key=lambda x: x in has_bad_below):
        mark = "" if r in has_bad_below else " (furthest back: fix this first)"
        out.append(("no-way-in", f"chain {chain(r)}: {r} is missing{mark}"))
    return out


def split_plan_leads(screens, actions, gaps, pieces):
    out = []
    order = {p["id"]: n for n, p in enumerate(pieces)}  # pieces are listed in build order
    placed = set()
    for p in pieces:
        placed.update(ids(p.get("actions")))
    in_plan_gap = live_refs(gaps, "actions", "split-plan-missing")
    for a in actions.values():
        # Only built: true (the plan says it already exists in the running app)
        # lets a needed action stay out of every piece.
        if (a.get("needed") == "yes" and not a.get("built") and a["id"] not in placed
                and not ids(a.get("plan_piece")) and a["id"] not in in_plan_gap):
            out.append(("split-plan-missing", f"action {a['id']} ({a.get('thing')} / {a.get('action')}) is needed but in no plan piece"))

    screen_gaps = live_refs(gaps, "screens")
    for s in screens.values():
        if s.get("in_mockups") is True and not ids(s.get("plan_piece")) and s["id"] not in screen_gaps:
            out.append(("split-plan-missing", f"screen {s['id']} is in the mockups but no plan piece builds it"))

    for p in pieces:
        for n, w in enumerate(as_list(p.get("extra_work"))):
            if not isinstance(w, dict) or w.get("traced_to") or w.get("in_brief"):
                continue
            g = gaps.get(w.get("gap")) if isinstance(w.get("gap"), str) else None
            if g and not is_fixed(g):
                continue
            out.append(("split-plan-extra", f"plan piece {p['id']} extra_work[{n}]: '{w.get('what')}' traces to no action and is not in the brief (set its gap)"))

    # Build order: an action cannot be finished before the actions it requires.
    earliest = {}
    for p in pieces:
        for aid in ids(p.get("actions")):
            earliest.setdefault(aid, p["id"])
    for a in actions.values():
        for pid in ids(a.get("plan_piece")):
            if pid in order and (a["id"] not in earliest or order[pid] < order[earliest[a["id"]]]):
                earliest[a["id"]] = pid
    order_gap = live_refs(gaps, "actions", "no-way-in")
    for a in actions.values():
        mine = earliest.get(a["id"])
        if mine is None or a["id"] in order_gap:
            continue
        for r in ids(a.get("requires")):
            theirs = earliest.get(r)
            if theirs is not None and order[theirs] > order[mine] and r not in order_gap:
                out.append(("no-way-in", f"action {a['id']} in piece {mine} requires {r}, built only in later piece {theirs}"))
    return out


def by_severity(counter):
    """Severity counts in SEVERITY order (blocker first), dropping zeros."""
    ordered = OrderedDict((k, counter[k]) for k in SEVERITY if counter.get(k))
    for k, v in counter.items():
        if k not in ordered and v:
            ordered[k] = v
    return ordered


def severity_text(counter):
    return ", ".join(f"{k} {v}" for k, v in by_severity(counter).items()) or "none"


def gap_order(g):
    """Severity, then rank, then ID (numbers compared as numbers)."""
    return (SEVERITY.index(g["severity"]) if g.get("severity") in SEVERITY else len(SEVERITY),
            g.get("rank") if isinstance(g.get("rank"), (int, float)) and not isinstance(g.get("rank"), bool) else float("inf"),
            id_key(g.get("id")))


def gap_checks(g):
    """Checks credited for one gap, with the old single-check override still supported."""
    primary = str(g.get("check"))
    if primary not in CHECK_NAMES:
        primary = KIND_CHECK.get(g.get("kind"), "other")
    checks = {primary}
    checks.update(str(n) for n in as_list(g.get("checks")) if str(n) in CHECK_NAMES)
    checks.update(KIND_CHECK[kind] for kind in ids(g.get("also_kinds")) if kind in KIND_CHECK)
    if g.get("common") is not None:
        checks.add("9")
    return checks


def summary(data):
    actions = records(data, "actions")
    gaps = records(data, "gaps")
    og = open_gaps(data)
    flows = []
    for f in records(data, "flows"):
        steps = steps_of(f)
        flows.append({
            "id": f.get("id"), "user": f.get("user"), "title": f.get("title"),
            "steps": len(steps),
            "missing_steps": sum(1 for s in steps if s.get("status") == "missing"),
            "partial_steps": sum(1 for s in steps if s.get("status") == "partial"),
        })
    per_user = OrderedDict()
    for u in records(data, "users"):
        mine = [a for a in actions if u["id"] in ids(a.get("users")) and a.get("needed") == "yes"]
        per_user[u["id"]] = {
            "needed": len(mine),
            "present": sum(1 for a in mine if a.get("status") == "present"),
            "missing": sum(1 for a in mine if a.get("status") == "missing"),
            "partial": sum(1 for a in mine if a.get("status") == "partial"),
            "unknown": sum(1 for a in mine if a.get("status") == "unknown"),
        }
    ranked = sorted(og, key=gap_order)
    accepted = sorted((g for g in gaps if g.get("status") == "accepted"), key=gap_order)
    fields = [fd for t in records(data, "things") for fd in as_list(t.get("fields")) if isinstance(fd, dict)]
    by_check = Counter(check for g in og for check in gap_checks(g))
    return {
        "app": data.get("app"),
        "stage": data.get("stage"),
        "users": len(as_list(data.get("users"))),
        "things": len(as_list(data.get("things"))),
        "connections": len(as_list(data.get("connections"))),
        "screens": len(as_list(data.get("screens"))),
        "actions": {
            "total": len(actions),
            "needed": Counter(a.get("needed") for a in actions),
            "status_of_needed": Counter(a.get("status") for a in actions if a.get("needed") == "yes"),
        },
        "per_user": per_user,
        "gaps": {
            "total": len(gaps),
            "open": len(og),
            "by_severity": by_severity(Counter(g.get("severity") for g in og)),
            "by_kind": Counter(g.get("kind") for g in og),
            "by_confidence": Counter(g.get("confidence") for g in og),
            "closed": Counter(g.get("status") for g in gaps if g.get("status", "open") != "open"),
        },
        "ranked_open_gaps": [[g.get("id"), g.get("severity"), g.get("title")] for g in ranked],
        "accepted_gaps": [[g.get("id"), g.get("severity"), g.get("title")] for g in accepted],
        "open_by_check": OrderedDict((k, by_check.get(k, 0)) for k in list(CHECK_NAMES) + ["other"]),
        "fields": {
            "total": len(fields),
            "shown": sum(1 for fd in fields if fd.get("shown") == "present"),
            "changeable": sum(1 for fd in fields if fd.get("changeable") == "present" or fd.get("system_set")),
            "both": sum(1 for fd in fields if fd.get("shown") == "present"
                        and (fd.get("changeable") == "present" or fd.get("system_set"))),
        },
        "flows": flows,
        "flow_steps_total": sum(f["steps"] for f in flows),
        "flow_steps_missing": sum(f["missing_steps"] for f in flows),
        "leads": [[k, text] for k, text in leads(data)],
    }


def print_summary(s):
    def fmt(counter):
        return ", ".join(f"{k} {v}" for k, v in sorted(counter.items(), key=lambda kv: str(kv[0]))) or "none"

    print(f"App: {s['app']}   stage: {s['stage'] or 'not set'}")
    print(f"Users {s['users']} · things {s['things']} · connections {s['connections']} · screens {s['screens']}")
    a = s["actions"]
    print(f"Actions {a['total']} (needed: {fmt(a['needed'])})")
    print(f"  status of needed actions: {fmt(a['status_of_needed'])}")
    for user, c in s["per_user"].items():
        print(f"  {user}: {c['present']} of {c['needed']} needed actions present, {c['missing']} missing, {c['partial']} partial, {c['unknown']} unknown")
    g = s["gaps"]
    print(f"Gaps {g['total']} ({g['open']} open)")
    print(f"  open by severity: {severity_text(g['by_severity'])}")
    print(f"  open by kind: {fmt(g['by_kind'])}")
    print(f"  open by confidence: {fmt(g['by_confidence'])}")
    if g["closed"]:
        print(f"  closed: {fmt(g['closed'])}")
    if s["accepted_gaps"]:
        print(f"  accepted (in the plan, not built yet): {len(s['accepted_gaps'])}")
    print("  open by check: " + (", ".join(f"{k} {v}" for k, v in s["open_by_check"].items() if v) or "none"))
    fs = s["fields"]
    if not fs["total"]:
        print("Stored details: none recorded")
    else:
        print(f"Stored details {fs['total']}: {fs['both']} shown and changeable, {fs['shown']} shown, {fs['changeable']} changeable or system-set")
    print(f"Flows {len(s['flows'])}: {s['flow_steps_total']} steps, {s['flow_steps_missing']} missing")
    for f in s["flows"]:
        flag = f"  (over {MAX_FLOW_STEPS} steps: split it)" if f["steps"] > MAX_FLOW_STEPS else ""
        print(f"  {f['id']} [{f['user']}] {f['title']}: {f['steps']} steps, {f['missing_steps']} missing, {f['partial_steps']} partial{flag}")
    print("Open gaps, most blocking first:")
    for gid, sev, title in s["ranked_open_gaps"]:
        print(f"  {gid} [{sev}] {title}")
    print(f"Leads to check ({len(s['leads'])}): likely omissions, questions or duplicate findings")
    for kind, text in s["leads"]:
        print(f"  [{kind}] {text}")


# ---------------------------------------------------------------- render

def node_id(*parts):
    raw = "_".join(str(p) for p in parts)
    return re.sub(r"[^A-Za-z0-9_]", "_", raw)


def unique_node_ids(prefix, raw_ids, taken=()):
    """Map each raw id to a Mermaid node id. Ids that clean up to the same
    node id (such as "a-b" and "a_b") get a number added, so boxes never merge."""
    used, out = set(taken), {}
    for rid in raw_ids:
        base = node_id(prefix, rid)
        cand, n = base, 2
        while cand in used:
            cand, n = f"{base}_{n}", n + 1
        used.add(cand)
        out[rid] = cand
    return out


# Mermaid entity codes. "#" goes first so the codes added after it stay intact.
LABEL_CODES = [("#", "#35;"), ("&", "#amp;"), ('"', "#quot;"), ("<", "#lt;"), (">", "#gt;"), ("`", "#96;")]


def label(text):
    text = str(text or "").replace("\n", " ")
    for raw, code in LABEL_CODES:
        text = text.replace(raw, code)
    return f'"{text}"'


CLASSDEFS = [
    "classDef missing fill:#fdecea,stroke:#c0392b,stroke-width:2px,stroke-dasharray:6 4,color:#7b1d12",
    "classDef partial fill:#fff4e0,stroke:#c77800,stroke-width:2px,stroke-dasharray:3 3,color:#5c3a00",
    "classDef question fill:#eef3fb,stroke:#3b6fb6,stroke-dasharray:2 3,color:#1d3a66",
    "classDef startend fill:#f2f2f2,stroke:#777,color:#333",
]
RED_LINK = "stroke:#c0392b,stroke-width:2px,stroke-dasharray:5 4"
AMBER_LINK = "stroke:#c77800,stroke-width:2px,stroke-dasharray:3 3"


def map_diagram(data, clicks):
    lines = ["flowchart LR"] + ["  " + c for c in CLASSDEFS]
    gaps = index(data.get("gaps"))
    things = records(data, "things")
    nodes = unique_node_ids("t", [t["id"] for t in things])
    for t in things:
        nid = nodes[t["id"]]
        lines.append(f"  {nid}[{label(t.get('name', t['id']))}]")
        if t.get("asked_for") in ("no", "unclear"):
            lines.append(f"  class {nid} question")
            gid = first_gap_of_kind(gaps, "unasked", thing=t["id"])
            clicks[nid] = {"gap": gid, "label": f"{t.get('name')} (not clearly asked for)"}
            lines.append(f"  click {nid} showGap")
    link_no = 0
    styles = []
    for c in records(data, "connections"):
        a = nodes.get(c.get("from")) or node_id("t", c.get("from"))
        b = nodes.get(c.get("to")) or node_id("t", c.get("to"))
        missing = [p for p in LINK_PARTS if c.get(p) == "missing"]
        partial = [p for p in LINK_PARTS if c.get(p) == "partial"]
        text = str(c.get("label") or "")
        if missing or partial:
            parts = ", ".join(PART_WORDS[p] for p in missing + partial)
            lines.append(f"  {a} -. {label((text + ' · ' if text else '') + 'missing: ' + parts)} .-> {b}")
            styles.append(f"  linkStyle {link_no} {RED_LINK if missing else AMBER_LINK}")
        else:
            lines.append(f"  {a} -- {label(text or 'linked')} --> {b}")
        link_no += 1
    return "\n".join(lines + styles)


PART_WORDS = {"make": "make or change it", "see_from_a": "see it from the first side",
              "see_from_b": "see it from the other side", "undo": "remove or undo it"}


def first_gap_of_kind(gaps, kind, thing=None):
    for g in gaps.values():
        if g.get("kind") == kind and (thing is None or thing in ids(g.get("things"))):
            return g["id"]
    return None


def flow_diagram(fn, flow, clicks):
    lines = ["flowchart TD"] + ["  " + c for c in CLASSDEFS]
    steps = steps_of(flow)
    by_id = {s["id"]: s for s in steps}
    start = node_id("f", fn, "start")
    nodes = unique_node_ids(f"f_{fn}", [s["id"] for s in steps], taken={start})
    lines.append(f"  {start}([{label(str(flow.get('user') or '') + ': ' + str(flow.get('title') or ''))}])")
    lines.append(f"  class {start} startend")
    for s in steps:
        nid = nodes[s["id"]]
        text = str(s.get("label") or s["id"])
        if s.get("status") == "missing":
            while MISSING_PREFIX.match(text):
                text = MISSING_PREFIX.sub("", text, count=1)
            text = "MISSING: " + text
        lines.append(f"  {nid}[{label(text)}]")
        if s.get("status") in ("missing", "partial"):
            lines.append(f"  class {nid} {s['status']}")
            clicks[nid] = {"gap": s.get("gap"), "label": s.get("label"), "note": s.get("note")}
            lines.append(f"  click {nid} showGap")
    edges = []
    if steps:
        edges.append((start, steps[0], None))
    for i, s in enumerate(steps):
        nxt = ids(s.get("next"))
        if not nxt and "next" not in s and i + 1 < len(steps):
            nxt = [steps[i + 1]["id"]]
        names = s.get("next_labels") if isinstance(s.get("next_labels"), dict) else {}
        for target in nxt:
            if target in by_id:
                edges.append((nodes[s["id"]], by_id[target], names.get(target)))
    styles = []
    for n, (src, target, text) in enumerate(edges):
        dst = nodes[target["id"]]
        if target.get("status") == "missing":
            lines.append(f"  {src} -. {label(text or 'missing')} .-> {dst}")
            styles.append(f"  linkStyle {n} {RED_LINK}")
        elif text:
            lines.append(f"  {src} -- {label(text)} --> {dst}")
        else:
            lines.append(f"  {src} --> {dst}")
    return "\n".join(lines + styles)


def build_diagrams(data):
    clicks = {}
    diagrams = [{"id": "map", "title": "Things and connections", "user": None,
                 "code": map_diagram(data, clicks)}]
    for fn, f in enumerate(records(data, "flows")):
        diagrams.append({"id": node_id("flow", f["id"]), "title": f.get("title") or f["id"],
                         "user": f.get("user"), "code": flow_diagram(fn, f, clicks)})
    return diagrams, clicks


GRID_MARKS = {"present": "✓", "partial": "◐", "missing": "✗", "unknown": "?", "not-needed": "–"}
GRID_NAMES = {"present": "Present", "partial": "Partial", "missing": "Missing",
              "unknown": "Unknown", "not-needed": "Not needed", "unchecked": "Unchecked"}


def grid_data(data):
    """Select the same user, thing and action cells for both output formats."""
    things = records(data, "things")
    hits = defaultdict(list)
    verbs = {}
    for a in records(data, "actions"):
        verb = a["action"]
        verbs[verb] = None
        for uid in set(ids(a.get("users"))):
            hits[uid, a["thing"], verb].append(a)

    def cell(rows):
        if len(rows) > 1 and all(is_id(a.get("target")) for a in rows):
            return [(a, a["target"]) for a in sorted(rows, key=grid_worst)]
        return [(min(rows, key=grid_worst), None)] if rows else []

    users = [(u.get("name", u["id"]),
              [(t.get("name", t["id"]), [cell(hits.get((u["id"], t["id"], v), [])) for v in verbs]) for t in things])
             for u in records(data, "users")]
    return list(verbs), users


def grid_status(action):
    return "not-needed" if action.get("needed") == "no" else action.get("status", "unknown")


def grid_markdown(data):
    verbs, users = grid_data(data)

    def mark(a, target):
        symbol = GRID_MARKS.get(grid_status(a), "?")
        ask = " (ask)" if a.get("needed") == "undecided" else ""
        return f"{symbol}{ask} {target}" if target else f"{symbol}{ask}"

    out = []
    for user, rows in users:
        out.extend([f"### {user}\n", "| Thing | " + " | ".join(verbs) + " |", "|---|" + "---|" * len(verbs)])
        for thing, cells in rows:
            out.append(f"| {thing} | " + " | ".join(", ".join(mark(a, target) for a, target in cell) for cell in cells) + " |")
        out.append("")
    out.append("Key: ✓ present · ◐ partial · ✗ missing · ? unknown · – not needed · (ask) undecided, ask the user. "
               "A cell with several rows shows the worst; link cells list each target. "
               "Blank: no action row for this user (count lists missing core jobs as leads).")
    return "\n".join(out)


def grid_html(data):
    verbs, users = grid_data(data)
    things = index(data.get("things"))
    unchecked = '<span class="grid-mark unchecked">Unchecked</span>'

    def mark(a, target):
        status = grid_status(a)
        ask = " (ask)" if a.get("needed") == "undecided" else ""
        name = things.get(target, {}).get("name", target) if target else ""
        icon = GRID_MARKS[status]
        return (f'<span class="grid-mark {status}"><span aria-hidden="true">{icon}</span> '
                f'{GRID_NAMES[status]}{ask}</span>' + (f' {html.escape(str(name))}' if name else ""))

    out = []
    for user, rows in users:
        out.append(f'<div class="table-scroll" tabindex="0" role="region" aria-label="{html.escape(str(user))} action grid"><table>')
        out.append(f'<caption>{html.escape(str(user))}</caption><thead><tr><th scope="col">Thing</th>')
        out.extend(f'<th scope="col">{html.escape(verb)}</th>' for verb in verbs)
        out.append("</tr></thead><tbody>")
        for thing, cells in rows:
            out.append(f'<tr><th scope="row">{html.escape(str(thing))}</th>')
            for cell in cells:
                content = "<br>".join(mark(a, target) for a, target in cell)
                out.append(f'<td>{content or unchecked}</td>')
            out.append("</tr>")
        out.append("</tbody></table></div>")
    return "\n".join(out) or '<p class="empty">No user roles to show.</p>'


GRID_ORDER = ["missing", "partial", "unknown", "present", "not-needed"]


def grid_worst(a):
    """Sort key for a grid cell: the worst status first, so a cell never hides a gap."""
    if a.get("needed") == "no":
        return len(GRID_ORDER)
    st = a.get("status")
    return GRID_ORDER.index(st) if st in GRID_ORDER else 2


def render_markdown(data, diagrams, s):
    parts = [f"# User flows: {data.get('app')}", "",
             f"Generated by user-flow-check from the saved action list. Stage: {data.get('stage') or 'not set'}.", "",
             f"Open gaps: {s['gaps']['open']} ({severity_text(s['gaps']['by_severity'])}). "
             f"Flow steps: {s['flow_steps_total']}, of which {s['flow_steps_missing']} missing.", "",
             "Red dashed boxes and dotted red arrows are missing steps. Amber is partial. Blue dashed is a thing nobody clearly asked for.", "",
             "## Grid of things and actions", "", grid_markdown(data), ""]
    for d in diagrams:
        who = f" ({d['user']})" if d["user"] else ""
        parts += [f"## {d['title']}{who}", "", "```mermaid", d["code"], "```", ""]
    return "\n".join(parts)


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>User flows: __TITLE__</title>
<style>
  :root { --ink:#1f2328; --muted:#5b636d; --line:#d8dde3; --red:#c0392b; --bg:#fafbfc; }
  * { box-sizing: border-box; }
  body { margin:0; font:15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color:var(--ink); background:var(--bg); }
  header { padding:20px 28px 12px; border-bottom:1px solid var(--line); background:#fff; }
  h1 { font-size:22px; margin:0 0 4px; }
  .sub { color:var(--muted); margin:0; }
  .tabs { display:flex; gap:4px; padding:0 20px; background:#fff; border-bottom:1px solid var(--line); }
  .tabs button { padding:10px 16px; color:var(--muted); background:none; border:0; border-bottom:3px solid transparent; font:inherit; cursor:pointer; }
  .tabs button[aria-selected="true"] { color:var(--ink); border-color:#245a91; font-weight:600; }
  main { padding:16px 20px; }
  .flow-nav { display:flex; flex-wrap:wrap; gap:6px 18px; margin-bottom:16px; }
  .flow-nav .who { color:var(--muted); font-size:12px; }
  section { background:#fff; border:1px solid var(--line); border-radius:10px; margin-bottom:20px; }
  section h2 { font-size:16px; margin:0; padding:12px 16px; border-bottom:1px solid var(--line); display:flex; align-items:center; gap:8px; }
  section h2 .who { color:var(--muted); font-weight:normal; font-size:13px; }
  .tools { margin-left:auto; display:flex; gap:4px; }
  .tools button { border:1px solid var(--line); background:#fff; border-radius:6px; width:30px; height:28px; cursor:pointer; font-size:15px; }
  .tools button:hover { background:#eef1f4; }
  .viewport { overflow:auto; max-height:78vh; padding:12px; }
  .canvas { display:inline-block; }
  .canvas svg { display:block; }
  #panel { margin:0 0 0 auto; inset:0 0 0 auto; width:min(390px, 100%); max-width:100%; height:100%; max-height:100%; border:0; border-left:1px solid var(--line); padding:20px; color:var(--ink); box-shadow:-10px 0 40px #172b4026; }
  #panel::backdrop { background:#172b4026; }
  #panel h3 { margin:0 0 8px; font-size:16px; overflow-wrap:anywhere; }
  #panel dd { overflow-wrap:anywhere; }
  #panel-close { margin-bottom:16px; padding:6px 10px; background:#fff; border:1px solid var(--line); border-radius:6px; font:inherit; cursor:pointer; }
  .gap-card { border-left:4px solid var(--red); padding:4px 0 4px 12px; }
  .gap-card dt { font-weight:600; font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.03em; margin-top:8px; }
  .gap-card dd { margin:2px 0 0; }
  .legend { margin:0 0 12px; color:var(--muted); }
  .legend span { display:inline-block; margin-right:12px; font-size:13px; }
  .sw { display:inline-block; width:14px; height:10px; vertical-align:middle; margin-right:4px; border:2px dashed; }
  table { border-collapse:collapse; width:100%; font-size:13px; }
  th, td { border-bottom:1px solid var(--line); text-align:left; padding:6px 8px; vertical-align:top; }
  .table-scroll { overflow:auto; margin-bottom:16px; background:#fff; border:1px solid var(--line); border-radius:10px; }
  caption { text-align:left; font-weight:600; font-size:15px; padding:10px 8px; }
  .grid-mark { display:inline-block; border-radius:4px; padding:1px 5px; margin:1px 0; white-space:nowrap; }
  .grid-mark.present { background:#e5f4eb; color:#205b3c; }
  .grid-mark.missing { background:#fdecea; color:#7b1d12; }
  .grid-mark.partial { background:#fff4e0; color:#5c3a00; }
  .grid-mark.unknown { background:#eef3fb; color:#1d3a66; }
  .grid-mark.unchecked, .grid-mark.not-needed { color:var(--muted); }
  .node.missing, .node.partial, .node.question { cursor:pointer; }
  pre.src { display:none; }
  #gaps tr[data-gap] { cursor:pointer; }
  #gaps tr[data-gap]:hover { background:#f3f5f7; }
  #gaps td.gid { white-space:nowrap; }
  .gap-link { padding:0; border:0; background:none; color:#245a91; font:inherit; text-decoration:underline; cursor:pointer; }
  .mermaidTooltip { display:none !important; }
  .fallback, .empty { padding:12px 16px; color:var(--muted); }
  @media (max-width: 550px) { header { padding:16px 12px; } main { padding:12px; } .tabs { padding:0 6px; } .tabs button { padding:10px 12px; } }
</style>
</head>
<body>
<header>
  <h1>User flows: __TITLE__</h1>
  <p class="sub">__SUMMARY__</p>
</header>
<nav class="tabs" aria-label="Views" role="tablist">
  <button type="button" id="tab-map" role="tab" aria-selected="true" aria-controls="map">Map</button>
  <button type="button" id="tab-flows" role="tab" aria-selected="false" aria-controls="flows" tabindex="-1">Flows</button>
  <button type="button" id="tab-grid" role="tab" aria-selected="false" aria-controls="grid" tabindex="-1">Grid</button>
  <button type="button" id="tab-gaps" role="tab" aria-selected="false" aria-controls="gaps" tabindex="-1">Gaps</button>
</nav>
<main>
  <div id="map" role="tabpanel" aria-labelledby="tab-map">
    <p class="legend"><span><i class="sw" style="border-color:#c0392b"></i>Missing link (see Gaps for details)</span>
      <span><i class="sw" style="border-color:#c77800"></i>Partial link</span>
      <span><i class="sw" style="border-color:#3b6fb6;background:#eef3fb"></i>Not clearly asked for (click the box)</span></p>
    __MAP__
  </div>
  <div id="flows" role="tabpanel" aria-labelledby="tab-flows" hidden>__FLOWS__</div>
  <div id="grid" role="tabpanel" aria-labelledby="tab-grid" hidden>__GRID__</div>
  <div id="gaps" role="tabpanel" aria-labelledby="tab-gaps" hidden>
    <section><h2>Gaps, most blocking first</h2><div class="viewport">__GAPTABLE__</div></section>
  </div>
</main>
<dialog id="panel" aria-labelledby="panel-title">
  <form method="dialog"><button type="submit" id="panel-close" autofocus>Close details</button></form>
  <h3 id="panel-title">Gap details</h3>
  <div id="panel-content" class="gap-card"></div>
</dialog>
<script type="application/json" id="gap-data">__GAPS__</script>
<script type="application/json" id="click-data">__CLICKS__</script>
<script>__MERMAID__</script>
<script type="module">
  const ZOOM_MIN = 0.2, ZOOM_MAX = 4;  // smallest and largest scale
  const ZOOM_STEP = 1.25;              // one press of + or -
  const WHEEL_STEP = 1.1;              // one notch of Ctrl or Cmd with the scroll wheel
  let gaps = {}, clicks = {};
  const esc = (s) => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const row = (k, v) => v ? `<dt>${k}</dt><dd>${Array.isArray(v) ? v.map(esc).join('<br>') : esc(v)}</dd>` : '';
  const statusText = (st) => st === 'accepted' ? 'accepted: in the plan, not built yet' : (st || 'open');
  const panel = document.getElementById('panel');
  function show(c) {
    const g = c.gap && Object.hasOwn(gaps, c.gap) ? gaps[c.gap] : null;
    document.getElementById('panel-title').textContent = g ? `${g.id}: ${g.title}` : c.label;
    const content = g ?
      row('What is missing', g.what) + row('How much it blocks', g.severity) + row('Kind', g.kind) +
      row('Confidence', g.confidence) + row('Evidence', g.evidence) + row('Fix', g.fix) +
      row('Plan piece', g.plan_piece) + row('Status', statusText(g.status)) + row('Note', g.note) +
      row('Question', g.question) + row('Recommended answer', g.recommend) :
      row('Note', c.note || 'No gap entry recorded for this step yet.');
    document.getElementById('panel-content').innerHTML = `<dl>${content}</dl>`;
    if (!panel.open) panel.showModal();
  }

  const tabs = [...document.querySelectorAll('[role=tab]')];
  function selectTab(selected) {
    for (const tab of tabs) {
      const active = tab === selected;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
      document.getElementById(tab.getAttribute('aria-controls')).hidden = !active;
    }
  }
  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => selectTab(tab));
    tab.addEventListener('keydown', e => {
      const keys = {ArrowLeft:(i + tabs.length - 1) % tabs.length, ArrowRight:(i + 1) % tabs.length,
        Home:0, End:tabs.length - 1};
      if (!Object.hasOwn(keys, e.key)) return;
      e.preventDefault();
      const next = tabs[keys[e.key]];
      selectTab(next);
      next.focus();
    });
  });

  window.showGap = id => show(Object.hasOwn(clicks, id) ? clicks[id] : {label:id});
  try {
    gaps = JSON.parse(document.getElementById('gap-data').textContent);
    clicks = JSON.parse(document.getElementById('click-data').textContent);
    document.querySelectorAll('#gaps tr[data-gap]').forEach(tr => {
      tr.addEventListener('click', () => show({gap:tr.dataset.gap, label:tr.dataset.gap}));
    });
    const mermaid = window.mermaid;
    if (!mermaid) throw new Error('The Mermaid copy inside this page did not load.');
    mermaid.initialize({ startOnLoad:false, theme:'base', securityLevel:'loose', flowchart:{ htmlLabels:true, useMaxWidth:false },
      themeVariables:{ primaryColor:'#f4f6f8', primaryBorderColor:'#8a96a3', primaryTextColor:'#1f2328', lineColor:'#6b7682', fontSize:'14px' } });
    for (const sec of document.querySelectorAll('section[data-zoom]')) {
      const canvas = sec.querySelector('.canvas');
      const src = document.getElementById(canvas.dataset.src).textContent;
      const result = await mermaid.render('svg_' + canvas.dataset.src, src);
      canvas.innerHTML = result.svg;
      const svg = canvas.querySelector('svg');
      // Bind by node ID so both mouse and keyboard open the same drawer.
      for (const node of svg.querySelectorAll('g.node')) {
        const id = node.dataset.id || node.id.match(/(?:^|-)flowchart-(.+)-[0-9]+$/)?.[1];
        if (!Object.hasOwn(clicks, id)) continue;
        node.setAttribute('role', 'button');
        node.setAttribute('tabindex', '0');
        node.setAttribute('aria-label', clicks[id].label);
        node.addEventListener('click', () => window.showGap(id));
        node.addEventListener('keydown', e => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            window.showGap(id);
          }
        });
      }
      const { width, height } = svg.viewBox.baseVal;
      let zoom = 1;
      const set = value => {
        zoom = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, value));
        svg.style.width = `${width * zoom}px`;
        svg.style.height = `${height * zoom}px`;
      };
      sec.querySelector('[data-act=in]').onclick = () => set(zoom * ZOOM_STEP);
      sec.querySelector('[data-act=out]').onclick = () => set(zoom / ZOOM_STEP);
      sec.querySelector('[data-act=reset]').onclick = () => set(1);
      sec.querySelector('.viewport').addEventListener('wheel', e => {
        if (!(e.ctrlKey || e.metaKey)) return;
        e.preventDefault();
        set(zoom * (e.deltaY < 0 ? WHEEL_STEP : 1 / WHEEL_STEP));
      }, { passive:false });
      set(1);
    }
  } catch (err) {
    document.querySelectorAll('.canvas').forEach(el => {
      el.outerHTML = '<p class="fallback">The diagram could not be drawn in this browser. The Mermaid text is in user-flows.md beside this page.</p>';
    });
    console.error(err);
  }
</script>
</body>
</html>
"""


def render_html(data, diagrams, clicks, s):
    gaps = dict(index(data.get("gaps")))
    nav, sections = [], []
    for n, d in enumerate(diagrams):
        sid = f"d{n}"
        who = f'<span class="who">{html.escape(str(d["user"]))}</span>' if d["user"] else ""
        if n:
            nav.append(f'<a href="#{sid}">{html.escape(str(d["title"]))} {who}</a>')
        sections.append(
            f'\n    <section id="{sid}" data-zoom><h2>{html.escape(str(d["title"]))} {who}'
            '<span class="tools"><button data-act="out" aria-label="Zoom out" title="Zoom out">−</button>'
            '<button data-act="reset" aria-label="Actual size" title="Actual size">○</button>'
            '<button data-act="in" aria-label="Zoom in" title="Zoom in">+</button></span></h2>'
            f'<div class="viewport"><div class="canvas" data-src="src{n}"></div></div>'
            f'<pre class="src" id="src{n}">{html.escape(d["code"])}</pre></section>')
    flows = '<p class="empty">No flows recorded.</p>'
    if nav:
        flows = ('<p class="legend">Red dashed boxes mark missing steps. Click a box for details.</p>'
                 '<nav class="flow-nav" aria-label="Tasks">' + "\n".join(nav) + "</nav>" + "".join(sections[1:]))
    rows = ["<table><tr><th>ID</th><th>How much it blocks</th><th>What is missing</th><th>Fix</th></tr>"]
    listed = [(gid, sev, title, "") for gid, sev, title in s["ranked_open_gaps"]]
    listed += [(gid, sev, title, " (accepted: in the plan, not built yet)") for gid, sev, title in s["accepted_gaps"]]
    for gid, sev, title, extra in listed:
        g = gaps.get(gid, {})
        safe_id = html.escape(str(gid))
        rows.append(f'<tr data-gap="{safe_id}"><td class="gid"><button type="button" class="gap-link">{safe_id}</button></td><td>{html.escape(str(sev))}</td>'
                    f"<td>{html.escape(str(title) + extra)}</td><td>{html.escape(str(g.get('fix', '')))}</td></tr>")
    rows.append("</table>")
    summ = (f"Stage: {data.get('stage') or 'not set'} · {s['gaps']['open']} open gaps "
            f"({severity_text(s['gaps']['by_severity'])}) · "
            f"{s['flow_steps_total']} flow steps, {s['flow_steps_missing']} missing")

    def js(obj):
        # Every "<" becomes the JSON escape for it, so no text in the data can open or close a tag
        # or a comment inside the <script> element that holds it.
        return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")

    vals = {"TITLE": html.escape(str(data.get("app"))), "SUMMARY": html.escape(summ),
            "MAP": sections[0], "FLOWS": flows, "GRID": grid_html(data),
            "GAPTABLE": "".join(rows) if listed else '<p class="empty">No open or accepted gaps.</p>',
            "GAPS": js(gaps), "CLICKS": js(clicks), "MERMAID": mermaid_js()}
    # One pass over the template only, so text inside the inserted values is never replaced.
    return re.sub(r"__(" + "|".join(vals) + r")__", lambda m: vals[m.group(1)], HTML_TEMPLATE)


MERMAID_FILE = Path(__file__).resolve().parent.parent / "assets" / "mermaid.tiny.js"


def mermaid_js():
    """The bundled Mermaid copy, made safe to put inside a <script> element."""
    try:
        code = MERMAID_FILE.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise SystemExit(f"error: cannot read the bundled Mermaid copy at {MERMAID_FILE}: {err}")
    if re.search(r"<script", code, re.I):
        raise SystemExit(f"error: {MERMAID_FILE} contains '<script', so it cannot be put inside the page safely.")
    return re.sub(r"</(script)", r"<\\/\1", code, flags=re.I)


# ---------------------------------------------------------------- report

FILL = "_(not written yet: fill `report.{key}` in action-list.json, then run report again)_"


def cite(value):
    return "; ".join(str(v) for v in as_list(value) if v not in (None, "")) or "none given"


def render_report(data, s, date, list_path, html_path):
    """The whole report, built from the action list alone."""
    rep = data.get("report") if isinstance(data.get("report"), dict) else {}
    gaps = index(data.get("gaps"))
    pieces = index(data.get("plan_pieces"))
    sources = ", ".join(str(x.get("path") or x["id"]) for x in records(data, "sources")) or "not recorded"
    out = [f"# User flow check: {data.get('app')}", "",
           f"Date: {date} · Stage: {data.get('stage') or 'not set'} · Sources: {sources}",
           f"Action list: {list_path} · Diagrams: {html_path}",
           f"Earlier run: {rep.get('earlier_run') or 'none found'}", "",
           "## Summary", "", str(rep.get("summary") or FILL.format(key="summary")), ""]

    g = s["gaps"]
    users = index(data.get("users"))
    per_user = "; ".join(f"{users.get(u, {}).get('name', u)}: {c['present']} of {c['needed']}" for u, c in s["per_user"].items()) or "none"
    fs = s["fields"]
    out += ["| | Count |", "|---|---|",
            f"| Open gaps | {g['open']} ({severity_text(g['by_severity'])}) |"]
    if s["accepted_gaps"]:
        out.append(f"| Accepted (in the plan, not built yet) | {len(s['accepted_gaps'])} |")
    out.append(f"| Needed actions present | {per_user} |")
    out.append(f"| Stored details shown and changeable | {fs['both']} of {fs['total']} |")
    out += [f"| Flow steps missing | {s['flow_steps_missing']} of {s['flow_steps_total']} |", ""]

    runs = rep.get("checks_run") if isinstance(rep.get("checks_run"), dict) else {}
    out += ["## Checks run", "", "| Check | Ran | Gaps | Note |", "|---|---|---|---|"]
    for k, name in CHECK_NAMES.items():
        r = runs.get(k) if isinstance(runs.get(k), dict) else {}
        ran = r.get("ran") or "_(fill report.checks_run)_"
        out.append(f"| {name} | {ran} | {s['open_by_check'].get(k, 0)} | {r.get('note', '')} |")
    if s["open_by_check"].get("other"):
        out.append(f"| Other | | {s['open_by_check']['other']} | gaps of kind other |")
    for key, name in CHECKERS.items():
        run = runs.get(key, {})
        ran = run.get("ran", "not recorded")
        added = len(run.get("gaps_added", [])) if ran == "yes" else "—"
        note = str(run.get("note", "")).replace("|", "\\|").replace("\n", " ")
        if ran == "yes":
            mode = run.get("mode") or "unverified"
            mode_label = CHECKER_MODES[mode]
            if mode == "subagents":
                child_id = " ".join(run["child_id"].splitlines()).strip().replace("|", "\\|")
                mode_label += f" (child ID: {child_id})"
            note = f"{mode_label}. {note}".rstrip()
        out.append(f"| {name} | {ran} | {added} | {note} |")
    first = rep.get("first_leads")
    out += ["", f"Leads from count: {first if first is not None else '_(fill report.first_leads)_'} on the first count; "
                f"{len(s['leads'])} left now.", ""]

    ranked = [gaps[gid] for gid, _, _ in s["ranked_open_gaps"] if gid in gaps]
    decided = {}
    for d in records(data, "decisions"):
        for gid in ids(d.get("gaps")):
            decided.setdefault(gid, d)
    questions = [x for x in ranked if (x.get("severity") == "question" or x.get("kind") in QUESTION_KINDS or x.get("question"))
                 and x["id"] not in decided and not x.get("decision")]
    main = [x for x in ranked if x.get("kind") not in QUESTION_KINDS and
            (x.get("severity") != "question" or x["id"] in decided or x.get("decision"))]
    unasked = [x for x in ranked if x.get("kind") == "unasked"]
    extra = [x for x in ranked if x.get("kind") == "split-plan-extra"]

    def piece_text(x):
        ps = ids(x.get("plan_piece"))
        if not ps:
            return "none yet" if pieces else "no plan pieces"
        return ", ".join(f"{p} {pieces[p].get('name', '')}".strip() if p in pieces else p for p in ps)

    def covers(x):
        links = [c["id"] for c in records(data, "connections") if x["id"] in ids(c.get("gaps"))]
        parts = ids(x.get("actions")) + links + ids(x.get("things")) + ids(x.get("screens")) + ids(x.get("fields"))
        return ", ".join(parts) or "none listed"

    def full(x):
        conf = str(x.get("confidence"))
        if x.get("settle"):
            conf += f" ({x.get('settle')})"
        lines = [f'<a id="gap-{html.escape(x["id"])}"></a>', "",
                 f"### {x['id']} {x.get('title')} [{x.get('severity')}]", "",
                 f"- **What's missing:** {x.get('what') or x.get('title')}",
                 f"- **Evidence:** {cite(x.get('evidence'))}",
                 f"- **Confidence:** {conf}",
                 f"- **Fix:** {x.get('fix')}",
                 f"- **Plan piece:** {piece_text(x)}",
                 f"- **Covers:** {covers(x)}"]
        if x.get("common") is not None:
            lines.append(f"- **Common gap:** number {x.get('common')} in the starter list")
        return lines + [""]

    def ask(n, x):
        q = x.get("question") or x.get("title")
        rec = x.get("recommend") or x.get("fix")
        gid = x["id"]
        if x.get("kind") in QUESTION_KINDS or x.get("severity") != "question":
            ref = f"[{gid}](#gap-{quote(gid, safe='')})"
            return f"{n}. {q} Recommended: {rec} (settles {ref}; covers {covers(x)})"
        # A plain question gap has no entry elsewhere, so this item is its main entry.
        conf = str(x.get("confidence")) + (f" ({x.get('settle')})" if x.get("settle") else "")
        item = [f'{n}. <a id="gap-{html.escape(gid)}"></a>{q} Recommended: {rec} (settles {gid}; covers {covers(x)})',
                f"   - **Evidence:** {cite(x.get('evidence'))}",
                f"   - **Confidence:** {conf}"]
        if x.get("fix") and x.get("fix") != rec:
            item.append(f"   - **Fix if you agree:** {x.get('fix')}")
        item.append(f"   - **Plan piece:** {piece_text(x)}")
        return "\n".join(item)

    if questions:
        out += ["## Questions for you", ""] + [ask(n, x) for n, x in enumerate(questions, 1)] + [""]
    if main:
        out += ["## Gaps, most blocking first", ""]
        for x in main:
            out += full(x)
    if unasked:
        out += ["## Things nobody asked for", ""]
        for x in unasked:
            out += full(x)
    missing_ids = [x["id"] for x in main if x.get("kind") == "split-plan-missing"]
    if extra or missing_ids:
        out += ["## Split plan check", ""]
        if missing_ids:
            out += [f"Needed work in no plan piece: {', '.join(missing_ids)} (listed above).", ""]
        for x in extra:
            out += full(x)
    accepted = [gaps[gid] for gid, _, _ in s["accepted_gaps"] if gid in gaps]
    if accepted:
        out += ["## Applied fixes (in the plan, not built yet)", ""]
        out += [f"- {x['id']} {x.get('title')}: {x.get('note') or 'no note of where the change went'}" for x in accepted] + [""]
    closed = sorted((x for x in gaps.values() if x.get("status") in ("fixed", "deliberate", "merged")), key=lambda x: id_key(x["id"]))
    if closed:
        out += ["## Closed", ""]
        for x in closed:
            if x.get("status") == "fixed":
                out.append(f"- {x['id']} {x.get('title')}: fixed ({x.get('fixed_evidence') or 'no new evidence recorded'})")
            elif x.get("status") == "merged":
                into = x.get("merged_into")
                out.append(f"- {x['id']} {x.get('title')}: merged into [{into}](#gap-{quote(str(into), safe='')})")
            else:
                d = decided.get(x["id"]) or index(data.get("decisions")).get(x.get("decision")) or {}
                why = d.get("answer") or x.get("note") or "no decision recorded"
                out.append(f"- {x['id']} {x.get('title')}: deliberate ({x.get('decision') or d.get('id') or ''} {why})".replace("( ", "("))
        out.append("")
    nc = [str(v) for v in as_list(rep.get("not_checked")) if v]
    out += ["## Not checked", ""] + ([f"- {v}" for v in nc] or [FILL.format(key="not_checked")]) + [""]
    return "\n".join(out)


# ---------------------------------------------------------------- main

def run_output_folder(list_path, output):
    """Keep writes in the run containing the list, or require a user-flows folder for imported lists."""
    parent = Path(os.path.abspath(list_path)).parent
    requested = Path(os.path.abspath(output))
    run = next((p for p in (parent, *parent.parents) if p.name == "user-flows"), None)
    if run is None:
        run = next((p for p in (requested, *requested.parents) if p.name == "user-flows"), None)
    if run is None:
        raise ValueError("--out must be inside the run's user-flows folder")
    root = run.parent.resolve() / run.name
    folder = requested.resolve()
    if folder != root and root not in folder.parents:
        raise ValueError("--out must be inside the run's user-flows folder")
    if folder.exists() and not folder.is_dir():
        raise ValueError(f"--out {output} is a file; give a folder to write into")
    return folder


def write_outputs(folder, outputs):
    """Refuse linked output files before opening either file for a render."""
    for name in outputs:
        path = folder / name
        if path.is_symlink() or (path.exists() and path.stat().st_nlink > 1):
            raise ValueError(f"will not overwrite linked output {path}")
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (folder / name).write_text(content, encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description="Check, count and draw a user-flow-check action list.",
                                epilog=EXAMPLES, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="check the file's format")
    v.add_argument("file")
    c = sub.add_parser("count", help="count actions, gaps and steps; list leads")
    c.add_argument("file")
    c.add_argument("--json", action="store_true", help="print JSON instead of text")
    r = sub.add_parser("render", help="write user-flows.md and user-flows.html")
    r.add_argument("file")
    r.add_argument("--out", required=True, help="folder to write into")
    rp = sub.add_parser("report", help="write report-YYYY-MM-DD.md from the action list")
    rp.add_argument("file")
    rp.add_argument("--out", required=True, help="folder to write into")
    rp.add_argument("--date", help="report date, YYYY-MM-DD (default: today)")
    args = p.parse_args(argv)

    data = load(args.file)
    errors, warnings = validate(data)
    if args.cmd == "validate" or errors:
        for w in warnings:
            print(f"warning: {w}")
        for e in errors:
            print(f"error: {e}")
        if errors:
            print(f"FAIL: {len(errors)} errors, {len(warnings)} warnings. Fix the errors before count or render.")
            return 1
        print(f"PASS: valid action list ({len(warnings)} warnings)")
        return 0

    s = summary(data)
    if args.cmd == "count":
        for w in warnings:
            if not w.endswith("missing step with no gap id"):  # listed under leads instead
                print(f"warning: {w}")
        if args.json:
            print(json.dumps(s, indent=2, ensure_ascii=False))
        else:
            print_summary(s)
        return 0

    try:
        folder = run_output_folder(args.file, args.out)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.cmd == "report":
        date = args.date or datetime.now().strftime("%Y-%m-%d")
        if not is_date(date):
            print(f"error: --date {date} is not a date in YYYY-MM-DD form", file=sys.stderr)
            return 1
        name = f"report-{date}.md"
        path = os.path.join(args.out, name)
        text = render_report(data, s, date, args.file, os.path.join(args.out, "user-flows.html"))
        try:
            write_outputs(folder, {name: text})
        except (OSError, ValueError) as exc:
            print(f"error: cannot write into {args.out}: {exc}", file=sys.stderr)
            return 1
        print(f"Wrote {path}")
        todo = text.count("_(fill") + text.count("_(not written yet")
        if todo:
            print(f"warning: {todo} parts still to fill in the action list's report object (summary, checks_run, first_leads, not_checked)")
        if s["leads"]:
            print(f"warning: {len(s['leads'])} leads left; run count and clear them first")
        return 0
    diagrams, clicks = build_diagrams(data)
    md_path = os.path.join(args.out, "user-flows.md")
    html_path = os.path.join(args.out, "user-flows.html")
    page = render_html(data, diagrams, clicks, s)
    try:
        write_outputs(folder, {"user-flows.md": render_markdown(data, diagrams, s), "user-flows.html": page})
    except (OSError, ValueError) as exc:
        print(f"error: cannot write into {args.out}: {exc}", file=sys.stderr)
        return 1
    print(f"Wrote {md_path}")
    print(f"Wrote {html_path}")
    print(f"{len(diagrams)} diagrams, {len(clicks)} clickable boxes, {s['gaps']['open']} open gaps")
    return 0


if __name__ == "__main__":
    sys.exit(main())
