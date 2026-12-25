# API list

651 addresses of version 24, made from the running code. Inside CIMS, **System > Developer > API list** always shows the newest list.

- Every address begins with the address of the website. The website passes it to the server.
- Sign-in uses a cookie that scripts cannot read. Other systems use only the addresses under `/api/v1`, with a key from **System > Connections and API**.
- Every change (POST, PUT, DELETE) needs the header `X-CIMS-Request: 1`.
- The server checks the permission of the person on every call. 401 = please sign in, 403 = not allowed, 404 = not found or not for you, 422 = something in the form is wrong, 429 = too many tries.
- Every address that ends with `.csv` also answers with `.xlsx`.

## AI

| Method | Address | What it does |
| --- | --- | --- |
| POST | `/api/ai/chat` | Public Chat |
| GET | `/api/ai/assistants` | Assistants |
| POST | `/api/ai/assist` | Assist |
| GET | `/api/ai/answers` | Only the person who kept them. Leaders cannot open them. |
| DELETE | `/api/ai/answers/{aid}` | Forget Answer |
| GET | `/api/admin/ai` | Ai Settings |
| POST | `/api/admin/ai/providers` | Add Provider |
| PUT | `/api/admin/ai/providers/{pid}` | Edit Provider |
| DELETE | `/api/admin/ai/providers/{pid}` | Delete Provider |
| GET | `/api/admin/ai/providers/{pid}/models` | Models |
| POST | `/api/admin/ai/providers/{pid}/test` | Test Provider |

## Alumni

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/alumni/home` | Home |
| PUT | `/api/alumni/profile` | What the public can read is checked again when it changes. Hiding something works at once. |
| GET | `/api/alumni/directory` | Directory |
| PUT | `/api/alumni/events/{eid}/reply` | Reply |
| GET | `/api/opportunities` | Opportunities |
| POST | `/api/opportunities` | Offer |
| POST | `/api/opportunities/{oid}` | Decide Opportunity |
| GET | `/api/mentorship` | Mentorship |
| POST | `/api/mentorship` | Ask |
| GET | `/api/mentorship/{mid}/matches` | Who may fit, with the reasons. Simple rules count: the topic, the same words, a free place, the wish of the member. The coordinator decides. |
| POST | `/api/mentorship/{mid}` | Step |
| POST | `/api/mentorship/{mid}/feedback` | After the end, both people may say how it was. The other person and the coordinator read it. |
| POST | `/api/admin/alumni/{aid}/account` | Gives a checked record its own sign-in. The account can open the alumni area only. |
| POST | `/api/admin/members/{uid}/to-alumni` | The person leaves the choir but stays connected. All other roles end now; the history stays. |
| GET | `/api/admin/alumni-report` | Report |
| POST | `/api/admin/contributions` | Thank |
| DELETE | `/api/admin/contributions/{cid}` | Forget |
| GET | `/api/admin/alumni.csv` | Export |

## Appearance

| Method | Address | What it does |
| --- | --- | --- |
| PUT | `/api/me/look` | Save Look |
| DELETE | `/api/me/look` | Forget Look |
| GET | `/api/admin/themes` | Themes |
| PUT | `/api/admin/themes` | The look of the website for a new visitor. Everybody can still choose another one. |
| POST | `/api/admin/themes` | Add |
| PUT | `/api/admin/themes/{code}` | Change |
| DELETE | `/api/admin/themes/{code}` | Remove |
| POST | `/api/admin/themes/{code}/reset` | Reset |

## Authentication

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/auth/providers` | Providers |
| POST | `/api/auth/register` | Register |
| POST | `/api/auth/verify-email` | Verify Email |
| POST | `/api/auth/resend-verification` | Resend |
| POST | `/api/auth/forgot-password` | Same answer whether or not the account exists. |
| POST | `/api/auth/reset-password` | Reset |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/mfa` | Mfa |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/auth/me` | Me |
| POST | `/api/auth/change-password` | Change Password |
| GET | `/api/auth/security` | Security |
| DELETE | `/api/auth/sessions` | Signs out everywhere except here. |
| DELETE | `/api/auth/sessions/{sid}` | Drop Session |
| POST | `/api/auth/2fa/setup` | Totp Setup |
| POST | `/api/auth/2fa/enable` | Totp Enable |
| POST | `/api/auth/2fa/disable` | Totp Disable |
| GET | `/api/auth/oauth/{provider}/start` | Start |
| GET | `/api/auth/oauth/{provider}/callback` | Callback |

## Automation Centre

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/admin/automation` | Centre |
| GET | `/api/admin/automation/runs` | Runs |
| PUT | `/api/admin/automation/{code}` | Change |
| POST | `/api/admin/automation/{code}/run` | Run |
| POST | `/api/admin/automation/runs/{rid}/decide` | Decide |
| GET | `/api/admin/rules` | Rules |
| POST | `/api/admin/rules` | Create |
| POST | `/api/admin/rules/preview` | Who would hear about it today, and in which words. Nothing is sent. |
| PUT | `/api/admin/rules/{rid}` | Change |
| DELETE | `/api/admin/rules/{rid}` | Remove |

## Birthdays

| Method | Address | What it does |
| --- | --- | --- |
| POST | `/api/admin/jobs/daily` | Run Now |
| GET | `/api/admin/jobs` | Jobs |
| GET | `/api/birthdays` | Birthdays |
| POST | `/api/birthdays/{uid}/wish` | Only today, only for a birthday that the whole choir may see, and once. |

## Certificates

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/certificates` | Certificates |
| POST | `/api/certificates` | Issue |
| GET | `/api/certificates/options` | Options |
| GET | `/api/certificates/{cid}` | Certificate |
| POST | `/api/certificates/{cid}/withdraw` | Withdraw |
| GET | `/api/site/certificate/{code}` | Anyone with the paper can check it. The answer shows only what is printed on the certificate. |

