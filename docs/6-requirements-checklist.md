# Requirements checklist

Every section of the Version 5.0 prompt and the extra points of the SRS (2.1, addendum and 3.0), compared with the code of version 7.

**Done** = built and working. **Partly** = usable, and the missing points are named. **Planned** = not built yet, and nothing in CIMS pretends that it is.

## Version 5.0 prompt

| Section | Status | What exists, and what is missing |
| --- | --- | --- |
| 2 Identity, colours, responsive, light and dark | Done | Also three more themes and Church-year colours |
| 3–4 Technology and architecture | Done | Next.js, FastAPI, SQLAlchemy, Alembic, Neon, Vercel, GitHub |
| 5.1 Header and menus | Done | Alumni Portal in the main menu. The motto stands beside the logo, as in your approved picture |
| 5.2 Homepage sections | Done | Each part can be edited, and most can be hidden |
| 6 Contact and hidden forms | Done | Status and history of each message; no chat |
| 7 Footer | Done | |
| 8 Installable app | Done | Offline page only; data needs internet |
| 9 Registration, sign-in, profile, approval | Done | Google and Microsoft need your client IDs |
| 10 Roles and permissions | Done | Admin = website and technical side, President = the choir, Super Admin = both. Every role can be changed |
| 11 Member dashboard | Done | Achievements, music progress, tasks, polls, birthdays |
| 12 Choir families | Partly | Leader, members, attendance, practice materials and family activities work. Missing: family announcements, family development report |
| 13 Attendance | Done | Reminder for missing records, numbers by month and family, AI analysis without names |
| 14 Rehearsals | Done | Schedule, plan, songs, families, evaluation, reminders |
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
| 35 Automation Centre | Partly | 21 automations with switch, settings, key against repeats, retries, history, health and approval of drafts. Missing: building new workflows on the screen, automatic summaries of documents. Runs once a day |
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
| Countdown to the next event | Planned |
| Attendance and other reports as PDF | Done for the year, one activity and one committee (print, then save as PDF). Lists stay CSV |
| Rename and order video categories | Planned; seven fixed categories today |
| Polls, surveys, guestbook, prayer requests, safeguarding | Done |
| Livestream page | Planned; needs a provider |
| Elections and voting | Not started; the choir must first approve the rules |
| Member-to-member messages | Not built, because the Version 5.0 prompt forbids it |

## Order of the next versions

1. The missing points of the table above, for example family announcements, birthday wishes and a report builder
2. Livestream page
