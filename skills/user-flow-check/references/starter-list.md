---
title: Starter list of everyday actions
description: Two-layer list of the actions nearly every app needs per thing and app-wide, plus extras by kind of app, and the gaps that most often go missing.
---

# Starter list of everyday actions

Use this to draft `actions` in step 3. Add any job the material names that is not here.

- **Core jobs start `needed: yes`.** For every thing the brief asks for: **create**, **view list**, **view one**, **edit** and **delete**, plus **link** and **see links** for each connection the material states. They start `yes` even when the material never mentions them. A missing core job is a normal gap, ranked by what it blocks; ask in the question round whether any is left out on purpose.
- **The other jobs start `undecided`**: move, duplicate, change status, restore, find, bulk, export, history, and the layer 2 extras, unless the material makes them clearly needed. Ask the user about them in step 5.
- **`needed: no` needs a reason.** A thing that is read-only on purpose does not need Edit, but say why (`reason`, citing the material) or point to the `decisions` entry (`decision`).

Use the short action names in **bold** as the `action` value, so grids line up across runs and projects.

## Layer 1a. For each kind of thing

| Action | It means |
|---|---|
| **create** | Add a new one. Includes creating a required related thing without leaving the form (a new client while adding a project). |
| **view list** | See all of them: a count, paging, and an empty state that says what to do first. |
| **view one** | Open one from the list. Rows and cards are clickable and lead to its page. |
| **edit** | Change any field the user owns, including clearing a field that has a value. |
| **move** | Change its parent, owner or group after it was created (move a person to another company). |
| **duplicate** | Copy one as the start of a new one. Only where it saves real work. |
| **change status** | Move it through its stages (draft, active, closed) and back again. |
| **delete** | Remove it. Says what happens to the things linked to it. Confirm only when it cannot be undone; otherwise offer undo. |
| **restore** | Bring back something deleted or archived, from a place the user can find (trash, archive). |
| **find** | Search, filter, sort, clear the filters, and save a view the user uses often. |
| **link** | Attach it to another thing, and unlink it. One row per connection type in `connections`. |
| **see links** | See linked things from both sides: if a booking shows its class, the class shows its bookings. |
| **bulk** | Select many (including all, across pages), act on them, see what happened, undo. |
| **export** | Get the data out: download, print, share a link. |
| **history** | See who changed what, and when. Matters most on things several people edit. |
| **permissions** | Which kinds of user may view, create, edit or delete it. Check per user, not once. |

## Layer 1b. App-wide

| Need | It means |
|---|---|
| **sign in** | Sign up or be invited, sign in, sign out, reset a password. |
| **account** | Change own profile and settings; close the account. |
| **manage users** | Invite people, change their role, remove them. |
| **empty states** | Different messages for first use, no search results, and "you cleared everything". A screen that is still loading does not say "nothing here". |
| **errors** | Plain error messages; a failed form keeps what the user typed. |
| **feedback** | Shows that something is loading, saving or done. |
| **notifications** | Tells the user what needs them; lets them turn it off. |
| **back and undo** | Cancel, close, back and undo on every screen, including dialogs. |
| **navigation** | Shows where the user is; each item has its own link; a deleted or forbidden item shows a clear message, not a blank page. |
| **first run** | What a new user sees and does first. |
| **help** | How to get help or contact support. |
| **import** | Bring data in (and export it out: check both exist if either does). |
| **audit log** | For admins: who did what, across the app. |
| **global search** | Find any thing from anywhere. |

## Layer 2. Extras by kind of app

Pick the kinds that fit; an app can be more than one. Add these to layer 1, not instead of it.

- **Record-keeping and contact management**: merge duplicates; log a call, email or meeting; follow-up reminders; move a deal or case through stages; assign an owner; tags or lists, and add or remove someone from a list from both sides; activity timeline that includes linked records; custom fields.
- **Content management and website editors**: autosave drafts; preview; publish and unpublish; schedule and unschedule; compare and revert versions; media library (upload, replace, find, see where used); editor versus publisher roles; approval step; publish several items together; reorder sections; create a page from a template.
- **Online store**: cart (change quantity, remove); guest checkout; saved addresses and payment methods; order history and status; cancel an order; returns and refunds; wishlist; reorder.
- **Booking and scheduling**: see availability; book; reschedule; cancel with the policy shown; reminders; time zones; recurring bookings; waitlist; the provider blocks out time.
- **Projects and tasks**: assign; due dates; status and board view; comments and mentions; subtasks and dependencies; move a task between projects; archive a project; "my tasks".
- **Messaging and community**: send; edit; delete for me or for everyone; reply in a thread; react; mute; block; report; search messages.
- **Dashboards and reports**: pick a date range; compare periods; drill down to the records behind a number; export; schedule a report; save and share a view; explain what each number means.
- **Forms and surveys**: build, reorder and branch questions; preview; save and resume a half-finished answer; check answers before sending; close and reopen the form; see and export responses; edit after sending.
- **Two-sided marketplaces**: list for both sides (seller and buyer jobs are different users); create, edit and pause a listing; search and save; messages between the two sides; offers; orders on both sides; reviews both ways; disputes; payouts; report a listing.
- **Internal admin tools**: look up any record; change it with a reason recorded; see the app as a given user; bulk changes with a preview first; permission levels; full audit log; undo a change made by mistake.
- **Courses and learning**: enroll and leave; resume where you stopped; progress; quizzes with retakes; certificates; course builder with drafts; grading and feedback.
- **Billing and invoicing**: create, send and void invoices; record full and partial payments; refunds and credit notes; receipts; payment reminders; change or cancel a plan; tax details; statements and export.

## Gaps that most often go missing

Check these on every run (check 9 in [checks.md](checks.md)); they are the usual causes of "it passed review but nobody can use it". Set a gap's `common` field to the item's number.

1. Trash with no restore, or a trash nobody can find.
2. Deleting a parent silently deletes or orphans its children.
3. A link shown on one side only.
4. A record's parent or owner cannot be changed after creation.
5. A form needs a related thing that cannot be created from the form.
6. A value cannot be cleared once set (dropdowns and dates especially).
7. Table rows or names that do not open the record.
8. No empty state, or the same "nothing here" for first use, no results and errors.
9. Status changes that only go one way (archive with no unarchive, publish with no unpublish).
10. A validation error wipes what the user typed.
11. Data that is stored, or can be created, but is shown on no screen.
12. One kind of user can create a thing but not edit or delete their own.
13. "Select all" covers only the current page, or a bulk change has no undo.
14. Filters that cannot be cleared, or are lost when the user comes back.
15. No way to fix something after sending it.
16. A link to a deleted or forbidden record shows a blank page.
17. Notifications that cannot be turned off.
18. Import with no export, or export with no import.
19. Duplicates that cannot be found or merged.
20. Two fields squashed into one column, so neither can be seen or edited on its own (first and last name, name and job title).
21. A menu item or record type that appeared in the build with no line in the brief.