## Committees, tasks and meetings

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/work/options` | What this person can choose from when creating work. Names only, and only for people who organise something. |
| GET | `/api/committees` | Committees |
| POST | `/api/committees` | Add Committee |
| PUT | `/api/committees/{cid}` | Edit Committee |
| GET | `/api/tasks` | Tasks |
| POST | `/api/tasks` | Add Task |
| GET | `/api/tasks/{tid}` | Task |
| PUT | `/api/tasks/{tid}` | Edit Task |
| POST | `/api/tasks/{tid}/progress` | The person doing the task reports progress. The organiser accepts it as completed, or sends it back. |
| GET | `/api/meetings` | Meetings |
| POST | `/api/meetings` | Add Meeting |
| GET | `/api/meetings/{mid}` | Meeting |
| PUT | `/api/meetings/{mid}` | Edit Meeting |
| PUT | `/api/meetings/{mid}/minutes` | Save Minutes |
| POST | `/api/meetings/{mid}/minutes/decision` | Decide Minutes |
| GET | `/api/decisions` | Decisions |
| POST | `/api/decisions` | Add Decision |
| PUT | `/api/decisions/{did}` | Edit Decision |

## Content management

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/admin/content/{name}` | List Items |
| POST | `/api/admin/content/{name}` | Create |
| PUT | `/api/admin/content/{name}/{item_id}` | Update |
| DELETE | `/api/admin/content/{name}/{item_id}` | Remove |

## Daily life

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/files/{kind}/{tid}` | List Files |
| POST | `/api/files/{kind}/{tid}` | Add File |
| GET | `/api/attachments/{aid}` | Open File |
| DELETE | `/api/attachments/{aid}` | Delete File |
| GET | `/api/admin/changes` | Changes |
| POST | `/api/admin/changes/{qid}` | Decide |
| GET | `/api/card` | Card |
| POST | `/api/card/renew` | After a lost phone or a shared picture: the old code stops working at once. |
| POST | `/api/admin/members/{uid}/card` | A lost or stolen card: the old code stops at once, and the member finds a new one. |
| POST | `/api/meetings/{mid}/scan` | The organiser scans the card of somebody who is invited. |
| POST | `/api/checkin/{eid}` | A leader scans the card, or types the member number. Fifteen minutes after the start it counts as late. |

## Developer

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/admin/developer` | Status |
| GET | `/api/admin/developer/api` | Read from the running code, so it is always right. |
| POST | `/api/admin/developer/test-email` | Sends one email to the person who presses the button. |
| GET | `/api/admin/developer/opening` | What is still missing before real members use CIMS. Counted from the records. |
| POST | `/api/admin/developer/backup` | The records as one zip file, for the Admin only. Passwords, keys, files and private requests stay out. Neon keeps the complete backup. |

## Documents

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/documents` | Restricted documents never appear, not even their title. |
| POST | `/api/documents` | Create |
| GET | `/api/documents/{did}` | Document |
| PUT | `/api/documents/{did}` | Edit |
| DELETE | `/api/documents/{did}` | Delete |
| GET | `/api/documents/files/{vid}` | Download |
| POST | `/api/documents/{did}/versions` | A draft that was not approved yet is replaced. An approved version always stays in the history. |
| POST | `/api/documents/versions/{vid}` | Decide |
| POST | `/api/documents/{did}/archive` | Archive |
| POST | `/api/documents/{did}/summary` | AI writes a draft. Readers see it only after a leader has checked it. |
| PUT | `/api/documents/{did}/summary` | Check Summary |

## Elections and leadership

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/elections` | Elections |
| POST | `/api/elections` | Create |
| GET | `/api/elections/options` | Offices and people to choose from. |
| GET | `/api/elections/leadership` | The leaders now and the teams of earlier years. |
| GET | `/api/elections/leadership/{lid}` | The facts for an appointment letter. Only for the leader and for people who manage elections. |
| POST | `/api/elections/files` | A photo or a document of a candidate. Without a candidate it is deleted after two days. |
| GET | `/api/elections/files/{fid}` | Open File |
| GET | `/api/elections/{eid}` | Election |
| PUT | `/api/elections/{eid}` | Change |
| POST | `/api/elections/{eid}/submit` | Submit |
| POST | `/api/elections/{eid}/approve` | A second leader confirms the dates, and records when and where the choir approved these rules. |
| POST | `/api/elections/{eid}/return` | Give Back |
| POST | `/api/elections/{eid}/cancel` | A draft disappears. Everything later stays as cancelled with its reason. After the end of the vote nobody can cancel it. |
| GET | `/api/elections/{eid}/voters` | Before the vote: who may take part and why not. Later: the fixed list. Who has voted is shown only after the end, so nobody can be pushed. |
| POST | `/api/elections/{eid}/voters` | The committee takes a person off the list with a reason, or puts the person back. |
| GET | `/api/elections/{eid}/people` | Names of the members who may be proposed. |
| POST | `/api/elections/{eid}/propose` | A member proposes somebody. The person sees it and says yes or no; before that nobody else is told. |
| POST | `/api/elections/{eid}/stand` | A person stands for an office, says yes to a proposal, or corrects what the committee asked for. |
| POST | `/api/elections/{eid}/candidates/{cid}/withdraw` | The person says no to a proposal or does not want to stand any more. |
| POST | `/api/elections/{eid}/candidates/{cid}/decide` | Decide |
| GET | `/api/elections/{eid}/posts` | Posts |
| POST | `/api/elections/{eid}/posts` | The campaign ends when the vote opens. |
| POST | `/api/elections/{eid}/posts/{wid}/decide` | Decide Post |
| POST | `/api/elections/{eid}/posts/{wid}/report` | A member tells the committee about a bad message. The name is not kept. |
| POST | `/api/elections/{eid}/open` | Only needed when the opening time has passed but something was missing. |
| POST | `/api/elections/{eid}/vote` | Everything is saved together or not at all. No log says anything about the choices. The number is shown only once. |
| POST | `/api/elections/{eid}/close` | Before the planned end only when everybody has voted. |
| POST | `/api/elections/{eid}/extend` | A later end, or a new opening before the ballots are counted. Always with a reason that everybody can read. |
| GET | `/api/elections/{eid}/check` | The state of the election for the committee: numbers, checks and the official record. Never a choice of a person. |
| POST | `/api/elections/{eid}/count` | The first count, or a recount. A recount clears the decisions of the committee. |
| POST | `/api/elections/{eid}/judge` | Each person of the committee approves the result or objects. |
| POST | `/api/elections/{eid}/publish` | More than half of the committee must approve and nobody may object. The result must be the same in a new count. |
| POST | `/api/elections/{eid}/runoff` | A second vote between the people with the same number of votes. Rules, voters and committee stay the same. |
| POST | `/api/elections/{eid}/terms` | Writes the elected people into the leadership of the choir. It gives nobody a right in CIMS: a leader does that on purpose under Staff accounts. |
| GET | `/api/elections/{eid}/report.csv` | For the committee and the people who manage elections. A result only after its publication. |

