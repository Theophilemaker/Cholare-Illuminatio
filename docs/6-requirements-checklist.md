# Requirements checklist

Every section of the Version 5.0 prompt and the extra points of the SRS (2.1, addendum and 3.0), compared with the code of version 8. The new complete SRS (43 parts) is compared in its own table at the end.

**Done** = built and working. **Partly** = usable, and the missing points are named. **Planned** = not built yet, and nothing in CIMS pretends that it is.

## Version 5.0 prompt

| Section | Status | What exists, and what is missing |
| --- | --- | --- |
| 2 Identity, colours, responsive, light and dark | Done | Ten themes and Church-year colours |
| 3–4 Technology and architecture | Done | Next.js, FastAPI, SQLAlchemy, Alembic, Neon, Vercel, GitHub |
| 5.1 Header and menus | Done | Alumni Portal in the main menu. The motto stands beside the logo, as in your approved picture |
| 5.2 Homepage sections | Done | Each part can be edited, and most can be hidden |
| 6 Contact and hidden forms | Done | Status and history of each message; no chat |
| 7 Footer | Done | |
| 8 Installable app | Done | Offline page only; data needs internet |
| 9 Registration, sign-in, profile, approval | Done | Google and Microsoft need your client IDs |
| 10 Roles and permissions | Done | Admin = everything, President = the choir. Every role can be changed |
| 11 Member dashboard | Done | Achievements, music progress, tasks, polls, birthdays |
| 12 Choir families | Done | Changed in version 8: families are mixed and made by Suivi des membres. The four voices are separate |
| 13 Attendance | Done | Reminder for missing records, numbers by month and voice, AI analysis without names |
| 14 Rehearsals | Done | Schedule, plan, songs, voices, evaluation, reminders |
| 15 Events | Done | Checklist with a person for each point, reminders, registration, report |
| 16 Music learning centre | Partly | Library, lessons, SATB areas, planner, quizzes, goals, reports work. Missing: automatic recommendations. There is no voice or pitch analysis |
| 17 Birthdays | Partly | Privacy, card, daily greeting in the member's language, history, 29 February rule work. Missing: wishes from other members |
| 18 Tasks | Done | Proof of completion is a note or a link, not a file |
| 19 Committees | Done | With a printable committee report |
| 20 Meetings and decisions | Partly | Missing: files attached to a meeting. They can be kept under Documents |
| 21 Leadership | Done | Overview, tasks, decisions, activity log, handover and annual report |
| 22 Finance | Done | Receipts are photos; PDF receipts are planned |
| 23 Recognition and welfare | Done | Recognition, milestones, feedback (also anonymous), prayer, welfare, safeguarding, polls, surveys, guestbook |
| 24 Alumni | Done | Accounts, own area, directory with consent, reunions, mentorship, opportunities, support records, numbers and export. No online donations: money is recorded by hand |
| 25 Documents | Done | Categories, search, versions, approval, five kinds of readers, archive, access list. One file can be up to 4 MB |
| 26 Knowledge base and history | Partly | Questions and answers, history timeline with sources, searchable policies under Documents. The website assistant knows the published history. Missing: AI answers from documents |
| 27 Media | Done | Gallery, YouTube links, upload to YouTube, private videos with links that end after an hour. The real Google and storage accounts must be set up first |
| 28 Certificates and reports | Done | Certificates with number and public check, printable reports, exports. Signatures are written by hand after printing |
| 29 Inventory | Done | |
| 30 Transport and accommodation | Done | People, vehicles, rooms, timetable, checklist. No booking and no payments |
| 31 Configurable forms | Done | Seven kinds of questions, up to three deciding roles, numbers, history. Missing: files as an answer; use Documents |
| 32 Search and reports | Partly | Website search, one search for the dashboard, filters and reports work. Missing: report builder, arranging the dashboard |
| 33 AI services | Done | Keys, models, fallback, limits, usage count |
| 34 AI assistants | Done | All 20: one on the website and 19 in the dashboard. They read counts and published texts, never names or money. Quality depends on the AI service that you choose |
| 35 Automation Centre | Partly | 22 automations with switch, settings, key against repeats, retries, history, health and approval of drafts. Missing: building new workflows on the screen, automatic summaries of documents. Runs once a day |
| 36 Notifications and email | Partly | In-app notices, read status, personal choice of topics, the most important emails, email to registered guests. Missing: emails for each new activity, editable email texts |
| 37 Four languages | Done | Needs review by fluent speakers. A new text written by a leader stays in English until somebody translates it under **Languages** |
| 38 Security and privacy | Done | Deletion rules, own data as a file, two-step sign-in, activity log |
| 41 Testing | Done | Automatic server tests and browser walkthroughs for what is built |

