# Institutional programme

This page compares the 28 improvements and the 5 official documents of the institutional prompt with CIMS, and shows what comes next. The prompt asks for six phases. Version 19.0 is phase 1. Version 20.0 is phase 2. Version 21.0 is phase 3.

**Done** means: built and tested. **Partly** means: a first form exists from an earlier version, and the missing points are named. Nothing is called done before it is tested.

| No. | Improvement | State | Where in CIMS, and what is missing | Phase |
| --- | --- | --- | --- | --- |
| 1 | Identity guide | Done in 19.0 | Our institution, Brand and identity | 1 |
| 2 | Institutional profile | Done in 19.0 | Our institution, Official documents. The leaders must decide the open points | 1 |
| 3 | Uniform and appearance | Done in 19.0 | Our institution, Uniform and appearance; the store stays in Inventory | 1 |
| 4 | Musical excellence programme | Done in 20.0 | Music, Musical excellence: goals, song targets, reviews, private personal plans, report of the year | 2 |
| 5 | Vocal development academy | Done in 20.0 | Music, Vocal academy: courses for each voice, exercises, a teacher who checks, certificate | 2 |
| 6 | Leadership training | Done in 20.0 | Our institution, Leadership academy | 2 |
| 7 | Annual music production | Done in 20.0 | Performance and creation, Music production: plan of the year, steps, permissions, albums | 2 |
| 8 | Family day | Done in 21.0 | Activities, Family Day: programme, preparation, games, mixed teams, invitation of former members | 3 |
| 9 | Alumni legacy | Done in 21.0 | Alumni and mentoring, Alumni legacy; public page `/legacy` | 3 |
| 10 | Community service | Done in 21.0 | Activities, Community service: community, steps, helpers, report as PDF | 3 |
| 11 | Wellness and belonging | Done in 21.0 | My choir, Wellness and belonging: companion for new members, good news, ideas | 3 |
| 12 | Leadership and governance | Done in 19.0 | Our institution, Leadership and governance | 1 |
| 13 | Annual strategic planning | Done in 19.0 | Plans and places, Goals and strategy | 1 |
| 14 | Leadership handover | Partly | The handover checklist exists. A printed transition report is missing | 4 |
| 15 | Financial transparency | Partly | Money records with approval exist. A simple report for members is missing | 4 |
| 16 | Media and public relations | Partly | News, posters and notices exist. A content calendar with approval is missing | 5 |
| 17 | Annual signature concert | Partly | The performance planner exists. The project of the year is missing | 5 |
| 18 | Choir exchange | Partly | The network of choirs and travel exist. Exchange projects are missing | 5 |
| 19 | Heritage publication | Partly | History and the heritage archive exist. A printed book is missing | 5 |
| 20 | Performance scorecard | Partly | Insights exist. One scorecard is missing | 4 |
| 21 | Engagement index | Partly | Attendance and follow-up exist. A private index with a clear formula is missing | 4 |
| 22 | Annual activity planner | Partly | Plans and the calendar exist. The full year with clashes is missing | 6 |
| 23 | Knowledge centre | Done in 19.0 | Documents and tools, Institutional knowledge | 1 |
| 24 | Digital recognition | Done in 21.0 | My choir, Recognition: numbers, milestones, more reasons, former members | 3 |
| 25 | Public statistics | Partly | Counts on the website exist. A page with approved numbers is missing | 5 |
| 26 | Risk management | Partly | The risk register and the risk map exist since 19.0. The rest follows in phase 4 | 4 |
| 27 | Feedback and evaluation | Partly | Polls, forms and messages to the leaders exist. An evaluation after each activity is missing | 4 |
| 28 | Sponsorship and partners | Partly | Partners and forms exist. Agreements with dates and results are missing | 5 |

## The five official documents

CIMS holds a first text for each document: profile, strategic plan, constitution, music policy, and welfare and conduct policy. These texts are **proposals**. They are not rules of the choir until the leaders approve them.