## Feedback and care

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/care` | Overview |
| POST | `/api/care` | Create |
| POST | `/api/care/code/file` | Add File By Code |
| POST | `/api/care/{rid}/file` | Add File |
| GET | `/api/care/{rid}/file` | Only the sender and the leaders who may read the request. |
| POST | `/api/care/code/open-file` | Read File By Code |
| POST | `/api/care/code` | An anonymous sender reads the answer, and may write back, with the code shown once. |
| POST | `/api/care/{rid}/answer` | Answer |
| GET | `/api/care/inbox` | Inbox |
| GET | `/api/care/inbox/{rid}` | One |
| POST | `/api/care/inbox/{rid}` | Handle |
| PUT | `/api/care/inbox/{rid}` | The subject, the responsible person and the result. Only somebody who may read this kind of request can become responsible. |

## Finance

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/finance/entries` | Entries |
| POST | `/api/finance/entries` | Add |
| PUT | `/api/finance/entries/{eid}` | Edit |
| POST | `/api/finance/entries/{eid}/decision` | Decide |
| POST | `/api/finance/receipts` | Receipt |
| GET | `/api/finance/projects` | Projects |
| GET | `/api/finance/sponsors` | Accepted agreements, so that a gift can be booked on the right one. |
| GET | `/api/finance/journeys` | Journeys |
| GET | `/api/finance/categories` | Categories |
| POST | `/api/finance/categories` | Save Category |
| PUT | `/api/finance/categories/{cid}` | Save Category |
| PUT | `/api/finance/budget/{year}` | Budget |
| GET | `/api/finance/summary/{year}` | Summary |
| GET | `/api/finance/export.csv` | Export |
| GET | `/api/finance/statements` | Statements |
| POST | `/api/finance/statements` | Create |
| GET | `/api/finance/statements/{sid}` | Records of this account up to that day which no other statement has. |
| DELETE | `/api/finance/statements/{sid}` | Remove |
| PUT | `/api/finance/statements/{sid}/found` | Found |
| POST | `/api/finance/statements/{sid}/close` | Close |

## Follow-up of members

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/followup` | The last eight recorded activities of each member in four months. An excuse is not an absence. |
| GET | `/api/followup/{uid}` | History |
| POST | `/api/followup/{uid}` | Contacted |
| DELETE | `/api/followup/{uid}/{fid}` | Remove |

## Forms

| Method | Address | What it does |
| --- | --- | --- |
| POST | `/api/forms/contact` | Contact |
| POST | `/api/forms/alumni` | An update is stored as a new pending record. It never changes an approved one until a leader checks it. |
| POST | `/api/forms/events/{eid}/register` | Event Register |
| POST | `/api/forms/newsletter` | Newsletter |
| GET | `/api/admin/submissions` | Inbox |
| PUT | `/api/admin/submissions/{sid}` | Update Submission |
| GET | `/api/admin/registrations/{eid}` | Registrations |

## Forms builder

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/form-builder` | Builder |
| POST | `/api/form-builder` | New Form |
| PUT | `/api/form-builder/{fid}` | Edit Form |
| DELETE | `/api/form-builder/{fid}` | Delete Form |
| POST | `/api/form-builder/{fid}/status` | Open Form |
| GET | `/api/form-builder/{fid}/answers.csv` | Export |
| GET | `/api/my-forms` | My Forms |
| GET | `/api/form-roles` | Role Names |
| POST | `/api/my-forms/{fid}` | Fill |
| GET | `/api/form-entries/{eid}` | One |
| PUT | `/api/form-entries/{eid}` | Again |
| POST | `/api/form-entries/{eid}/withdraw` | Withdraw |
| POST | `/api/form-entries/{eid}/decide` | Decide |
| POST | `/api/form-files` | A file that waits for its form. Without a form it is deleted after two days. |
| GET | `/api/private-files/{fid}` | Open Private |
| GET | `/api/site/forms` | Public Forms |
| GET | `/api/site/forms/{fid}` | Public Form |
| POST | `/api/site/forms/{fid}` | Public Fill |

## Guestbook

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/site/guestbook` | Guestbook |
| POST | `/api/forms/guestbook` | Write |
| GET | `/api/admin/guestbook` | Queue |
| POST | `/api/admin/guestbook/{gid}` | Decide |

## Inventory

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/inventory` | Items |
| GET | `/api/inventory/items/{iid}` | One |
| PUT | `/api/inventory/items/{iid}` | Edit |
| POST | `/api/inventory/items` | Add |
| POST | `/api/inventory/items/{iid}/move` | Move |
| POST | `/api/inventory/items/{iid}/loans` | A manager lends directly. A member sends a request. |
| POST | `/api/inventory/loans/{lid}` | Loan |
| GET | `/api/inventory/export.csv` | Export |

