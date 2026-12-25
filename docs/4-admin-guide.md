# Guide for Admin and President

## Who does what

| | Admin | President |
| --- | --- | --- |
| Design, banner, logo, pages, sign-in pictures, themes | yes | no |
| AI keys, Developer page, own style rules | yes | no |
| News, questions and answers, pictures, songs, translations | yes | yes |
| System settings, activity log, Automation Centre | yes | yes |
| Members, voices, families, activities, attendance, committees, meetings, documents | yes | yes |
| Finance, private requests, inventory, alumni, certificates, handover, reports | yes | yes |
| Staff accounts | everybody | leaders and members, but not an Admin |

- There is no separate Super Admin since version 8.1. Every former Super Admin is an Admin.
- **An Admin opens everything, also money and private requests.** Give this role only to people whom you trust completely, and turn on two-step sign-in.
- For a helper who works only on the website, press **Add an office** and choose only the technical permissions.
- Nobody can give a role, or a new password, to a person who can do more. This stops one account from opening everything.
- Only an Admin can change what the role President may do. One active Admin must always stay.
- If the password is lost, run `python -m app.cli reset EMAIL` in the backend folder.
- A safety report about the President reaches only the Admin.

## The offices of the choir

| Office | What the person can do |
| --- | --- |
| Admin | Everything in CIMS |
| President | Everything about the choir |
| Vice President | Members, activities, documents, care, reports. Sees finance but does not approve it |
| Secretary | Members, news, meetings and minutes, documents, journeys, forms |
| Treasurer | Records income, expenses and budgets. The President approves |
| Member Follow-up (Suivi des membres) | Applications, **mixed families**, social activities, attendance, absences, contacts, birthdays, care |
| Director of Music (Maestro) | **The four voices and their leaders**, songs, lessons, rehearsals, videos, attendance |
| Alumni Coordinator | Alumni records, reunions, mentorship, news and activities |
| Vocal Section Leaders (Soprano, Alto, Tenor, Bass) | Their own voice: attendance, progress in music, announcements |
| Choir Family Leaders | Their own mixed family: activities, attendance of these activities, announcements |

Another office, for example Protocol, Logistics or Vice Secretary: open **Staff accounts and roles > What each role can do** and press **Add an office**. Start with the permissions of a similar office, then change them. After that, give the office to a person under **Accounts**.

**Follow-up of members** shows who was absent two times in a row or at half of the last activities. An excused absence does not count. Notes are short and respectful, because the member can read them, and they are deleted after a year.

## Voices and families: two different things

- A **voice** (Soprano, Alto, Tenor, Bass) is for singing. The Director of Music leads the four voices.
- A **family** is for living together. It is mixed: it has members of every voice. Suivi des membres makes the families.
- Every member can have one voice and one family. Changing one never changes the other.

How to start, as **Suivi des membres** or **President**:

1. Open **Members and families > Choir families** and press **Add family**. Write the name and choose a leader and an assistant. They get the role by themselves.
2. Open **Place members**. Press **Propose for those without a family**. CIMS shows a fair division with every voice in every family. Nothing changes until you press **Accept this division**.
3. To move one person, tick the name, choose the family and press **Move**. **History of moves** keeps every change.

A family leader can write announcements, propose an activity and ask for a follow-up of a member. **Social activities** shows the proposals to accept or refuse. Use **Private** for a hospital visit or a loss: only this office and the coordinator see it.

A member who thinks that the attendance is wrong opens **Events and rehearsals > Past** and presses **Explain or correct my attendance**. The leader of the voice, or of the family for a family activity, decides under **Attendance**.

## The public Leadership page

- The President, Vice President, Directors of Music (there can be two or more), Secretary and Treasurer appear **by themselves** under **Our Choir > Choir Leadership**: photo, name, office, voice and own words. Email and phone never appear.
- A person appears only after somebody writes the **real name** in **Staff accounts and roles**. An account that is still called "President" or "Secretary" stays hidden.
- Each leader adds the photo and a few words in **My profile**, and can hide the photo.
- Another leader: the Admin or the President opens **Staff accounts and roles > Edit** and chooses **On the public Leadership page: Yes, always**. **No** hides a person.
- Leaders of earlier years, or people without an account, are added under **Website > Leadership page**.

