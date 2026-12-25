# Feature register

**Tested** means automatic tests or a browser walkthrough passed on a real PostgreSQL database. On your live website only the homepage and the server check were opened. Email, Google, Microsoft and AI services were tested with simulated answers, not with your real accounts. The complete list of requirements is in `6-requirements-checklist.md`.

| Feature | Phase | Status | Needs |
| --- | --- | --- | --- |
| Website, menus, search | 1 | Tested | |
| English, French, Kinyarwanda and Kiswahili on every screen, in the first website texts and in the most important emails | 1 | Tested | Review by fluent speakers |
| Leaders correct translations in the dashboard, with an AI suggestion | 1 | Tested; AI simulated | API key for suggestions |
| Ten themes, each with light, dark and same as device; high contrast on top of every theme; 7 colour pairs for the Church year | 8 | Tested: every theme on the main pages, contrast checked | |
| Appearance page: live preview, search, categories, text size, density, sidebar, movement; the choice follows the account | 8 | Tested | |
| Theme management for the Admin: standard, on and off, own themes | 8 | Tested | |
| Grouped sidebar, group pages, breadcrumbs, linked tabs, new dashboard with charts | 8 | Tested | |
| Moving banner with editable pictures, titles, captions, buttons, order | 1 | Tested | |
| Logo, colours, sign-in and registration pictures and texts | 1 | Tested | |
| Pages, news, leadership, questions and answers | 1 | Tested | Real choir history and leaders |
| Picture library, gallery, undo of changes and deletions | 1 | Tested | S3 storage online (tested with a simulator) |
| Registration, email confirmation, approval, member numbers | 1 | Tested | SMTP for real emails |
| Google and Microsoft sign-in | 1 | Implemented; rules tested with simulated answers | Client IDs and secrets |
| Roles; the Admin runs the website and the technical side, the President leads the choir | 6 | Tested | |
| Text size buttons on every page, 90% to 150% | 6 | Tested | |
| Staff accounts, temporary passwords, two-step sign-in, sessions | 1 | Tested | |
| Contact form, inbox, newsletter sign-up | 1 | Tested | Newsletter sending is planned |
| Installable app, offline page | 1 | Tested in Chromium | Check on an iPhone and an Android phone |
| Birthdays: privacy, card, greetings, daily job, 29 February | 1–2 | Tested | Cron online |
| Four voices, each with a leader and an assistant | 8 | Tested | |
| Mixed families made by Suivi des membres: leaders, placement, fair division, history of moves, announcements | 8 | Tested | |
| Compact footer, public leaders from their accounts, member card with check-in, files, ready birthday wishes, anniversaries, approval of new names, recommended lessons | 9 | Tested; the camera with a simulated one | Try the camera on your phones |
| Social activities: proposal by a family leader, decision, private visits, result | 8 | Tested | |
| Activities, calendar, event registration | 2 | Tested | |
| Attendance, corrections asked by members, reports, CSV export | 2, 8 | Tested | |
| Committees, chairpersons and their members | 2 | Tested | |
| Tasks: assign, report progress, check, complete, reminders | 2 | Tested | |
| Meetings, attendance, minutes with approval, decisions, actions | 2 | Tested | |
| Members answer "Can you come?" for each activity | 2 | Tested | |
| Finance: income, expenses, receipts, approval, budget, export | 4 | Tested | Receipts are photos; PDF receipts are planned |
| Documents: versions, approval by a second leader, five kinds of readers, archive, list of who opened | 4 | Tested | |
| Recognition by leaders, personal milestones, ideas from the records | 4 | Tested | |
| Suggestions, concerns, complaints, prayer, welfare, safeguarding; with or without a name | 4 | Tested | The leadership decides who may read safeguarding reports |
| Polls and surveys, four question types, with or without names, results, export | 4 | Tested | Not for official elections |
| Inventory: items, requests, lending, return, repair, missing, history, export | 4 | Tested | |
| Guestbook, checked by a leader before it is public | 4 | Tested | |
| Notifications in the app, next-day reminders | 2 | Implemented; notifications tested | |
| Song list, YouTube video list (by link) | 3 | Implemented | |
| Learning materials for all voices or one voice: lessons, sheet music, recordings, lyrics, exercises, videos | 3 | Tested | Permission for each work |
| Personal goals, weekly practice plan, reminders, practice history | 3 | Tested | Daily job online |
| Quizzes with three question types, results and AI draft questions | 3 | Tested; AI simulated | API key for drafts |
| Rehearsal plan, evaluation after the rehearsal, feedback and progress of members | 3 | Tested | |
| Alumni registration, approval, directory with consent | 5 | Tested | |
| Alumni accounts and own area: details, reunions, news, directory | 5 | Tested | |
| Move a member to alumni; member rights end at once | 5 | Tested | |
| Mentorship with three steps; contacts open only after the mentor agrees | 5 | Tested | |
| Jobs, training and scholarships, checked by a leader | 5 | Tested | |
| Support records, alumni numbers, export | 5 | Tested | |
| History timeline; each moment needs a source | 5 | Tested | The real history of the choir |
| Certificates in four languages, for one or many people, printable, public check, withdrawal | 5 | Tested | Names of the people who sign |
| Leadership handover; open work moves to the new leader | 5 | Tested | |
| Annual, activity and committee reports for printing | 5 | Tested | Texts written by leaders |
| AI services in the dashboard, website assistant, 19 assistants, limits, own saved answers | 6 | Implemented; tested with simulated answers | API key |
| Automation Centre: 30 automations, switches, settings, history, run again, drafts with approval | 7 | Tested | CRON_SECRET; email for messages to guests |
| Developer page: health, own style, API list | 6 | Tested | |
| Each person chooses which notices to receive | 6 | Tested | |
| Upload to YouTube in parts, continue after a broken connection | 8 | Tested with a stand-in for Google, not yet with a real channel | Google project; YouTube check for public uploads |
| Private videos for members, a voice, a family, leaders or chosen people | 8 | Tested with a stand-in for the storage, not yet with a real bucket | Cloudflare R2 or another S3 bucket |
| Offices of the choir, also own offices with their own permissions | 7 | Tested | |
| Follow-up of members: absences, contacts, reminders | 7 | Tested | |
| Journeys: people, vehicles, rooms, timetable, checklist, reminders | 8 | Tested | |
| Form builder with up to three deciding roles, also for visitors | 8 | Tested | |
| Checklist for each activity | 8 | Tested | |
| One search for the dashboard; download of the own data | 8 | Tested | |
| Any other social media: the Admin adds a name and a link, shown in the footer | 10 | Tested | |
| Report builder: columns, dates, filters, counting, saved and shared reports | 10 | Tested | |
| Every list also as a real Excel file | 10 | Tested | |
| Email texts that the Admin changes, in four languages; daily news by email | 10 | Tested without a real mail server | SMTP |
| Notifications on the phone or computer when CIMS is closed | 10 | The encryption and the sending are tested. Not yet tested with a real phone | The person turns it on; an iPhone needs the installed app |
| Maintenance: only the Admin can use CIMS | 10 | Tested | |
| Help Centre with 14 step-by-step guides and a search | 10 | Tested | |
| Several changing pictures on the homepage banner, sign-in and registration pages | 11 | Tested | |
| Contact page with office, opening times, map button and rehearsal times | 11 | Tested. The map of Google was not loaded in the test | Your real map links |
| Visitors see a part; downloads only for approved members who are signed in | 11 | Tested | |
| Questions about the documents, with the passages as proof | 11 | Search and permissions tested; the AI answer with a stand-in | An AI key. Without it, the passages are shown |
| Automations that leaders make on the screen, with a preview | 11 | Tested | CRON_SECRET |
| Livestream page: next, live now, watch again | 11 | Tested without a real livestream | A YouTube channel that may stream live |
| Page texts of leaders that wait for the Admin | 11 | Tested | |
| Own menu, own links, own video groups | 11 | Tested | |
| Free times of members, own order of the dashboard | 11 | Tested | |
| Applications: Under review and Archived | 11 | Tested | |
| Comparison of the finance records with the bank, mobile money or cash | 11 | Tested | |
| Activity types retreat, competition and celebration | 12 | Tested | |
| Evaluation of every activity by the people who were there, without names, and by the leaders | 12 | Tested | |
| Categories of tasks | 12 | Tested | |
| Receipts as PDF | 12 | Tested | |
| A file as an answer in a form of members | 12 | Tested | |
| Summaries of documents: AI writes, a leader checks | 12 | Tested with a stand-in for the AI | An AI key. You can also write the summary yourself |
| Skills and preparation help for each song, shown in the rehearsal plan | 12 | Tested | |
| Estimated cost of the AI services | 12 | Tested | The price from the list of the service |
| Backup of the records, for the Admin | 12 | Tested | |
| Drafts for the report of the day and of the year | 12 | Tested | CRON_SECRET. The report of the day starts turned off |
| Videos in groups, with Special Events in the menu | 12 | Tested | |
| Elections: offices, dates, committee, candidates, campaign, secret vote, check, result, second vote | 13 | Tested, also many votes at the same time | A second leader must record that the choir approved the rules |
| Leaders of today and earlier teams, letter of appointment | 13 | Tested | |
| Accessibility icon: size, movement, contrast, letters, space, links, pointer, reading line, no colours, reading aloud | 13 | Tested. Reading aloud was not heard in the test | A voice for the language on the phone or computer |
| Test email and the list "Before the opening" | 13 | Tested without a real mail server | SMTP |
| Vocal training: exercises, pitch line, points, progress, exercises for one voice | 14 | Tested with a constant test tone in the browser | A phone or computer with a microphone |
| Practice studio: each voice alone or together, speed, loop, own marks | 14 | Tested | Recordings of the choir with the song and the voice |
| Voice portfolio with feedback, sheet music with own notes, performance planner | 14 | Tested | PDF scores that the choir may use |
| Longer absences, last day to answer, check-in with a changing code in the hall, scans without internet | 14 | Tested. The camera was not tested on a real phone |  |
| Command centre, approval centre, performance insights with proof | 14 | Tested. The AI summary only with a test service | GEMINI key or another AI key |
| Proposals for recognition, meetings of mentor and mentee, history with video, document and activity | 14 | Tested |  |
| Service to others, with a page on the website and a link to finance | 14 | Tested |  |
| Card and poster studio with picture and PDF | 14 | Tested |  |
| Public check of a member card | 14 | Tested |  |
| Security centre, last sign-ins, sign out on other devices | 14 | Tested |  |
| Backup and recovery: weekly encrypted copy, test, download | 14 | Tested with a test storage | The private S3 storage |
| Translation desk with check by a person | 14 | Tested. The AI draft was not tested with a real AI service | An AI key |
| Rhythm in vocal training, words and score pages that follow the music, songs by difficulty | 15 | Tested with test sounds, not with a real singer | A music leader sets the times once |
| Sheet music for single members, with reading progress | 15 | Tested |  |
| Own reasons with badges, certificate from a recognition | 15 | Tested |  |
| File with a suggestion or request, also without a name | 15 | Tested |  |
| Feedback at the end of a mentorship, more topics | 15 | Tested |  |
| Statuses Not confirmed and Not for this person | 15 | Tested |  |
| Insights as Excel and CSV, birthdays, announcements and budget in the command centre | 15 | Tested |  |
| History of the member card, stop a lost card | 15 | Tested |  |
| Copies of pictures and files, bring back missing files, list of recoveries | 15 | Tested with a test storage | The private S3 storage |
| Footer with letter circles, own colours and movement | 15 | Tested |  |
| Journeys with purpose, budget, money from Finance, files and emergency contacts | 16 | Tested | The treasurer chooses the journey in the finance record |
| Check-in at meetings with a changing code or the member card | 16 | Tested. The camera was not tested on a real phone | |
| Mentors choose topics, skills and places; good matches with reasons | 16 | Tested | Mentors fill in their alumni details |
| Running notice bar, round social media icons, changing pictures on the homepage, sign-in and registration pages | 16.1 | Tested | |
| Name and portfolio of the developer in the footer; the download message shows only after a click | 16.2 | Tested | |
| Member information: one link for everybody, photo needed, reminder, QR code, WhatsApp, announcement on the website; answers without an account wait for a leader | 17 | Tested | |
| Complete list of the members with photos as PDF (cards or short list) and Excel, also one voice, one family or one person | 17 | Tested | |
| Plans for a day, a week or a month in four languages, as PDF, Excel and CSV | 17 | Tested. AI words with a stand-in for the service | A free Gemini or Groq key for the AI words |
| Button in news and announcements, for own forms and for Google Forms | 17 | Tested | |
| Development passport with timeline and PDF | 17 | Tested | |
| Forecast of attendance, voices, songs and clashes, with the reason for each hint | 17 | Tested. It is simple arithmetic, not AI | Attendance of four complete months |
| The choir as a map: leaders, voices, mixed families, committees | 17 | Tested | |
| Heritage archive, international network with world map, research, performance languages, global choir; accepted entries can go on the website | 17 | Tested | Real entries, permission for each work |
| Compositions with versions, audio production with measurement in the browser, concert production | 17 | Tested with test sounds, not with a real microphone | Files up to 4 MB; private storage |
| Goals and risks, green choir, venues and bookings without double use, inclusive participation | 17 | Tested | |
| Virtual rehearsal room in 3D or as a simple picture: four voices, conductor, beat, words for everybody, recordings, attendance and opinions without names | 18 | Tested with four browsers | VR headset is prepared, but was never tried with a real one |
| Work without internet: encrypted copy on the phone, answers, practice and attendance are sent later; two different answers wait for a person | 18 | Tested in the browser without internet | Each member presses "Prepare this phone" once |
| 13 AI agents. They read only what the person may see, and only propose drafts | 18 | Tested with a stand-in for the service | A free Gemini or Groq key |
| Connections: keys with limits, API version 1, signed webhooks, log, guide for developers | 18 | Tested | |
| Warning on the dashboard of the Admin when the registration is closed | 18 | Tested | |
| Background pictures of the homepage, sign-in and registration pages: up to 20 for each, 3 to 5 seconds, movement, fade and ripple. The words stay | 18.1 | Tested | |
| Photo gallery with symbols for full view, details and download. Each photo has title, caption, description, date, place and photographer | 18.1 | Tested | Fill in the information of older photos |
| Simple forms: no web address, button address or map link. CIMS makes the address, the summary and the date. A pasted link becomes a link or a button. Buttons for bold, heading and list | 18.2 | Tested | |
| Update with a double click on "Update CIMS" | 18.2 | Tested with PowerShell 7 on Linux | |
| Five official documents: written part by part, open points, approval by a second leader, editions, PDF, page for visitors | 19.0 | Tested | The leaders decide the open points |
| Brand centre, uniform centre, governance centre: files, rules, offices, appointments, declarations of interests | 19.0 | Tested | Add the first entries |
| Yearly plan with ten pillars, reviews and a risk map | 19.0 | Tested | |
| Institutional knowledge: keywords and numbers for documents | 19.0 | Tested | |
| Five pillars on the homepage and on Motto and Values | 19.0 | Tested | |
| Vocal academy and leadership academy: courses, lessons, exercises checked by a teacher, verification, certificate | 20.0 | Tested | Read the example courses and open them |
| Musical Excellence Centre: goals, song targets, reviews, private personal plans, report as PDF | 20.0 | Tested | |
| Annual Music Production Centre: board with eight steps, permissions, approval by a second leader, albums | 20.0 | Tested | |
| Family Day Centre: programme, preparation, games, mixed teams, invitation of former members | 21.0 | Tested | |
| Alumni Legacy Centre with a public page; publication only with the consent of the person | 21.0 | Tested | Add the first memories |
| Community Service Centre: community, steps, helpers needed, consent for pictures, report as PDF | 21.0 | Tested | |
| Wellness and belonging: companion and steps for new members, good news, ideas | 21.0 | Tested | Choose companions |
| Recognition: numbers, coming milestones, courses and hours of service, former members | 21.0 | Tested | |
| Homepage: "Important now" with the most urgent updates first, service projects, official documents, words of guests | 22.0 | Tested | |
| Finance reports for members, approved by a second leader | 22.0 | Tested | Real money records |
| Scorecard of the choir by month, quarter and year, with the source of each number | 22.0 | Tested | |
| My participation, and the whole choir without names | 22.0 | Tested | |
| Risks and incidents; feedback and improvement; responsible person for private requests | 22.0 | Tested | |
| Handover in eight steps with confirmation of the new leader and PDF | 22.0 | Tested | |
| Media centre: calendar, check by a second person, planned publication, text for social media | 23.0 | Tested | Posting to social networks is done by hand |
| Signature concert: one page for all work, public page | 23.0 | Tested | No ticket sale |
| Choir exchange with partner choirs | 23.0 | Tested | Real partner choirs |
| Magazine and heritage book: articles, consent, website and PDF | 23.0 | Tested | First articles |
| Our journey in numbers: approved numbers with their source | 23.0 | Tested | Approve the first numbers |
| Sponsors: packages, offers, agreements, promises, money from Finance, reminder | 23.0 | Tested | Real sponsors |
| Year planner: day, week, month, year, list; filters; church days and public holidays; clashes; preparation | 24.0 | Tested | |
| Repeat an activity every week, copy a year as drafts, file for the phone, year on paper | 24.0 | Tested | Phone file on a real phone |
| Reminders: clashes, next year, handover, private requests that wait | 24.0 | Tested | |
| Storage: space used, steps, test, move of files to a private storage, removal of deleted pictures, warnings | 24.1 | Tested with a stand-in for the storage, not yet with a real Cloudflare account | A private S3 storage |
| Ready to start? What is still missing, with links | 24.1 | Tested | |
| Up to three developers in the footer, each with a portfolio | 24.2 | Tested | |
| Gallery in groups: one title, date, place and description for all pictures of an event | 24.2 | Tested | |
| The whole logo without its empty white edge, also on PDF papers | 24.2 | Tested | |
| Stronger movement of the pictures on the homepage, sign-in and registration pages | 24.2 | Tested | A computer that shows few animations gets a soft fade, until the visitor presses play |
| Short film on the homepage: own video, film from pictures, or YouTube | 24.2 | Own video and pictures tested in Chromium; the YouTube film not yet tested with the real YouTube | Chrome or Edge makes the film. iPhone not yet tested |

## Not in this version

- Sound between singers in the virtual rehearsal room. Over the internet the voices would arrive too late to sing together. For speaking, open a call (Google Meet or another service) from the room.
- A payment service, and automatic reading from other systems. Other systems can read approved data from CIMS.
- Several people who type in the same text at the same moment. CIMS keeps every version and warns before one change overwrites another.
- Automatic mixing or repairing of recordings.

- Judging breath, colour of the voice, words or feeling. Vocal training measures the pitch and the start of single notes.
- Bringing records back with one button. The steps use Neon, so nothing is overwritten by mistake. Missing pictures and files can come back with one button.

An unlisted YouTube link is not private.

## Choices made where the two documents differ

- The Version 5.0 prompt decides: FastAPI with SQLAlchemy, not Prisma and Next.js server code.
- No internal chat or member-to-member messages.
- The menu follows your homepage picture, with the Alumni Portal.