## Languages

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/site/interface/{lang}` | Corrections of interface words. The built-in translations are part of the website itself. |
| GET | `/api/admin/translations/{lang}` | Content |
| PUT | `/api/admin/translations/{lang}` | Save |
| POST | `/api/admin/translations/{lang}/suggest` | Suggest |

## Leadership handover

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/handovers` | Handovers |
| POST | `/api/handovers` | Start |
| GET | `/api/handovers/{hid}` | One |
| PUT | `/api/handovers/{hid}` | Edit |
| DELETE | `/api/handovers/{hid}` | Delete |
| PUT | `/api/handovers/{hid}/report` | Write |
| POST | `/api/handovers/{hid}/receive` | The new leader confirms: I have read the report and I have the papers and things. |
| GET | `/api/handovers/{hid}/pdf` | The transition report with two lines to sign. After completion it never changes. |
| POST | `/api/handovers/{hid}/complete` | Complete |

## Messages

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/admin/emails` | Emails |
| PUT | `/api/admin/emails` | Write |
| POST | `/api/admin/emails/test` | Goes only to the person who asks. |
| GET | `/api/push/key` | Key |
| POST | `/api/push` | Subscribe |
| POST | `/api/push/off` | Unsubscribe |
| POST | `/api/push/test` | Try Push |

## Music learning

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/music/resources` | Resources |
| POST | `/api/music/resources` | Add |
| GET | `/api/music/resources/{rid}` | Resource |
| PUT | `/api/music/resources/{rid}` | Edit |
| DELETE | `/api/music/resources/{rid}` | Remove |
| POST | `/api/music/resources/{rid}/done` | Done |
| PUT | `/api/music/resources/{rid}/file` | Upload |
| GET | `/api/music/resources/{rid}/file` | Download |
| GET | `/api/music/overview` | Overview |
| POST | `/api/music/goals` | Add Goal |
| PUT | `/api/music/goals/{gid}` | Edit Goal |
| DELETE | `/api/music/goals/{gid}` | Drop Goal |
| PUT | `/api/music/plan` | Save Plan |
| POST | `/api/music/sessions` | Add Session |
| DELETE | `/api/music/sessions/{sid}` | Drop Session |
| GET | `/api/music/quizzes` | Quizzes |
| POST | `/api/music/quizzes` | Add Quiz |
| GET | `/api/music/quizzes/{qid}` | Quiz |
| PUT | `/api/music/quizzes/{qid}` | Edit Quiz |
| DELETE | `/api/music/quizzes/{qid}` | Drop Quiz |
| POST | `/api/music/quizzes/{qid}/submit` | Submit |
| POST | `/api/music/quizzes/draft` | The AI suggests questions. Nothing is saved: the Maestro checks them in the editor first. |
| GET | `/api/music/rehearsals` | Rehearsals |
| GET | `/api/music/rehearsals/{eid}` | Rehearsal |
| PUT | `/api/music/rehearsals/{eid}` | Save Rehearsal |
| POST | `/api/music/feedback` | Feedback |
| GET | `/api/music/progress` | The leader of a voice sees that voice. What members completed. Practice minutes are what each person wrote down themselves. |

## People

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/profile` | My Profile |
| PUT | `/api/profile` | Save Profile |
| POST | `/api/profile/photo` | Photo |
| GET | `/api/dashboard` | Dashboard |
| GET | `/api/notifications` | Notifications |
| PUT | `/api/notifications/settings` | Mute |
| POST | `/api/notifications/read` | Read All |
| GET | `/api/admin/members` | Members |
| GET | `/api/admin/members/{uid}` | Member Detail |
| PUT | `/api/admin/members/{uid}` | Edit Member |
| POST | `/api/admin/members/{uid}/decision` | Decide |
| POST | `/api/admin/members/{uid}/verify-email` | For when email delivery is not set up yet: the leader confirms the address in person. |
| POST | `/api/admin/users` | Create Staff |
| PUT | `/api/admin/users/{uid}` | Edit Staff |
| POST | `/api/admin/users/{uid}/reset-password` | Admin Reset |
| GET | `/api/admin/roles` | Roles |
| POST | `/api/admin/roles` | An office that this choir has, for example Protocol or Logistics. It never starts with more than its maker has. |
| DELETE | `/api/admin/roles/{code}` | Remove Role |
| PUT | `/api/admin/roles/{code}` | Edit Role |
| GET | `/api/member/events` | Member Events |
| PUT | `/api/member/events/{eid}/rating` | Only people who were there, up to 30 days later. The name is never shown to anybody. |
| GET | `/api/events/evaluations` | The last 60 activities that are over, with what is still missing. |
| GET | `/api/events/{eid}/evaluation` | Evaluation |
| PUT | `/api/events/{eid}/evaluation` | Write Evaluation |
| PUT | `/api/member/events/{eid}/reply` | Reply |
| GET | `/api/admin/events/{eid}/people` | Who said they can come, who has not answered yet, and who registered on the website. |
| GET | `/api/events/{eid}/checklist` | Read Checklist |
| PUT | `/api/events/{eid}/checklist` | Write Checklist |
| PUT | `/api/events/{eid}/checklist/{item}` | A person ticks the own points. Organisers tick every point. |
| GET | `/api/attendance/events` | Attendance Events |
| GET | `/api/attendance/events/{eid}` | Attendance Sheet |
| PUT | `/api/attendance/events/{eid}` | Save Attendance |
| POST | `/api/member/events/{eid}/correct` | A member explains an absence or a mistake. The record changes only when a leader accepts. |
| GET | `/api/attendance/requests` | Corrections |
| POST | `/api/attendance/requests/{qid}` | Decide Correction |
| GET | `/api/dashboard/stats` | Stats |
| GET | `/api/admin/reports` | Reports |
| GET | `/api/admin/reports/{name}.csv` | Export |

## Polls and surveys

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/polls` | Polls |
| POST | `/api/polls` | Create |
| GET | `/api/polls/{pid}` | Poll |
| PUT | `/api/polls/{pid}` | Edit |
| DELETE | `/api/polls/{pid}` | Delete |
| POST | `/api/polls/{pid}/status` | Status |
| POST | `/api/polls/{pid}/vote` | Vote |
| GET | `/api/polls/{pid}/export.csv` | Export |