## Footer

The Admin opens **Design and banner > Contact and social links**. Links to Facebook, YouTube, Instagram, TikTok, WhatsApp, X and LinkedIn appear under the logo. An empty link stays hidden. **Place of rehearsal** and its **map link** appear under Stay Connected.

## Admin accounts are hidden

Only an Admin sees accounts with the role Admin. They are not in the lists of members, not counted, and do not get attendance or invitations. An Admin who also sings needs a second, ordinary account. The activity log still shows what an Admin changed.

## Member card and check-in

Every member has a card with a QR code under **My choir > Member card**. At a rehearsal, open **Attendance > Open sheet > Scan cards**, and allow the camera. Without a camera, type the member number. From 15 minutes after the start, a scan counts as late. Check-in is open from three hours before until two hours after the activity.

## Birthdays, anniversaries and names

- On a shared birthday, members can send one of six ready wishes. There is no own text and no answer, so it is not a chat.
- CIMS thanks a member on the day of joining. It greets for a wedding anniversary only if the member asks for it in the profile.
- When a member writes a new full name, a leader approves it under **Members**.

## Files

Meetings, activities, tasks and social activities can each have up to 15 files of up to 4 MB. Whoever can open the activity can open its files.

## Themes

- Everybody: **My settings > Appearance and themes**. Press **Try it** to see a theme, then **Apply theme**. The choice follows the account to every device.
- Admin: **System > Theme management**. Choose the standard for visitors, switch a theme off, or press **Copy** to make a theme of the choir. CIMS refuses colours that are hard to read.
- The logo, the name and the motto never change with a theme.

## The menu

The sidebar shows only groups. A group opens a page with its parts, and the tabs at the top lead from one part to the next. Each person sees only what the role allows. **Make the sidebar small** leaves only the pictures.

## Where to find it

| I want to | Open |
| --- | --- |
| Change banner pictures, titles, captions, buttons or their order | Design and banner > Homepage banner |
| Change the speed or movement of the banner | Design and banner > Homepage sections |
| Change or delete the logo, name, motto or colours | Design and banner > Logo and colours |
| Change the picture and words of the sign-in or registration page | Design and banner > Sign-in page or Registration page |
| Choose the theme that new visitors see | Theme management |
| Use the colours of Advent, Lent, Easter and others (in the theme Premium Navy & Gold) | Design and banner > Logo and colours |
| Correct a French, Kinyarwanda or Kiswahili text | Languages |
| Hide or show a part of the homepage | Design and banner > Homepage sections |
| Change phone, email, map or social links | Design and banner > Contact and social links |
| Change the text of any page | Pages |
| Undo a mistake, or bring back something deleted | Activity log and undo |
| Approve a new member and choose a voice | Members |
| Make a mixed family | Choir families |
| Put members in a voice or a family | Place members |
| Change a leader's name, email or role, or give a new password | Staff accounts and roles |
| Decide what the Secretary, Maestro and others can do | Staff accounts and roles > What each role can do |
| Add a Gemini or Groq key, choose a model, switch AI on or off | AI settings |
| Limit AI use, close registration, set the birthday rule | System settings |

## Tasks, committees and meetings

- The chairperson of a committee can create tasks and meetings for that committee only. The Secretary, Vice President and full-control roles can do it for the whole choir. The Maestro can create tasks.
- The person doing a task chooses **Ready to check**. The organiser then marks it as completed or sends it back.
- Minutes stay hidden until a second leader approves them. Approved minutes are locked. The President or the Admin can open them again with a reason.

## Languages

CIMS comes with French, Kinyarwanda and Kiswahili translations. They were written by AI, so ask a fluent speaker to read them. Open **Languages**, choose the language, correct the text and save. It is live at once.

When you write a new page or change an English text, open **Languages** and tick **Only missing**. Until you translate it, visitors see it in English. News and activities work the same way.

