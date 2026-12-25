# Institutional programme

This page compares the 28 improvements and the 5 official documents of the institutional prompt with CIMS, and shows what comes next. The prompt asks for six phases. Version 19.0 is phase 1. Version 20.0 is phase 2. Version 21.0 is phase 3. Version 22.0 is phase 4. Version 23.0 is phase 5. Version 24.0 is phase 6, the last one.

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
| 14 | Leadership handover | Done in 22.0 | Documents and tools, Leadership handover: eight steps, the new leader confirms, report as PDF | 4 |
| 15 | Financial transparency | Done in 22.0 | Our institution, Money, openly: report of a month, quarter or year, approved by a second leader | 4 |
| 16 | Media and public relations | Done in 23.0 | Our institution, Media and public relations: calendar, second person, planned publication. Posts to social networks are copied by hand | 5 |
| 17 | Annual signature concert | Done in 23.0 | Performance and creation, Signature concert; public page `/signature-concert`. CIMS sells no tickets | 5 |
| 18 | Choir exchange | Done in 23.0 | Heritage and partners, Choir exchange; public page `/exchange` | 5 |
| 19 | Heritage publication | Done in 23.0 | Heritage and partners, Magazine and heritage book; public page `/publications`, PDF | 5 |
| 20 | Performance scorecard | Done in 22.0 | Command centre, Scorecard: month, quarter, year, compared with the time before, PDF | 4 |
| 21 | Engagement index | Done in 22.0 | My choir, My participation: own year, and the whole choir without names | 4 |
| 22 | Annual activity planner | Done in 24.0 | Activities, Year planner: day, week, month, year and list; clashes; what is still to prepare; repeated activities; copy of a year; phone calendar; year on paper | 6 |
| 23 | Knowledge centre | Done in 19.0 | Documents and tools, Institutional knowledge | 1 |
| 24 | Digital recognition | Done in 21.0 | My choir, Recognition: numbers, milestones, more reasons, former members | 3 |
| 25 | Public statistics | Done in 23.0 | Website, Our journey in numbers; public page `/numbers` | 5 |
| 26 | Risk management | Done in 22.0 | Our institution, Risks and incidents | 4 |
| 27 | Feedback and evaluation | Done in 22.0 | My choir, Feedback and improvement; private requests get a responsible person | 4 |
| 28 | Sponsorship and partners | Done in 23.0 | Finance and reports, Sponsors and partners; public page `/sponsors` | 5 |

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

## How to start with phase 4

1. **Money, openly.** The Treasurer opens **Our institution**, **Money, openly**, and presses **Write a report**. CIMS adds up the approved records. The Treasurer explains them, without names of people, and presses **Send for approval**. Another leader approves. Then the leaders, or all members, can read it.
2. **Scorecard.** Open **Command centre**, **Scorecard**. Press **Where does this number come from?** under a number. "–" means that nothing was recorded, not zero.
3. **Risks and incidents.** Every member can report an incident. Only the leaders see it. A leader writes down risks with steps and a date for the next check. Risks from 19.0 to 21.0 moved here by themselves.
4. **Feedback and improvement.** Members propose, leaders answer, and "What changed?" shows the result. Under **Feedback and care**, a private request now has a subject, a responsible person and a result. The responsible person must already have the right to read it.
5. **Handover.** The new leader presses **I have received everything**. The leaders still close the old access themselves under Staff accounts.

There is no list that ranks members. Percentages of small groups are hidden. An absence has many reasons.

## Test report for phase 4

| What was tested | Result |
| --- | --- |
| All automatic server tests (182) | Passed |
| Finance report: written by the Treasurer, approved by the President, read by a member, in the browser | Passed |
| The writer cannot approve the own report; a member does not see the details of the finance team | Passed |
| An incident of a member, a risk with steps, a private request with a responsible person | Passed in the browser |
| Handover confirmed by the new leader; PDF in Kinyarwanda; scorecard PDF in French | Passed |
| The order of the updates on the homepage | Passed |
| New pages at 360, 390 and 1400 pixels, in Kinyarwanda, French and English | No page is too wide |
| Accessibility check (axe, WCAG 2.1 A and AA) | One problem found and repaired |

Not tested: real money records of the choir, real phones, and a live Mass on the homepage with a real link.

## How to start with phase 5