1. Open **Our institution**, then **Official documents**, and choose a document.
2. Press **Write**. Words in square brackets, for example `[number]`, are points that only the leaders can decide. Replace them.
3. Press **Send for approval**. CIMS refuses while a point is open.
4. A second leader reads the document and presses **Approve** or **Return**. Nobody approves an own text.
5. Members can now read the edition, save it as PDF and find it in Institutional knowledge.
6. If visitors may read it too, press **Show to visitors**. Read the names once more first.

A later change makes a new draft. The approved edition stays until the next one is approved, and old editions stay readable.

Ask a person who knows the law of Rwanda to read the constitution and the part about personal data before the choir adopts them. The approval in CIMS does not replace a decision of the general assembly.

The text of a document stays in the language in which the leaders write it. The menus around it are in four languages.

## Test report for phase 1

| What was tested | Result |
| --- | --- |
| All automatic server tests (165) | Passed |
| Write, send, refuse with open points, approve by a second person, show and hide, old editions, PDF | Passed in the browser and on the server |
| A visitor cannot open a document that is not published | Passed |
| New pages at 360, 390 and 1500 pixels, in English, Kinyarwanda and Kiswahili | No page is too wide |
| Accessibility check (axe, WCAG 2.1 A and AA) of the new pages | No problem found |
| Update from 18.2 to 19.0 with the update file | Passed with PowerShell 7 on Linux |

Not tested: real phones, real singers, and the law in the constitution. Kinyarwanda and Kiswahili need a check by a fluent speaker.

## How to start with phase 2

1. The Director of Music opens **Music**, then **Vocal academy**, and presses **Add the example courses**. They are drafts. Read them, change them, then press **Open the course**.
2. The President or Vice President does the same in **Our institution**, then **Leadership academy**.
3. A member presses **Take part**, reads a lesson and writes an answer. The teacher answers under **Learners**.
4. When all lessons are finished, the teacher confirms the course. After that, a person who may issue certificates presses **Issue the certificate**.
5. In **Music production**, first plan the year, then add songs. A song can be approved only with a permission and by another leader. The President and the Admin may approve their own entry.

Nobody is ranked. A learner sees only the own results. A personal plan is read only by the person and the music leaders. The numbers of the voices are for music leaders, and never show one person.

## Test report for phase 2

| What was tested | Result |
| --- | --- |
| All automatic server tests (169) | Passed |
| Course from draft to certificate with three accounts, in the browser | Passed |
| Song on the board: refused without permission and for the same leader, accepted for a second leader | Passed |
| A personal plan stays hidden from other members, lists and the activity log | Passed |
| New pages at 360, 390 and 1450 pixels, in English, French and Kinyarwanda | No page is too wide |
| Accessibility check (axe, WCAG 2.1 A and AA) | No problem found |

Not tested: real singers and real phones, and videos of YouTube inside a lesson. A teacher of singing must read the example courses before they are opened.

## How to start with phase 3

1. **New members.** Suivi des membres opens **My choir**, then **Wellness and belonging**. If the choir has just started with CIMS, press **Everybody here knows the choir** once. After that, choose a **Companion** for each new member.
2. **Family Day.** First add the activity under **Programme**, **Manage activities**. Then open **Activities**, **Family Day**, and press **Plan a Family Day**. When members have said that they come, press **Make mixed teams**.
3. **Community service.** Write the community and the number of people, never names. A picture can be used only after a leader confirms that the people in it agreed.
4. **Alumni legacy.** A memory is public only when the person agreed and a leader shows it on the website.

A family leader helps the new members of the own family. A voice leader does not get this list. Requests for welfare stay in their own private place; the page shows only a number, and only to the people who may read them.

## Test report for phase 3

| What was tested | Result |
| --- | --- |
| All automatic server tests (175) | Passed |
| Family Day: plan, answers of eight people, mixed teams, proposal of a game, in the browser | Passed |
| Teams are fair: each voice is spread, with a difference of one person at most (24, 23 and 9 people) | Passed |
| Welcome path with three accounts; other members cannot see it | Passed |
| A memory without consent cannot be published, and disappears when the consent is taken back | Passed |
| New pages at 360, 390 and 1400 pixels, in English, Kinyarwanda and Kiswahili | No page is too wide |
| Accessibility check (axe, WCAG 2.1 A and AA) | No problem found |

Not tested: real phones and a real invitation to former members.