## Printable reports

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/reports/options` | Options |
| GET | `/api/reports/annual/{year}` | Annual |
| PUT | `/api/reports/annual/{year}` | Write |
| GET | `/api/reports/event/{eid}` | Event |
| GET | `/api/reports/committee/{cid}/{year}` | Committee |

## Recognition

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/recognition` | Overview |
| POST | `/api/recognition` | Give |
| PUT | `/api/recognition/kinds/{code}` | A reason is switched off, never deleted, so that older awards keep their badge. |
| POST | `/api/recognition/kinds` | A reason is switched off, never deleted, so that older awards keep their badge. |
| GET | `/api/recognition/ideas` | Facts from the records of the last 90 days. A leader decides; nothing is awarded automatically. |
| PUT | `/api/recognition/{aid}` | Edit |
| DELETE | `/api/recognition/{aid}` | Remove |
| POST | `/api/recognition/{aid}/share` | The member decides if other members see it. |

## Reports

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/report-builder` | Overview |
| POST | `/api/report-builder/preview` | Preview |
| POST | `/api/report-builder/file.csv` | Download |
| POST | `/api/report-builder/saved` | Save |
| PUT | `/api/report-builder/saved/{pid}` | Change |
| DELETE | `/api/report-builder/saved/{pid}` | Remove |

## Search and own data

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/search` | Search |
| GET | `/api/my-data` | Everything that is stored under the own account, as one file. Keys and passwords stay out. |

## Social activities

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/social` | Overview |
| POST | `/api/social` | Create |
| PUT | `/api/social/{eid}` | Change |
| DELETE | `/api/social/{eid}` | Remove |
| POST | `/api/social/{eid}/decide` | Decide |
| POST | `/api/social/{eid}/finish` | Finish |

## System

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/health` | Says what is wrong in plain words, without showing any address or password. |

## Travel

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/travel` | Journeys |
| POST | `/api/travel` | Create |
| GET | `/api/travel/{tid}` | One |
| PUT | `/api/travel/{tid}` | Edit |
| DELETE | `/api/travel/{tid}` | Delete |
| POST | `/api/travel/{tid}/status` | Status |
| PUT | `/api/travel/{tid}/answer` | Answer |
| PUT | `/api/travel/{tid}/places` | Who sits where and sleeps where. A vehicle or room is never fuller than it is. |
| POST | `/api/travel/{tid}/emergency` | Whom to call for each traveller. Only the organisers, only around the journey, and each opening is written down. |
| GET | `/api/travel/{tid}/list.csv` | Export |

## Version 11

| Method | Address | What it does |
| --- | --- | --- |
| POST | `/api/ai/documents` | Each person gets answers only from documents that this person may open. |
| GET | `/api/pages/proposals` | Proposals |
| POST | `/api/pages/proposals` | Propose |
| POST | `/api/pages/proposals/{pid}` | Decide |
| GET | `/api/free-times` | Numbers for planning. Names are shown only to leaders who may see members. |
| PUT | `/api/me/dashboard` | Arrange |

## Videos

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/videos/studio` | Studio |
| GET | `/api/videos/youtube/connect` | Connect |
| GET | `/api/videos/youtube/callback` | Callback |
| DELETE | `/api/videos/youtube` | Disconnect |
| POST | `/api/videos/youtube/uploads` | Begin |
| PUT | `/api/videos/youtube/uploads/{uid}` | Part |
| GET | `/api/videos/youtube/uploads/{uid}` | After a lost connection: how much does YouTube have? |
| DELETE | `/api/videos/youtube/uploads/{uid}` | Forget |
| POST | `/api/videos/youtube/refresh` | Asks YouTube who can watch each video now. |
| GET | `/api/videos/private` | Private List |
| POST | `/api/videos/private` | Private New |
| POST | `/api/videos/private/{vid}/finish` | Looks at the file itself before anyone can watch it. |
| GET | `/api/videos/private/{vid}/watch` | Watch |
| PUT | `/api/videos/private/{vid}` | Private Edit |
| DELETE | `/api/videos/private/{vid}` | Private Delete |
| GET | `/api/videos/storage` | Storage |
| POST | `/api/videos/storage/allow` | Allow |

## Voices and families

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/groups/board` | Board |
| POST | `/api/groups/place` | Place People |
| GET | `/api/groups/suggest` | A fair division: every family gets members of every voice. Nothing changes until somebody accepts it. |
| GET | `/api/groups/moves` | Moves |
| GET | `/api/groups/{kind}/{gid}` | Read |
| POST | `/api/groups/{kind}/{gid}/posts` | An official announcement to the group. It cannot be answered, so it never becomes a chat. |
| DELETE | `/api/groups/{kind}/{gid}/posts/{pid}` | Unpost |
| POST | `/api/groups/{kind}/{gid}/refer` | A leader asks Suivi des membres to contact somebody. Only that office reads the note. |

## Website

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/site` | Site |
| GET | `/api/site/home` | Home |
| GET | `/api/site/pages/{slug}` | Page |
| GET | `/api/site/page-list` | Page List |
| GET | `/api/site/news` | News |
| GET | `/api/site/news/{slug}` | News Item |
| GET | `/api/site/events` | Events |
| GET | `/api/site/events/{event_id}` | Event |
| GET | `/api/site/limits` | How much more a member sees. The pages tell it to visitors. |
| GET | `/api/site/streams` | Site Streams |
| GET | `/api/site/gallery` | Gallery |
| GET | `/api/site/videos` | Videos |
| GET | `/api/site/songs` | Songs |
| GET | `/api/site/sections` | The four voices. |
| GET | `/api/site/families` | Public Families |
| GET | `/api/site/leaders` | Leaders |
| GET | `/api/site/history` | Published moments, oldest first, and leaders of earlier years. |
| GET | `/api/site/faqs` | Faqs |
| GET | `/api/site/alumni` | Only people who agreed to be listed, and never their email or phone. |
| GET | `/api/site/search` | Search |
| GET | `/api/admin/settings/{group}` | Read Settings |
| PUT | `/api/admin/settings/{group}` | Write Settings |
| GET | `/api/admin/backgrounds` | The changing pictures of the homepage, the sign-in page and the registration page. Without any words. |
| PUT | `/api/admin/backgrounds/{place}` | Only pictures, time and effect. The words of the page cannot change here. |
| GET | `/api/media/{media_id}/logo` | The logo without its empty white edge, so that all of it fits into the space of the page. |
| GET | `/api/media/{media_id}/{width}` | Serve |
| GET | `/api/media/{media_id}/file/download` | The largest size as a file. By default only for approved members who are signed in. |
| GET | `/api/admin/media` | List Media |
| POST | `/api/admin/media` | Upload |
| PUT | `/api/admin/media/{media_id}` | Edit Media |
| DELETE | `/api/admin/media/{media_id}` | Pages that used the picture fall back to the built-in one. The file is kept, so this can be undone. |
| GET | `/api/admin/audit` | Audit List |
| POST | `/api/admin/audit/{log_id}/restore` | Put a setting, record or picture back to how it was before the logged change. |
| GET | `/api/admin/albums` | Albums |
| POST | `/api/admin/albums` | Add Album |
| PUT | `/api/admin/albums/{album_id}` | Edit Album |
| DELETE | `/api/admin/albums/{album_id}` | The pictures stay. Each one keeps the words of the group, unless it has its own. |
| POST | `/api/admin/albums/{album_id}/pictures` | Pictures that are already here come into the group and into the gallery. |
| POST | `/api/admin/film` | The new film takes the place of the old one, so that films never fill the storage. |
| GET | `/api/film/{film_id}` | Film |

