# Requirements checklist

Every section of the Version 5.0 prompt and the extra points of the SRS (2.1, addendum and 3.0), compared with the code of version 16. The new complete SRS (43 parts) is compared in its own table at the end.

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
| 14 Rehearsals | Done | Schedule, plan, songs, voices, evaluation, reminders, preparation help for each song |
| 15 Events | Done | Twelve types, also retreat, competition and celebration. Checklist, reminders, registration, evaluation by members and leaders, report |
| 16 Music learning centre | Done | Library, lessons, SATB areas, planner, quizzes, goals, reports work. Recommendations by simple rules work. Vocal training measures the pitch of single notes since version 14 |
| 17 Birthdays | Done | Privacy, card, daily greeting, ready wishes, history, 29 February rule |
| 18 Tasks | Done | Categories. Proof of completion is a note, a link or a file |
| 19 Committees | Done | With a printable committee report |
| 20 Meetings and decisions | Done | With files |
| 21 Leadership | Done | Overview, tasks, decisions, activity log, handover and annual report |
| 22 Finance | Done | Receipts as photo or PDF |
| 23 Recognition and welfare | Done | Recognition, milestones, feedback (also anonymous), prayer, welfare, safeguarding, polls, surveys, guestbook |
| 24 Alumni | Done | Accounts, own area, directory with consent, reunions, mentorship, opportunities, support records, numbers and export. No online donations: money is recorded by hand |
| 25 Documents | Done | Categories, search, versions, approval, five kinds of readers, archive, access list, checked summaries. One file can be up to 4 MB |
| 26 Knowledge base and history | Done | Questions and answers, history timeline with sources, searchable policies under Documents. The website assistant knows the published history. Answers from the approved documents, with passages |
| 27 Media | Done | Gallery, YouTube links, upload to YouTube, private videos with links that end after an hour. The real Google and storage accounts must be set up first |
| 28 Certificates and reports | Done | Certificates with number and public check, printable reports, exports. Signatures are written by hand after printing |
| 29 Inventory | Done | |
| 30 Transport and accommodation | Done | People, vehicles, rooms, timetable, checklist. No booking and no payments |
| 31 Configurable forms | Done | Eight kinds of questions, also a file. Up to three deciding roles, numbers, history. Visitors cannot send files, for safety |
| 32 Search and reports | Done | Website search, one search for the dashboard, filters and reports work. The report builder and Excel files work. Each person arranges the dashboard |
| 33 AI services | Done | Keys, models, fallback, limits, usage and estimated cost |
| 34 AI assistants | Done | All 20: one on the website and 19 in the dashboard. They read counts and published texts, never names or money. Quality depends on the AI service that you choose |
| 35 Automation Centre | Done | 34 automations with switch, settings, key against repeats, retries, history, health and approval of drafts. Leaders build own automations on the screen. Summaries of documents and the report of the day are off until the Admin turns them on. Runs once a day |
| 36 Notifications and email | Partly | In-app notices, read status, personal choice of topics, the most important emails, email to registered guests. The Admin changes the email texts; daily news by email; notices on the phone. Not yet tested with a real mail server or phone |
| 37 Four languages | Done | Needs review by fluent speakers. A new text written by a leader stays in English until somebody translates it under **Languages** |
| 38 Security and privacy | Done | Deletion rules, own data as a file, two-step sign-in, activity log, backup of the records for the Admin |
| 40 Documentation | Done | Setup, deployment, administrator, member, maintenance and API guides, in English. The Help Centre inside CIMS has four languages |
| 41 Testing | Done | Automatic server tests and browser walkthroughs for what is built |

## Different from the prompt, by your decision

- Super Admin and Admin are one role.
- Families are mixed and separate from the four voices.
- The footer is compact, and the motto stands beside the logo.
- Certificates are signed by hand after printing.

## Extra points of the SRS