## Music learning

The Maestro, and the full-control roles, open **Music learning**:

- **Library > Add material**: sheet music (PDF), practice recordings (MP3 is best), lyrics, exercises, videos and lessons, for all voices or one voice. A file can be up to 4 MB. Tick **Give this to members as a lesson** to put it on their list with a due date.
- **Quizzes**: write questions, or let AI suggest some and check them. A quiz that members have taken can be hidden, not deleted.
- **Rehearsal plans**: the plan appears for members at once. The evaluation stays with music leaders until you share it.
- **Progress of members**: lessons, practice minutes and quiz results. Goals and practice notes stay private.

Share only music that the choir may use.

## Documents

The Secretary, the Maestro and the Vice President add documents. The Vice President, President and Admin approve them, but never a version they prepared themselves. While a new version waits, members still read the last approved one. An approved document cannot be deleted, only archived.

## Private requests (Feedback and care)

| Kind | Who can read it at the start |
| --- | --- |
| Suggestion, concern, complaint | Secretary, Vice President, President, Admin |
| Prayer, welfare | Vice President, President, Admin |
| Someone is not safe | President, Admin |

- Change this under **Staff accounts and roles > What each role can do**. Give the safeguarding permission to at least two trusted people who are not close friends or family of each other, and agree what they must do with a report.
- A member can hide a request from one leader. CIMS then does not show it to that leader, not even to the President.
- A request without a name has no name in the database. The leaders see only its text and the day. The person reads the answer with a secret code. A lost code cannot be replaced.
- People who control the hosting or the database could still read stored texts. Keep those accounts to one or two trusted people.
- Closed requests are deleted after 24 months. Change this, and the emergency numbers, under **System settings**.
- Add these points to your **Privacy Policy** page.

## Polls

Write the poll, save it as a draft, check it, then choose **Send to members**. After that the questions cannot change. Results of a poll without names stay hidden until three people have answered. Do not use polls for official elections: the choir must first agree on the rules.

## Inventory

Add each kind of item once with its number of pieces, for example "Choir gown, 40". Members ask to borrow; you give, record the return, and say what came back damaged. CIMS reminds the member one day before the return date and one day after it.

## Guestbook

Visitors write at `/guestbook`. Read the messages under **Guestbook** and choose which appear on the website.

## Finance

1. The Treasurer records income or an expense, with a photo of the receipt.
2. The record waits. It does **not** count in the balance yet.
3. Another person, normally the President, approves it or returns it with a reason.

Nobody can approve a record they made, not even the President. If the President made it, the Admin approves it. An approved record cannot be edited or deleted. If it is wrong, an approver voids it with a reason and the Treasurer records it again. This keeps the history honest and protects the Treasurer too.

Enter the money the choir already has as the first income record, for example "Opening balance". CIMS keeps records only. It does not move money.

## Alumni

- **Alumni** in the menu shows the records. Approve a record, then press **Give an account**. You see a temporary password once. Give it to the person yourself.
- When a member leaves the choir, open the person under **Members** and press **Move to alumni**. Remove leadership roles first, and record the return of borrowed things. The person can then open the alumni area only.
- An alumni account cannot see tasks, polls, music, finance or the member list.
- **Mentorship:** a member asks, you choose a mentor, the mentor accepts. Only then do both see each other's email and phone.
- **Jobs and opportunities:** check each one before you publish it.

## Choir history

Write only what you can prove. A moment cannot be published without its source, for example minutes or the name of a founder. If you know only the year, choose **Only the year**.

## Certificates

1. Open **Certificates** and press **Issue certificates**.
2. Choose the type and the language. The text is filled in, and you can change it.
3. Choose the members. If you choose an activity, one button selects everyone who came.
4. Check the names. An issued certificate cannot be changed.
5. Print on A4 paper, landscape, with background graphics on. Each person signs by hand above the printed name.

Anyone can scan the square code or open **/certificate** on the website to check it. A wrong certificate is withdrawn, never deleted. You cannot issue a certificate to yourself.

## Leadership handover