## Singing studio

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/studio/exercises` | My exercises with my best result, my history, and one simple recommendation. |
| POST | `/api/studio/exercises` | Add Exercise |
| PUT | `/api/studio/exercises/{xid}` | Edit Exercise |
| DELETE | `/api/studio/exercises/{xid}` | Drop Exercise |
| POST | `/api/studio/results` | The phone measures, the server counts the points: 100 within 25 cents, none from 150 cents on or when nothing was heard. |
| GET | `/api/studio/singers` | Averages of the last results. Voice leaders see only their voice. |
| GET | `/api/studio/voice` | Voice |
| POST | `/api/studio/voice` | Record |
| POST | `/api/studio/voice/{rid}/share` | Share |
| DELETE | `/api/studio/voice/{rid}` | Drop Rec |
| GET | `/api/studio/voice/{rid}/file` | Play |
| POST | `/api/studio/voice/{rid}/feedback` | Feedback |
| GET | `/api/studio/songs` | Songs with at least one recording in the library. |
| GET | `/api/studio/songs/{sid}` | Practice Song |
| PUT | `/api/studio/timing/{rid}` | At which second each line of the words, or each page of the score, begins. |
| POST | `/api/studio/songs/{sid}/marks` | Add Mark |
| DELETE | `/api/studio/songs/{sid}/marks/{mid}` | Drop Mark |
| GET | `/api/studio/scores` | Scores |
| GET | `/api/studio/scores/{rid}` | Score |
| POST | `/api/studio/scores/{rid}/read` | Read Page |
| GET | `/api/studio/scores/{rid}/people` | Given To |
| PUT | `/api/studio/scores/{rid}/people` | Give To |
| POST | `/api/studio/scores/{rid}/notes` | Own notes are private. Only music leaders can show a note to everybody. |
| DELETE | `/api/studio/scores/{rid}/notes/{nid}` | Drop Note |
| GET | `/api/studio/programmes` | Programmes |
| GET | `/api/studio/programmes/{eid}` | Programme |
| PUT | `/api/studio/programmes/{eid}` | Order, songs and work. Only music leaders give the last approval of a song. |
| PUT | `/api/studio/programmes/{eid}/items/{iid}/voice` | A voice leader says how far the voice is. |

## Community

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/absences` | Absences |
| POST | `/api/absences` | Ask Absence |
| POST | `/api/absences/{aid}/withdraw` | Withdraw Absence |
| POST | `/api/absences/{aid}` | Decide Absence |
| GET | `/api/checkin/{eid}/screen` | The code for a screen in the hall. It changes every 45 seconds, so a photo of it is soon worthless. |
| GET | `/api/meetings/{mid}/screen` | Meeting Screen |
| POST | `/api/meetings/{mid}/checkin` | Only somebody who is invited, and only with the code of this minute. |
| POST | `/api/checkin` | Check In Self |
| GET | `/api/site/card/{number}/{seal}` | For anybody who holds a card. It says only what is needed to know if the card is true. |
| GET | `/api/documents-pick` | Only documents that every member or visitor may read. Leaders' documents never appear here. |
| GET | `/api/events-pick` | Pick Events |
| GET | `/api/nominations` | Nominations |
| POST | `/api/nominations` | Nominate |
| POST | `/api/nominations/{nid}` | Decide Nomination |
| GET | `/api/mentorships/{mid}/sessions` | Only the two people see their meetings. |
| POST | `/api/mentorships/{mid}/sessions` | Add Session |
| PUT | `/api/mentorships/{mid}/sessions/{sid}` | Edit Session |
| GET | `/api/outreach` | Outreach |
| POST | `/api/outreach` | Each member may propose. A project starts only after another person has agreed. |
| PUT | `/api/outreach/{pid}` | Edit Project |
| POST | `/api/outreach/{pid}/decide` | Decide Project |
| POST | `/api/outreach/{pid}/join` | Join |
| POST | `/api/outreach/{pid}/tick` | The coordinator and the helpers tick what is ready. |
| GET | `/api/outreach/{pid}/pdf` | The report of one project. It never holds a name of a person who was helped. |
| POST | `/api/outreach/{pid}/finish` | The result: how many people were helped, never their names. |
| POST | `/api/outreach/{pid}/cancel` | Cancel Project |
| GET | `/api/site/outreach` | Public Projects |
| GET | `/api/designs` | My designs, and the approved ones that everybody may use again. |
| POST | `/api/designs` | New Design |
| PUT | `/api/designs/{did}` | Save Design |
| DELETE | `/api/designs/{did}` | Drop Design |
| POST | `/api/designs/{did}/send` | Send Design |
| POST | `/api/designs/{did}/decide` | Decide Design |

