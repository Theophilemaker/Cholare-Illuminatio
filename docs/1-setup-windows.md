# Run CIMS on Windows 11

## 1. Install the programs

- Python 3.12 or 3.13 from python.org. Tick **Add python.exe to PATH**.
- Node.js 22 LTS or newer from nodejs.org.
- Git from git-scm.com, for GitHub later.

## 2. Create the database

Create a free project at neon.tech and name the database `cims`. Choose **Connect** and copy two connection strings: one with **Connection pooling** on, one with it off. (PostgreSQL installed on your own computer also works.)

## 3. Start the server

Open PowerShell in the `backend` folder:

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    copy .env.example .env
    .venv\Scripts\python -m app.cli new-key
    .venv\Scripts\python -m app.cli new-key
    notepad .env

In `.env`, set:

- `DATABASE_URL`: the pooled connection string
- `DATABASE_URL_DIRECT`: the other connection string
- `APP_ENCRYPTION_KEY` and `CRON_SECRET`: the two random values you just made

Save the file, then create the tables and the staff accounts, and start:

    .venv\Scripts\python -m alembic upgrade head
    .venv\Scripts\python -m app.cli seed
    .venv\Scripts\python -m uvicorn app.main:app --port 8000

Leave this window open. The API description is at http://localhost:8000/api/docs.

## 4. Start the website

Open a second PowerShell window in the `frontend` folder:

    copy .env.example .env.local
    npm install
    npm run dev

Open http://localhost:3000. If PowerShell says that scripts are disabled, type `npm.cmd` instead of `npm`.

## 5. First sign-in

`backend\staff-accounts.txt` holds the sign-in email and temporary password of each position. Everyone must choose a new password at the first sign-in.

1. Sign in as Admin.
2. Open **Staff accounts and roles** and put in each person's real name and real email address. The starting addresses are only placeholders, so a "forgot password" email would not reach anyone.
3. Give each person their own line in private. Then delete `staff-accounts.txt`.

## Testing without email

Until SMTP is set, no email is sent. In development, the confirmation link appears in the server window. A leader can also open the person in **Members** and choose **I checked this email address myself**.

## Testing the app installation

The installable app works only with the finished build:

    npm run build
    npm run start

Then use Chrome or Edge at http://localhost:3000. The install icon appears at the right of the address bar, and the **Install App** button is in the footer.

## Problems

| What you see | What to do |
| --- | --- |
| "We cannot load this page right now" | Start the server window (step 3) |
| `password authentication failed` | Copy the connection string from Neon again |
| "This request did not come from the CIMS website" | `APP_URL` must be exactly the address in your browser |
| Nobody can sign in | `.venv\Scripts\python -m app.cli reset admin@choraleilluminatio.rw` |