1. Press **Start a handover** and choose the office, the leader who leaves and the new leader.
2. The leaving leader writes the report. The new leader can read it when it is ready.
3. A senior leader completes it. Open tasks, decisions, committees and equipment can move to the new leader.
4. Then change the roles under **Staff accounts and roles**. The handover does not change roles.

Never write passwords in a handover.

## Printable reports

Choose the year, one activity or one committee, then print or save as PDF. CIMS counts the numbers. The President, Vice President and Secretary can write the texts of the annual report. The finance part appears only for people who may see finance.

## Text size

Every page has the buttons **A−**, **A** and **A+**. They make all text smaller, normal or larger, up to 150%. The choice stays in that browser. On a phone they are in the menu.

## Automation Centre

- Each automation has a switch, and some have settings such as the number of days.
- **What happened** shows every run. If one fails, the others still work. Weekly and monthly work is tried three times, then you press **Run again**.
- The reports of the week and the month are drafts. A leader who may see reports reads, corrects and approves them. Only then do the other leaders receive them.
- Everything starts with one daily call from Vercel, so reminders arrive once a day and not at a chosen hour.

## AI assistants

An assistant reads only what its line says, for example "numbers from CIMS, without names". A leader without the right permission does not see that assistant. AI never decides about people. A saved answer can be read only by the person who saved it and is deleted after 90 days.

## Forms

1. Open **Form builder** and start from an example, or press **New form**.
2. Choose who may fill it in and up to three roles that decide one after the other.
3. Save it, then press **Open the form**. A form for everyone also appears on the website under **/forms**.

- Only the deciding roles and the sender can read the answers. The person who built the form cannot, unless their role decides. Without a deciding role, everybody who builds forms can read them.
- Nobody decides about their own form, and one person cannot decide two steps.
- For complaints, prayer or safety, use **Feedback and care**, not a form.

## Journeys

1. Press **Plan a journey** and add people, vehicles, rooms, timetable and things to prepare. It stays a draft.
2. **Invite the people** sends the notices. Each person answers and can write what they need, for example food or health.
3. Under **Who comes**, choose a vehicle and room for each person. CIMS stops you when a vehicle or room is full.

A member sees only the own place and who shares it. Private needs are for the organisers only and are erased 30 days after the journey. CIMS does not book or pay anything.

## Checklists and search

- Under **Manage activities**, the button **Checklist** gives each preparation point to a person.
- The magnifying glass at the top searches everything that your role may open.
- Every person can download their own data on the **Security** page.

## Videos

See [YouTube and private videos](7-youtube-and-videos.md).

## Developer page (Admin)

- **Health** shows what works and what to add in Vercel. It never shows a password or key.
- **Website style** changes the look of the public website with CSS. A mistake there cannot lock you out.
- **API list** shows every address of the server.
- Program code is changed on your computer and sent through GitHub, not inside CIMS.

## Other social media

Open **Website > Design and banner > Contact and social links**. Facebook, YouTube, Instagram, TikTok, WhatsApp, X and LinkedIn have their own fields. For any other network, go to **Other social media**, press **Add**, and write the name and the link. You can add up to 15, and move them up or down. They appear under the logo in the footer.

## Report builder and Excel

Open **Finance and reports > Report builder**. Choose the subject, the dates and the columns. **Count by** gives numbers, for example members by voice. **Only** keeps the values you mark. Save a report to use it again, and share it with other leaders. A person sees only the subjects that the role allows, also in a shared report. In finance, only approved records count in the total. A report uses at most 10,000 records.

Every list with a CSV button now also has an Excel button.

## Email texts

Open **Website > Email texts**. Choose the email and the language, change the words and save. Keep the words in braces, such as {name}. **Send me a test** goes only to your own address. **Back to the standard text** brings back the first text.

## Notifications on the phone

Each person opens **My settings > Notifications** and presses **Turn on notifications**, on each phone or computer. On an iPhone, install CIMS first. The screen shows only a short title. For private requests and follow-up, it says only that there is a private message. Signing out turns it off on that device.