## Extra points of the SRS

| Point | Status |
| --- | --- |
| Short registration without school details | Done |
| Different pictures for homepage, sign-in and registration; focal point, shade, alternative text, undo | Done |
| Song language, category, difficulty, learning status | Done |
| Song skills and preparation guidance as separate fields | Planned (use the notes) |
| Calendar by month and list; answer "Can you come?" | Done |
| Members enter their free days in advance | Planned |
| Member check-in by QR code; digital member card | Planned |
| Countdown to the next event | Done, on the dashboard |
| Attendance and other reports as PDF | Done for the year, one activity and one committee (print, then save as PDF). Lists stay CSV |
| Rename and order video categories | Planned; seven fixed categories today |
| Polls, surveys, guestbook, prayer requests, safeguarding | Done |
| Livestream page | Planned; needs a provider |
| Elections and voting | Not started; the choir must first approve the rules |
| Member-to-member messages | Not built, because the Version 5.0 prompt forbids it |

## Order of the next versions

1. The missing points of the table above, for example birthday wishes, member card and a report builder
2. Livestream page

## The complete SRS with 43 parts

| Part | Status | What exists, and what is missing |
| --- | --- | --- |
| 3 Public website | Done | Voices and families have their own pages. Missing: "Pending review" for website texts (there is draft, published and hidden), and changing the menu itself |
| 4 Registration and membership | Partly | Email, Google, Microsoft, confirmation, approval, history. Missing: a leader approving changes of official details, and the statuses Under review and Archived |
| 5.1–5.2 Vocal sections | Done | Own table, leader, assistant, members, lessons, progress, attendance, announcements |
| 5.3–5.4 Mixed families | Done | Made by Suivi des membres; leader, assistant, placement, fair division, history of moves, announcements, activities, follow-up requests |
| 5.5–5.6 Suivi des membres, social activities | Done | Applications, placement, social activities with proposal, decision, budget, coordinator, result, private visits. New kinds of activity can be typed |
| 6 Member portal | Done | Missing: a file as proof of a task |
| 7 Attendance | Done | By voice for rehearsals, by family for family activities, correction requests, all changes in the log |
| 8–9 Rehearsals and events | Done | One calendar for everybody, a voice or a family. Missing: attached files; use Documents |
| 10 Birthdays and celebrations | Partly | Missing: wishes from other members, automatic greeting for wedding or membership anniversaries |
| 11 Welfare | Done | Every opening of a private request is noted |
| 12–14 Committees, meetings, tasks | Done | Missing: files attached to a meeting |
| 15–16 Music and Director of Music | Done | No pitch or voice analysis. Missing: automatic recommendations |
| 17 Leadership portal | Done | Dashboard with members, voices, families, attendance and new members |
| 18 Alumni, 19 Finance, 20 Inventory, 21 Transport | Done | Finance has no bank reconciliation |
| 22 Documents and knowledge | Partly | Missing: AI answers from the content of documents |
| 23 Media, 24 Certificates | Done | Certificates are printed to PDF by the browser. QR code and public check work |
| 25–26 AI and automation | Partly | 20 assistants, 22 automations, once a day. Missing: new workflows built on the screen |
| 27, 33 Notifications and email | Partly | Missing: notices of the browser when CIMS is closed, editable email texts. SMTP is set on the server, not on a screen, so the password stays outside the database |
| 28 Administration | Done | Missing: maintenance mode and a backup button. Neon keeps the backups |
| 29 Roles | Done | As you asked, Super Admin and Admin are one role, Admin, with everything. The SRS keeps them apart and keeps finance and care away from technical staff |
| 30 Themes | Done | Ten themes, three modes, gallery, management |
| 31 Animations | Done | They stop when the device or the person asks for less movement |
| 32 PWA | Done | Private data is never stored for offline use |
| 34 Database | Done | The history of voices and families is kept from version 8 on |
| 35 Security | Done | |
| 36 Reports | Partly | CSV and print to PDF. Missing: Excel files, report builder |
| 37 Help centre | Partly | Questions and answers, contact and assistant. Missing: a step-by-step guide for each topic |
| 42 Tests | Done | Server tests and browser walkthroughs. Real Google, Microsoft, email, YouTube and storage accounts can be tested only by you |
