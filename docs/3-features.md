# Feature register

**Tested** means automatic tests or a browser walkthrough passed on a real PostgreSQL database. Nothing has been tested on your live Vercel, Neon, email, Google, Microsoft or AI accounts, because they do not exist yet.

| Feature | Phase | Status | Needs |
| --- | --- | --- | --- |
| Website, menus, search, 4 interface languages, light and dark | 1 | Tested | Review of translations |
| Moving banner with editable pictures, titles, captions, buttons, order | 1 | Tested | |
| Logo, colours, sign-in and registration pictures and texts | 1 | Tested | |
| Pages, news, leadership, questions and answers | 1 | Tested | Real choir history and leaders |
| Picture library, gallery, undo of changes and deletions | 1 | Tested | S3 storage online (tested with a simulator) |
| Registration, email confirmation, approval, member numbers | 1 | Tested | SMTP for real emails |
| Google and Microsoft sign-in | 1 | Implemented; rules tested with simulated answers | Client IDs and secrets |
| Roles; equal control for Admin and President | 1 | Tested | |
| Staff accounts, temporary passwords, two-step sign-in, sessions | 1 | Tested | |
| Contact form, inbox, newsletter sign-up | 1 | Tested | Newsletter sending is planned |
| Installable app, offline page | 1 | Tested in Chromium | Check on an iPhone and an Android phone |
| Birthdays: privacy, card, greetings, daily job, 29 February | 1–2 | Tested | Cron online |
| Choir families, activities, calendar, event registration | 2 | Tested | |
| Attendance, member and attendance reports, CSV export | 2 | Tested | |
| Committees, chairpersons and their members | 2 | Tested | |
| Tasks: assign, report progress, check, complete, reminders | 2 | Tested | |
| Meetings, attendance, minutes with approval, decisions, actions | 2 | Tested | |
| Members answer "Can you come?" for each activity | 2 | Tested | |
| Finance: income, expenses, receipts, approval, budget, export | 4 | Tested | Receipts are photos; PDF receipts are planned |
| Notifications in the app, next-day reminders | 2 | Implemented; notifications tested | |
| Song list, YouTube video list (by link) | 3 | Implemented | |
| Alumni registration, approval, directory with consent | 5 | Tested | |
| AI services in the dashboard, website assistant, 10 assistants, limits | 6 | Implemented; tested with simulated answers | API key |

## Planned, not in this version

- **Phase 2:** family practice resources
- **Phase 3:** sheet music and recordings for members, SATB lessons, practice planner, quizzes, evaluations
- **Phase 4:** inventory, document centre with approvals, welfare, recognition, polls and surveys
- **Phase 5:** alumni dashboard, mentorship matching, history timeline, certificates, leadership handover
- **Phase 6:** remaining AI assistants (documents, reports, feedback analysis, history)
- **Phase 7:** Automation Centre with editable workflows
- **Phase 8:** YouTube upload from CIMS, private videos, travel planning, livestream

Private videos are not available. An unlisted YouTube link is not private.

## Choices made where the two documents differ

- The Version 5.0 prompt decides: FastAPI with SQLAlchemy, not Prisma and Next.js server code.
- No internal chat or member-to-member messages.
- The menu follows your homepage picture, with the Alumni Portal.
