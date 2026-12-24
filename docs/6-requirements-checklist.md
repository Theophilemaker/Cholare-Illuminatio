# Requirements checklist

Every section of the Version 5.0 prompt and the extra points of the SRS (2.1, addendum and 3.0), compared with the code of version 5.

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
| 10 Roles and permissions | Done | Admin, President and Super Admin are equal, as you asked |
| 11 Member dashboard | Done | Achievements, music progress, tasks, polls, birthdays |
| 12 Choir families | Partly | Leader, members, attendance, practice materials and family activities work. Missing: family announcements, family development report |
| 13 Attendance | Partly | Missing: trend analysis, reminder for leaders who did not record |
| 14 Rehearsals | Done | Schedule, plan, songs, families, evaluation, reminders |
| 15 Events | Partly | The event report can be printed. Missing: preparation checklist inside the event. Tasks can be used today |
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
| 27 Media | Partly | Gallery and YouTube by link work. Missing: upload to YouTube from CIMS, private videos |
| 28 Certificates and reports | Done | Certificates with number and public check, printable reports, exports. Signatures are written by hand after printing |
| 29 Inventory | Done | |
| 30 Transport and accommodation | Planned | |
| 31 Configurable forms | Planned | The fixed forms (registration, events, alumni, contact) work |
| 32 Search and reports | Partly | Website search and filters work. Missing: one search for the whole dashboard, report builder, arranging the dashboard |
| 33 AI services | Done | Keys, models, fallback, limits, usage count |
| 34 AI assistants | Partly | 11 of 20 work: general website assistant, minutes, rehearsal, tutor, quiz, announcement, translation, summary, practice coach, event planning, email. Missing: reports, songs, knowledge, feedback, leadership, membership, alumni, attendance, history |
| 35 Automation Centre | Partly | The daily job greets birthdays and sends reminders for tomorrow, tasks and practice, without repeats. Missing: the screen with editable workflows, approvals and history |
| 36 Notifications and email | Partly | In-app notices, read status and the most important emails work. Missing: personal choice for each type, emails for each new activity |
| 37 Four languages | Done | Needs review by fluent speakers. A new text written by a leader stays in English until somebody translates it under **Languages** |
| 38 Security and privacy | Partly | Closed private requests are deleted after a time you choose. Missing: deletion rules for other records, member's own data export |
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

1. Remaining AI assistants, Automation Centre (phases 6 and 7)
2. YouTube upload, private videos, travel, advanced reports (phase 8)