## Leading the choir

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/approvals` | What waits for me, and how far my own requests are. |
| GET | `/api/insights` | Insights |
| GET | `/api/insights.csv` | Insights File |
| POST | `/api/insights/summary` | Only the sums go to the AI service, never a name of a member. |
| GET | `/api/command` | One overview that follows the role. A part that the role may not see is not even counted. |
| GET | `/api/admin/security` | Security |
| POST | `/api/admin/security/{uid}/sign-out` | After a lost phone. The person signs in again with the password. |
| GET | `/api/translations` | Texts |
| POST | `/api/translations` | New Text |
| PUT | `/api/translations/{tid}` | Edit Text |
| DELETE | `/api/translations/{tid}` | Drop Text |
| POST | `/api/translations-draft` | Draft Text |
| POST | `/api/translations/{tid}/send` | Send Text |
| POST | `/api/translations/{tid}/approve` | A person has read it. An English text then appears in the other languages wherever CIMS shows exactly this text. |
| GET | `/api/admin/backups` | Backups |
| POST | `/api/admin/backups` | Back Up |
| POST | `/api/admin/backups/files` | Copy Now |
| POST | `/api/admin/backups/files/bring-back` | Only files that are gone. Nothing that exists is replaced. |
| POST | `/api/admin/backups/restores` | A record of something that a person did in Neon. CIMS cannot see it by itself. |
| POST | `/api/admin/backups/{jid}/test` | Reads the copy back and counts it. The live data is never touched. |
| POST | `/api/admin/backups/{jid}/file` | Download Backup |

## Centres

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/centres/{centre}` | Dashboard |
| GET | `/api/centres/excellence/report` | The musical year on paper, for the leaders. It holds no result of a single person. |
| GET | `/api/centres/{centre}/list.csv` | List File |
| POST | `/api/centres/{centre}/records` | Create |
| GET | `/api/centres/{centre}/records/{rid}` | Read |
| PUT | `/api/centres/{centre}/records/{rid}` | Change |
| DELETE | `/api/centres/{centre}/records/{rid}` | Only something that was never accepted, or that was stopped. Everything else keeps its history. |
| POST | `/api/centres/{centre}/records/{rid}/tick` | One step of a checklist. Everybody who works on it may tick. |
| POST | `/api/centres/production/records/{rid}/stage` | Moves a song one or more steps on the board. The rules about permission and approval stay the same. |
| POST | `/api/centres/{centre}/records/{rid}/status` | State |
| POST | `/api/centres/{centre}/records/{rid}/notes` | Comment |
| GET | `/api/centres/{centre}/people` | Choose |
| POST | `/api/centres/{centre}/records/{rid}/people` | A leader adds somebody. A member adds only himself or herself: as a helper, or as an applicant. |
| POST | `/api/centres/{centre}/records/{rid}/people/{pid}` | Answer Person |
| POST | `/api/centres/{centre}/records/{rid}/files` | Add File |
| GET | `/api/centres/{centre}/records/{rid}/files/{fid}` | Open File |
| POST | `/api/centres/{centre}/records/{rid}/files/{fid}` | Review File |
| DELETE | `/api/centres/{centre}/records/{rid}/files/{fid}` | Drop File |
| GET | `/api/site/centres/{centre}` | Site List |
| POST | `/api/site/centres/{centre}/ask` | Guest |

## Member information

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/info/{token}` | Open Form |
| POST | `/api/info/{token}` | Answer |
| POST | `/api/info/{token}/guest` | A singer without an account. Nothing changes until a leader has checked it. |
| GET | `/api/member-info` | Rounds |
| POST | `/api/member-info` | Start |
| PUT | `/api/member-info/{rid}` | Change |
| POST | `/api/member-info/{rid}` | Step |
| POST | `/api/member-info/answers/{aid}` | Accepting writes the details into the account with the same email. Without an account, a new member is made; the person chooses a password with "Forgot password". |
| GET | `/api/member-info/files/members.pdf` | Members Pdf |
| GET | `/api/member-info/files/{uid}.pdf` | One Pdf |
| GET | `/api/member-info/files/members-with-photos` | Members Excel |

## Plans

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/plans` | Plans |
| POST | `/api/plans` | Make |
| PUT | `/api/plans/{pid}` | Edit |
| DELETE | `/api/plans/{pid}` | Drop |
| GET | `/api/plans/{pid}.pdf` | Plan Pdf |
| GET | `/api/plans/{pid}.csv` | Plan File |
| GET | `/api/passport` | My Passport |
| GET | `/api/passport.pdf` | Passport Pdf |
| GET | `/api/forecast` | Forecast |
| GET | `/api/organisation` | Structure only. Members see names of leaders and counts; lists of people need the right to see members. Never care or money. |

## Virtual rehearsal

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/virtual/{sid}` | Room |
| POST | `/api/virtual/{sid}/here` | Sent every few seconds. Time counts only while the room is open on the screen. |
| PUT | `/api/virtual/{sid}/state` | Conduct |
| POST | `/api/virtual/{sid}/leave` | Leave |
| POST | `/api/virtual/{sid}/opinion` | Opinion |
| GET | `/api/virtual/{sid}/people` | Everybody sees how many came. Names and opinions are for the leaders; an opinion has no name. |

## Offline

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/offline/bundle` | Only what this person may see now. Never money, care, passwords or lists of members, except the attendance sheets of a leader for these days. |
| POST | `/api/offline/sync` | Sync |
| GET | `/api/offline/log` | Log |