| Point | Status |
| --- | --- |
| Short registration without school details | Done |
| Different pictures for homepage, sign-in and registration; focal point, shade, alternative text, undo | Done |
| Song language, category, difficulty, learning status | Done |
| Song skills and preparation guidance as separate fields | Done |
| Calendar by month and list; answer "Can you come?" | Done |
| Members enter their free days in advance | Done, the usual free times of a week |
| Member check-in by QR code; digital member card | Done |
| Countdown to the next event | Done, on the dashboard |
| Attendance and other reports as PDF | Done for the year, one activity and one committee (print, then save as PDF). Lists stay CSV |
| Rename and order video categories | Done |
| Polls, surveys, guestbook, prayer requests, safeguarding | Done |
| Livestream page | Done with YouTube; not yet tested with a real livestream |
| Elections and voting | Done. An election opens only after a second leader has recorded that the choir approved the rules |
| Member-to-member messages | Not built, because the Version 5.0 prompt forbids it |

## Order of the next versions

1. The final test with real email, phones, accounts and photos

## The complete SRS with 43 parts

| Part | Status | What exists, and what is missing |
| --- | --- | --- |
| 3 Public website | Done | Voices and families have their own pages. Leaders propose page texts and the Admin publishes them. The menu can be changed |
| 4 Registration and membership | Done | Email, Google, Microsoft, confirmation, approval, history. A leader approves a new name. Also the statuses Under review and Archived |
| 5.1–5.2 Vocal sections | Done | Own table, leader, assistant, members, lessons, progress, attendance, announcements |
| 5.3–5.4 Mixed families | Done | Made by Suivi des membres; leader, assistant, placement, fair division, history of moves, announcements, activities, follow-up requests |
| 5.5–5.6 Suivi des membres, social activities | Done | Applications, placement, social activities with proposal, decision, budget, coordinator, result, private visits. New kinds of activity can be typed |
| 6 Member portal | Done | With member card and files as proof of a task |
| 7 Attendance | Done | By voice for rehearsals, by family for family activities, correction requests, all changes in the log |
| 8–9 Rehearsals and events | Done | One calendar for everybody, a voice or a family. Files can be attached |
| 10 Birthdays and celebrations | Done | Ready wishes, greetings for membership and wedding anniversaries |
| 11 Welfare | Done | Every opening of a private request is noted |
| 12–14 Committees, meetings, tasks | Done | With files |
| 15–16 Music and Director of Music | Done | Recommended lessons by simple rules. Pitch of single notes since version 14 |
| 17 Leadership portal | Done | Dashboard with members, voices, families, attendance and new members |
| 18 Alumni, 19 Finance, 20 Inventory, 21 Transport | Done | Finance can be compared with the bank statement |
| 22 Documents and knowledge | Done | Answers from the content of documents. A scanned PDF has no text to read |
| 23 Media, 24 Certificates | Done | Certificates are printed to PDF by the browser. QR code and public check work |
| 25–26 AI and automation | Done | 20 assistants, 34 automations, own automations made on the screen. They run once a day |
| 27, 33 Notifications and email | Partly | Notices on the phone and editable email texts work, but are not yet tested with a real phone and mail server. SMTP is set on the server, not on a screen, so the password stays outside the database |
| 28 Administration | Done | Maintenance mode and a backup of the records. Neon keeps the complete backup |
| 29 Roles | Done | As you asked, Super Admin and Admin are one role, Admin, with everything. The SRS keeps them apart and keeps finance and care away from technical staff |
| 30 Themes | Done | Ten themes, three modes, gallery, management |
| 31 Animations | Done | They stop when the device or the person asks for less movement |
| 32 PWA | Done | Private data is never stored for offline use |
| 34 Database | Done | The history of voices and families is kept from version 8 on |
| 35 Security | Done | |
| 36 Reports | Done | Report builder, Excel, CSV and print to PDF |
| 37 Help centre | Done | 14 step-by-step guides with a search, questions and answers, contact and assistant |
| 42 Tests | Done | Server tests and browser walkthroughs. Real Google, Microsoft, email, YouTube and storage accounts can be tested only by you |

## The 21 advanced features (versions 14 to 16)