1. **Numbers.** Open **Website**, **Our journey in numbers**. Look at each number and its source, then press **Approve**. Visitors see the approved number. When the real number grows, CIMS asks for a new approval. An own number, for example the years since 1968, needs a second leader.
2. **Media.** Press **Prepare a publication**, choose the day, and press **Send to the leaders**. Another leader ticks the check, presses **Accept** and then **Publish on the website**. A later day is possible. For social networks, press **Copy the text for social media** and paste it yourself.
3. **Signature concert.** First add the concert under **Programme**, **Manage activities**. Then press **Plan the concert of the year** and choose that activity. Choose the same activity in Concert production, Venues, Media and Sponsors: the concert page then shows all of it.
4. **Magazine.** Press **Start a new edition**. Members press **Write an article or story**. A story is printed only when the person agreed, or when no person is named. Another leader accepts the edition. Then press **Show on the website**.
5. **Exchange.** First add the partner choir under **International network**. Then propose the exchange. Members ask to take part, and a leader answers.
6. **Sponsors.** Add the sponsor, then the offer, then the agreement with its last day. Another leader accepts the agreement. The Treasurer chooses the agreement when writing the income in Finance. A sponsor is named on the website only with a clear yes.

The President and the Admin may approve their own entries. Everybody else needs a second person.

## Test report for phase 5

| What was tested | Result |
| --- | --- |
| All automatic server tests (188) | Passed |
| Publication: written by one leader, checked and published by another, planned for a later day, taken back | Passed |
| A text that changes after the approval must be read again | Passed |
| Magazine with and without the consent of the person; website and PDF | Passed |
| Signature concert joins venue, stage, media and sponsors; members do not see the budget or the sponsors | Passed |
| Sponsor money comes only from approved records of Finance, and only people with access to Finance see it | Passed |
| Public numbers change only after an approval | Passed |
| New pages at 360, 390, 768 and 1400 pixels, in Kinyarwanda, Kiswahili, French and English | No page is too wide |
| Accessibility check (axe, WCAG 2.1 A and AA) | No problem found |

Not tested: real phones, a real print of the magazine, and a real sponsor.

## How to start with phase 6

1. Open **Activities**, **Year planner**. Church days and public holidays of Rwanda are already there. The two Muslim holidays follow the moon; add them when they are announced.
2. Press **Repeat every week** for the rehearsals: choose the days, the time, the first and the last day. Look at the drafts, or tick **Publish now**. Members get one message, not one for each date.
3. Press **Copy a year** to bring the activities of this year into the next one as drafts. Check each date, then press **Publish**.
4. Press **Add an activity**. CIMS says at once when it does not fit: the same people, the same place or the same responsible person at the same time, or a celebration on Good Friday, Ash Wednesday or 7 April. It is a warning. The leader decides.
5. Read **Still to prepare**: it names what is missing for each activity of the next 45 days.
6. Everybody can take the calendar to the phone, or print the year. The paper shows no birthdays, meetings or deadlines.

A member sees the activities for everybody, for the own voice and for the own family. Drafts, clashes and preparation are only for leaders who may manage activities. The planner keeps no second calendar: a date is changed in its own place.

New automations: activities at the same time (weekly), plan the next year (October to December), handover of an office, and private requests that wait (only a number, never the text).

## Test report for phase 6

| What was tested | Result |
| --- | --- |
| All automatic server tests (194) | Passed |
| Easter and the days around it in several years | Passed |
| Each person sees only the own part; drafts and clashes stay with the leaders | Passed |
| Clashes: same people, same place, day of silence; two voices in two halls do not clash | Passed |
| Repeat, publish, copy of a year, phone file, year on paper in four languages | Passed |
| The five views at 360, 390, 768 and 1400 pixels, in Kinyarwanda, Kiswahili, French and English | No page is too wide |
| Accessibility check (axe, WCAG 2.1 A and AA) | No problem found |

Not tested: the phone file on a real phone.

## The whole programme

All 28 improvements and the five documents are now built and tested. **Built does not mean decided.** These things are in the hands of the leaders:

- Fill the open points of the five official documents, and approve them. A person who knows the law must read the constitution.
- Write the real content: goals, risks, sponsors, courses, memories, numbers.
- Check the Kinyarwanda and Kiswahili texts with a fluent speaker.
- Set up email, a private file storage and an AI key, if they are wanted.

CIMS does not do these things: post to social networks by itself, sell tickets, receive payments, and send private messages between members.