## AI agents

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/agents` | Centre |
| POST | `/api/agents/ask` | Work |
| GET | `/api/agents/tasks/{tid}` | Read |
| DELETE | `/api/agents/tasks/{tid}` | Forget |
| POST | `/api/agents/tasks/{tid}/decide` | Decide |
| PUT | `/api/agents/settings/{code}` | Configure |

## Connections

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/connect` | Centre |
| POST | `/api/connect/clients` | A leader registers another system. It has no key until the Admin approves it. |
| PUT | `/api/connect/clients/{cid}` | Edit |
| POST | `/api/connect/clients/{cid}` | Step |
| POST | `/api/connect/webhooks` | Add Hook |
| POST | `/api/connect/webhooks/{wid}` | Hook Step |
| POST | `/api/connect/deliveries/{did}` | Again |

## API version 1

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/v1` | What this API offers. No key is needed here. |
| GET | `/api/v1/events` | Public activities from today on, at most 100. |
| GET | `/api/v1/songs` | Public song list, without words or notes. |
| GET | `/api/v1/news` | The last 30 public articles. |
| GET | `/api/v1/partners` | Partner choirs that a leader published. Never contact details. |
| GET | `/api/v1/heritage` | The archive, only entries that may be shared. |
| GET | `/api/v1/numbers` | Counts only. |
| POST | `/api/v1/collaboration-requests` | Another platform sends the wish of a choir. A leader answers it in CIMS. |
| GET | `/api/v1/calendar.ics` | Public activities for Google Calendar, Outlook or a phone. No key is needed. |

## Official documents

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/papers` | Papers |
| GET | `/api/papers/{code}` | Paper |
| PUT | `/api/papers/{code}` | Write |
| POST | `/api/papers/{code}` | Step |
| GET | `/api/papers/{code}/pdf` | As Pdf |
| GET | `/api/papers/{code}/editions/{number}` | Edition |
| GET | `/api/site/papers` | Site Papers |
| GET | `/api/site/papers/{code}` | Site Paper |
| GET | `/api/site/papers/{code}/pdf` | Site Pdf |

## Academies

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/courses/{academy}` | Dashboard |
| POST | `/api/courses/{academy}` | Create |
| POST | `/api/courses/{academy}/examples` | The first courses, as drafts. |
| GET | `/api/course/options/{academy}` | The lists for the course form. |
| GET | `/api/course/{cid}` | Read |
| PUT | `/api/course/{cid}` | Change |
| DELETE | `/api/course/{cid}` | Remove |
| POST | `/api/course/{cid}/status` | State |
| POST | `/api/course/{cid}/join` | Join |
| POST | `/api/course/{cid}/leave` | Leave |
| POST | `/api/course/{cid}/people` | Assign |
| POST | `/api/course/{cid}/lessons/{lid}` | A learner finishes a lesson. An exercise that needs a check waits for the teacher. |
| POST | `/api/course/{cid}/check` | Check |
| POST | `/api/course/{cid}/finish` | The verification. Only then a certificate is possible. |
| POST | `/api/course/{cid}/certificate` | Certificate |

## Belonging

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/belonging` | Overview |
| PUT | `/api/belonging/{uid}` | Companion |
| POST | `/api/belonging/{uid}/step` | Step |
| POST | `/api/belonging/all-known` | For a choir that has just started with CIMS: everybody on the list already knows the choir. |
| POST | `/api/belonging/{uid}/finish` | Finish |
| POST | `/api/belonging/family-day/{rid}/teams` | Teams |
| POST | `/api/belonging/family-day/{rid}/invite` | Former members get one invitation. They answer in the alumni area. |

## Accountability

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/scorecard` | Read Scorecard |
| GET | `/api/scorecard/pdf` | Print Scorecard |
| GET | `/api/engagement` | Engagement |
| GET | `/api/transparency` | Members read the approved reports. People of the finance team also see what is still open. |
| PUT | `/api/transparency/reports` | Write Report |
| POST | `/api/transparency/reports/{rid}` | Report Step |
| GET | `/api/transparency/reports/{rid}/pdf` | Report Paper |

## Media, partners and public numbers

| Method | Address | What it does |
| --- | --- | --- |
| POST | `/api/centres/media/records/{rid}/publish` | An approved publication becomes an article of the website, today or on a later day. A picture goes with it only when the people agreed. |
| GET | `/api/site/publications/{rid}` | Read Edition |
| GET | `/api/site/publications/{rid}/pdf` | Edition Paper |
| GET | `/api/centres/magazine/records/{rid}/pdf` | Edition Proof |
| GET | `/api/public-numbers` | Manage Numbers |
| PUT | `/api/public-numbers/{code}` | A number that CIMS cannot count, with its source. The old value stays on the website until a second leader approves the new one. |
| POST | `/api/public-numbers/{code}` | Decide Number |
| GET | `/api/site/numbers` | Numbers Page |

## Annual planner

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/planner` | Planner |
| GET | `/api/planner/choices` | Choices |
| POST | `/api/planner/check` | Before saving: does it fit? A warning, never a refusal. |
| POST | `/api/planner/repeat` | The same activity on fixed days of the week. Members hear about it once, not for each date. |
| POST | `/api/planner/copy` | Last year as a draft for the next one: same week, same day of the week. A leader checks each date before it is published. |
| POST | `/api/planner/events/{eid}/publish` | Publish |
| GET | `/api/planner/list.csv` | List File |
| GET | `/api/planner/calendar.ics` | My activities for the calendar of the phone. No birthdays and no deadlines, because the file can be passed on. |
| GET | `/api/planner/year.pdf` | The year on paper, for the wall: published activities of the whole choir. No birthdays, no meetings and no deadlines. |

## Storage and start

| Method | Address | What it does |
| --- | --- | --- |
| GET | `/api/admin/storage` | Storage |
| POST | `/api/admin/storage/test` | Test |
| POST | `/api/admin/storage/move` | Move |
| POST | `/api/admin/storage/compact` | Compact |
| POST | `/api/admin/storage/purge` | Purge |
| GET | `/api/start` | Start |
| POST | `/api/start` | Tick |