| Feature | State | Notes |
| --- | --- | --- |
| 1 Vocal training and pitch | Done | Exercises, pitch line while singing, points for each note, progress, next exercise, exercises for a voice. The sound never leaves the phone. It measures pitch and rhythm of single notes, not breath, colour or feeling |
| 2 SATB practice studio | Done | Each voice alone, volume, speed, loop, marks, learned, link to the sheet music. Words and pages follow the music after a leader set the times |
| 3 Performance planner | Done | Order, person, day, needs, readiness of each voice, approval by the Director of Music, files, print, evaluation |
| 4 Voice portfolio | Done | Recordings, notes, goals, feedback, history. The member decides who listens |
| 5 Sheet music | Done | PDF, zoom, highlight, notes, bookmarks, notes of the music leaders for all. Scores for single members, reading progress |
| 6 QR check-in | Done | For activities and meetings. Changing code in the hall, scan of the card, no double record, corrections, scans without internet. Statuses: present, late, excused, absent, not confirmed, not for this person |
| 7 Availability and absences | Done | Answers with a last day, reminders, who has not answered, absence requests with a decision |
| 8 Journeys | Done | Version 7. Since version 16 also purpose, budget, money, files and emergency contacts |
| 9 Approval centre | Done | One list. The decision stays on the page of each part, with its rules |
| 10 History | Done | Now also with video, document, activity and a filter |
| 11 Recognition | Done | Own reasons, badges, proposals, certificates. No ranking |
| 12 Suggestions and votes | Done | Versions 4 and 13, files since version 15 |
| 13 Mentorship | Done | Topics and skills of mentors, good matches, meetings, notes, reminders and feedback |
| 14 Service to others | Done | Projects, helpers, hours, money through Finance, result on the website |
| 15 Card and poster studio | Done | Ten occasions, three styles, five colours, four sizes, picture and PDF, approval. The logo stays as it is |
| 16 Performance insights | Done | Facts by fixed rules with their numbers. AI only writes a summary of sums. Excel and CSV |
| 17 Member card | Done | Public check, history, and a leader can stop a lost card |
| 18 Security centre | Done | For each member and for the Admin |
| 19 Backup and recovery | Done, needs the private storage | Weekly encrypted copy, test, download, notice, copies of pictures and files, list of recoveries. Records come back by hand through Neon, on purpose |
| 20 Translation desk | Done | AI draft, change by hand, check by a person |
| 21 Command centre | Done | Parts follow the role. Birthdays, announcements and budget too |

Different by your decision: Super Admin and Admin are one role, and there is no chat inside CIMS.

## Digital election and leadership module (12 phases)

| Phase | Status | What exists, and what is different |
| --- | --- | --- |
| 1 Foundation | Done | Draft, waits for approval, planned, open, closed, being checked, published, cancelled. Numbers, calendar, rules, committee. One switch for the whole module |
| 2 Offices | Done | Ten offices to start, all can be changed, sorted and switched off |
| 3 Candidates | Done | Stand or propose, texts, photo, documents, reasons, more information, withdraw. The server checks who may stand |
| 4 Profiles and campaign | Done | Side by side comparison, messages with check by the committee and reports by members |
| 5 Vote | Done | One office on each step, last look, confirmation, number of the ballot. One name or as many as seats. Second vote |
| 6 Committee | Done | Participation by voice, checks, official record, reports |
| 7 Results | Done | Seal at the end of the vote, count, recount, approval by more than half of the committee, equal votes |
| 8 Notifications | Done | In CIMS and on the phone. By email they come with the daily news email, not one email for each |
| 9 Leadership | Done | Terms, history, letter of appointment, link to roles and handover. Nobody gets a right by winning |
| 10 Reports | Done | Excel, CSV, and print to PDF |
| 11 Security | Done | Encrypted ballots without person, time or order; signed record; one ballot after the other |
| 12 Screens | Done | Countdown, steps, charts, phone, four languages, accessibility |

**What secrecy can and cannot do.** Nobody can see a vote in CIMS, also not the Admin. A person who has the database, its old copies in Neon **and** the key of the server at the same time could compare two moments. So during a vote, give the Neon and Vercel accounts to as few people as possible, and let two people know about it.