If APP_ENCRYPTION_KEY changes, everybody must turn it on again.

## Maintenance

Open **System > System settings** and tick **Maintenance**. Visitors and members then see your message, and only the Admin can use CIMS. It can take ten seconds. Untick it when the work is done. The sign-in page stays open, so you can always come back in.

## Changing pictures

Open **Website > Design and banner**. In **Homepage banner**, edit a banner and use **More pictures behind the same words**. In **Sign-in page** and **Registration page**, use **More background pictures**. Press **Upload pictures** and choose many at once, up to 12. The arrows change the order. The built-in photo stays first until you choose your own **Background picture**. Everybody can stop the movement with the pause button.

## Contact page and map

Open **Design and banner > Contact and social links**. Fill in the office, its opening times, how to find it and a picture. **Map link** makes the button **Open the map**. For a map inside the page, open Google Maps, press Share, then Embed a map, and paste the whole code. The map loads only when a visitor asks for it.

## What visitors see

Open **Design and banner > What visitors see**. Choose how many pictures, videos and songs a visitor sees. Members who are approved and signed in see everything. While **Only approved members who are signed in can download** is on, visitors see the titles of public documents but cannot open the files. Alumni accounts are not members, so they cannot download public documents either.

## Ask the documents

Open **Documents and tools > Ask the documents**. CIMS searches approved documents that the person may open, and shows the passages. With an AI key it also writes a short answer. The passages are then sent to the AI service. Documents for named people are never used. A scanned PDF has no text, so CIMS cannot read it.

## Own automations

Open **System > Automation Centre > Own automations**. Choose when, who hears about it, and the words. **What would happen today?** shows the result and sends nothing. Facts about a person go only to that person or to leaders. An automation stops when its maker loses the permission.

## Livestream

Open **Programme > Livestreams**. Add the title, the date and the YouTube link. The link can come later. The website shows **Live now** by itself at the right time.

## Page texts of leaders

The President, the Vice President and the Secretary can prepare texts under **Website > Page texts**. The Admin compares the old and the new text, then publishes it or sends it back.

## Menu and video groups

Under **Design and banner > Menu**, change the order, hide parts or add own links. Under **Video groups**, rename, order or add groups.

## Compare with the statement

Open **Finance > Compare with the statement**. Choose the account and write the balance of the statement. Mark each record that you find on it. CIMS shows the difference. A difference needs an explanation before you close. A closed comparison never changes.

## Evaluation of activities

**Programme > Evaluation of activities** shows the activities that are over. Write what went well, what to improve and the next steps. Members who were marked present or late get the button **How was it?** under **Events and rehearsals > Past**, for 30 days. You see the average and the words without names, and only after three answers. All of it appears in the printed report of the activity.

## Summaries of documents

Open a document with **Manage**. Write a short summary yourself, or press **Write a draft with AI** and correct it. Readers see it only after **Save and show it**. The automation **Summaries of documents** can write the drafts by itself. It is off at the start, because the text of the document goes to your AI service. A document for chosen people is never sent.

## Files in forms

Choose **File** as the type of answer. It works in forms for members and leaders. Only the sender and the people who may read the answer can open the file.

## Cost of the AI services

Under **System > AI settings**, open a service and write the price for a million tokens. The table below then shows an estimate for 30 days. The bill of the service is the exact amount.

## Backup of the records

**System > Developer > Backup** gives the Admin one zip file. Your password is asked again. It has no passwords, keys, pictures, files or private requests. It is for reading and for safety; only a Neon backup can bring the whole system back.

## Elections

**My choir > Elections and leadership.** Three groups share the work, so that nobody can decide alone:

| Who | Does |
| --- | --- |
| President, Vice President, Secretary | Prepare an election. A second one of them approves it |
| The election committee (two people or more) | Checks candidates and messages, counts, approves and publishes the result |
| Members | Name candidates, stand, vote |

1. Look at **Offices**: seats, length of a term, how long a candidate must be in the choir.
2. **New election**: offices, dates, committee, rules. Then **Send for approval**.
3. Another leader presses **Approve** and writes when and where the choir approved the rules. After that they cannot change.
4. Members name candidates. The committee accepts them, asks for more, or says no with a reason.
5. The vote opens and closes by itself. The committee sees how many people voted, never for whom.
6. The committee presses **Count the ballots**. More than half of it must approve. Then **Publish the result**.
7. With equal votes: **Plan a second vote**. Otherwise: **Record the new leaders**.
8. Give each new leader the right role under **Staff accounts**, and start the **handover**. CIMS never does this by itself.

A candidate can do nothing official in the same election. A vote can open again only before the count, with a reason that everybody reads.

## Accessibility

The icon at the top of every page opens one panel: size of the content, brightness, stop movement, high contrast, simple letters, more space, marked links, large pointer, reading line, no colours, and reading aloud. The choice follows the account.

## Before the opening

**System > Developer > Before the opening** shows what is still missing, and sends you a test email.

## Command centre and approvals

**Command centre** shows one view that follows the role. **Approval centre** lists everything that waits for you, from all parts of CIMS. Press a line to decide on its own page. Nobody can decide about an own request. **Performance insights** compares a period with the time before. Each remark shows its numbers. The AI summary is written only when you press the button, and only sums go to the AI service, never names.

## Vocal training and practice

Under Music > Vocal training, music leaders can add exercises. Write notes such as `C4 D4 Eb4:2`. An exercise for one voice appears as a task for that voice. Leaders of voices see the points of their own voice only.

The practice studio uses the recordings of the library. Give each recording the **song** and the **voice**, and use recordings that start at the same moment and have the same length. Then the voices fit together.

The performance planner needs an activity of the type concert, Mass or another performance. Voice leaders report how ready their voice is. Only the Director of Music approves a song for the performance.

## Absences and check-in with the phone

A member asks for an absence. The voice leader, the family leader or the member follow-up decides. The attendance sheet then offers "excused" for these days, and a leader still saves the sheet.

For the check-in, open the sheet of the activity and press **Show a code**. The code changes every 45 seconds and works from one hour before the activity until 30 minutes after it. After 15 minutes a member is recorded as late.

Without internet, open **Scan cards** before the connection is lost. The phone keeps the scans. Send them later, within 48 hours, from the page Attendance.

## Service to others, designs and translations

A member proposes a project, and a leader with the permission *outreach.manage* accepts it. Write only the number of people who were helped, never names. A result appears on the website only when a leader chooses it. In Finance, a record can be connected to a project.

In the card and poster studio, everybody can make a design. The media team approves it. The logo cannot be changed.

In the translation desk, AI may write a first draft. A person checks it. Only then does CIMS use it.

## Security centre and backups

The security centre shows sign-ins, wrong passwords, leaders without two-step sign-in and changes of roles. It can sign a person out on all devices. The President does not see the Admin accounts there.

**Backup and recovery** needs the private storage (Developer > Video storage). CIMS then writes an encrypted copy each week and reads it back as a test. If it fails, the Admin gets a notice.

## Words and score that follow the music

Open the song in the practice studio. Press **Let the words follow**, play the recording, and press the button when each line begins. Save. For the score, open it with **Show it here** and do the same for each page. Members see it at once.

In **Sheet music**, open a score and press **Give to members** to give it to single persons. You see how much each one has read.

## Reasons, badges and certificates

In **Recognition**, press **Reasons and badges**. Make your own reasons with a picture and a colour. A reason can be switched off, not deleted. Beside a recognition, **Make a certificate** opens the certificate form with the name and the title filled in.

## A lost member card

Open the person under Members and press **Stop the old card**. The old code stops at once. The member finds the new code under Member card.

## Money and emergency contacts of a journey

Write the budget in the journey. The treasurer records each cost under Finance and chooses the journey there. The journey shows the sums of approved records to its organisers only.

The emergency contacts come from the profiles of the travellers. Only the organisers can open them, from three days before the departure until three days after the return. The activity log shows who opened them. Ask the travellers to fill in **Emergency contact** in their profile before they leave.

## Check-in at a meeting

Open the meeting. Press **Show a code** and turn the screen to the people, or press **Scan cards**. Only people on the list of the meeting can check in. You can still correct everybody by hand until the minutes are approved.

## Choose a mentor

Alumni choose their topics, skills and number of places in their alumni details. When you press **Choose a mentor**, CIMS shows good matches and says why. You decide.

## Pictures, notice and registration

**Changing pictures:** the homepage, sign-in and registration pages change their pictures by themselves. The sign-in and registration pages use your banner pictures until you choose their own under **Design and banner**. Set the seconds per picture under the homepage settings; 5 to 7 works well.

**Open or close registration:** sign in as Admin and open the registration page. Press **Open the registration**. You can close it again in the system settings.

## The developer in the footer

Open **Design and banner**, then **Footer**. Write the full name of the developer and paste the portfolio link. Both appear under the choir logo on every page. Leave the name empty to hide them.

## Ask every member for the details and a photo

1. Open **Members and families**, then **Member information**.
2. Press **Ask for the information**. Choose what nobody may leave empty.
3. Share the link with WhatsApp, or show the QR code at the rehearsal.
4. Press **Remind the others** for those who did not answer.
5. Answers without an account wait under **Answers to check**. Accept only people whom you know.
6. Press **PDF with photos** or **Excel with photos**. Keep these files in a safe place, because they are private.

## Make a plan

Open **Plans and places**, then **Plans**. Choose day, week or month. The dates come from CIMS. With a free AI key, AI writes the introduction and suggestions. Names and birthdays do not go to the AI service. Read the text before you share it.

## Put a Google Form on the website

Write a news article of the type **Announcement**. Paste the link of the form alone on its own line. It becomes a button.

## The centres

Each centre works in the same way: a member proposes, a leader accepts, and only accepted entries can go on the website. Copyright decides: a song or text becomes public only when it is free to share or when you have the permission.

## Open or close the registration

When the registration is closed, your dashboard shows a card. Press **Open the registration**. To close it, open **System**, then **System settings**, and take away the tick at "New people can register".

## Rehearse in the virtual room

1. Open **Performance and creation**, then **Virtual rehearsals**. Make a room once, then plan a rehearsal with date, song and tempo.
2. Put the link of a Google Meet call into the rehearsal when you want to speak with each other. The room itself sends no voices.
3. The room opens 30 minutes before. The person who leads starts the beat, chooses the voice and writes words for everybody.
4. Afterwards you see who came and for how long.

## Work without internet

Each person opens **Documents and tools**, then **Work without internet**, and presses **Prepare this phone**. Do this only on your own phone. Attendance from a phone is official only after CIMS confirms it. Signing out deletes the copy.

## AI agents

Open **Documents and tools**, then **AI agents**. They need a free key in **System**, **AI settings**. An agent only proposes. A person with the right role reads and corrects the proposal, then accepts it, and it is still a draft. The Admin can switch each agent off, limit it and give it advice.

## Connect another system

1. Open **System**, then **Connections and API**. Press **Register a system** and tick only what it needs.
2. Press **Approve and make a key**. The key is shown once. Give it to the person in a safe way.
3. Press **Stop** when the system is not used any more or when the key was seen by others.

## Change the background pictures

1. Open **Website**, then **Design and banner**. The first tab is **Background pictures**.
2. Under Homepage, Sign-in page or Registration page, press **Upload pictures** and choose many at once.
3. Choose 3, 4 or 5 seconds, and fade, ripple or both. Everything is saved at once.

The words are on their own tabs and do not change with the pictures.

## Photos in the gallery

Open **Website**, then **Pictures**, and press **Edit** under a photo. A photo in the gallery needs a title, a caption and a description. Date, place and photographer are optional. Older photos without words show the sign "Information is missing".

### Pictures of one event together

1. Open **Website → Pictures** and press **Upload pictures of an event**.
2. Write **What happened?**, for example "Easter Mass at Saint Dominique". Add the date, place, photographer and description.
3. Press **Choose pictures**, choose all pictures of that day, then press **Save and upload**.
4. For another event, press the button again and write another title.

Pictures that are already here: choose **Not in a group**, tick the pictures, choose the group and press **Put in this group**. Visitors see 12 pictures unless you change the number in **Design and banner → What visitors see**.

## Short film on the homepage

Open **Website → Design and banner → Short film**. There are three ways:

- **Choose a video:** pick the best part, up to 30 seconds. Chrome or Edge makes it small. Keep the page open until it is ready.
- **Choose pictures:** 3 to 8 pictures become a film.
- **YouTube:** paste the link of a video of the choir.

The film plays without sound and starts again when it ends. Until you choose a film, the homepage does not show this part. A new film takes the place of the old one.

## Developers in the footer

Open **Website → Design and banner → Footer**. There is place for three names and three portfolio links. An empty name is not shown.

## Write an article

Open **Website**, then **News**, and press **Add article**. Write the title and the text, choose a picture, tick **Publish** and save. CIMS makes the web address by itself, and it stays the same when you change the title later.

To add a link, paste it into the text. Alone on its own line it becomes a button, for example "Open the form" for a Google Form.

## Our institution

Here are the official documents, the offices and rules, the look of the choir and the uniforms. The guide for the official documents is in `11-institution-programme.md`.

**What to wear:** open **Uniform and appearance**, add a dress, then press **Choose the dress for an activity**. The people of that activity get a message.

**The five pillars:** open **Website**, **Design**, **Homepage sections**. You can change the title, the text and each pillar, or hide the section.

**Important now (homepage):** this box fills itself. The order is: a live Mass, news with the tick **Important**, a cancelled activity, activities of this week, then notices, news and other new things. To put an article first, open **News**, edit it and tick **Important**. Take the tick away when it is over. The title and the on and off switches are under **Website**, **Design**, **Homepage sections**. A part with nothing in it does not show.

**Numbers and sponsors on the homepage:** they appear only after a leader approved a number, or showed a sponsor on the website. You can hide both parts under **Homepage sections**.

**Who looks after sponsors:** the permission **Look after sponsors, offers and agreements** belongs to the President, the Vice President and the Secretary. You can change it under **Staff accounts and roles**.

**The whole year:** open **Activities**, **Year planner**. **Repeat every week** makes all rehearsals at once. **Copy a year** prepares the next year as drafts. The guide is in `11-institution-programme.md`, phase 6.

**Space in the database:** open **System**, **Storage**. The page shows how full the database is and what uses the space. CIMS warns the Admin at 70% (once a month) and at 90% (every day). The page has four steps:

1. Open a private storage, for example Cloudflare R2: bucket `cims-files`, no public access, an API token with Object Read & Write for this bucket only.
2. In Vercel, in the **server** project, add `STORAGE_BACKEND` = `s3`, `S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_REGION` = `auto`, `S3_ACCESS_KEY_ID` and `S3_SECRET_ACCESS_KEY`. Press **Redeploy**. Then press **Test the new storage** in CIMS.
3. Press **Move the files now** and leave the page open. CIMS copies each file, reads the copy, and only then deletes the original.
4. Press **Give the space back**.

A deleted picture still uses space, because you can undo the deletion. **Remove them all forever** frees the space; nobody can undo that. If your plan is not 1024 MB, change the number under **System settings**. Do not delete the bucket or its keys after step 3: the pictures live there now.

**Ready to start?** Under **Command centre**, the President and the Admin see what is still missing before the choir works with CIMS every day. CIMS counts most points by itself. Six points can be ticked only by a person.

## Good to know

**When a leader changes:** edit the account with the new person's name and email, then choose **New password**. The old person is signed out at once. On the Leadership page, set an end date for the old leader and add the new one, so the history stays.

**Good pictures:** at least 1600 × 1000 pixels, JPG or PNG. Click the face or main point in the picture, so it stays visible on phones. If you delete a picture that is in use, the page shows the built-in one.

**Birthdays:** a member's birthday is private until that member shares it. "Only me" hides it even from Admin and President.

**AI:** write no private member information into the assistants. Check every draft before you use it.
