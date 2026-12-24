# Technical maintenance

For the Admin or the person who looks after the code.

## Every week

1. Open **System > Developer > Health**. Every line should be green.
2. Open **System > Automation Centre**. Look at "Needs attention".

## Every month

1. Make a complete backup with `pg_dump` (see the deployment guide, section 8). Keep it encrypted.
2. Download the backup of the records under **System > Developer > Backup**.
3. Open **Activity log and undo**. Look for sign-ins or changes that you do not know.
4. Remove the access of people who left an office. A leadership handover shows what must be passed on.

## Every three months

1. Restore one backup into a new Neon branch and open it. A backup that was never tested is not a backup.
2. Look for updates: `npm outdated` in `frontend`, and `python -m pip list --outdated` in `backend`. Update on your own computer first, run the tests, then push.

## How the parts fit

| Part | Where | Note |
| --- | --- | --- |
| Website and dashboard | `frontend`, Next.js on Vercel | Sends every `/api` address to the server |
| Server | `backend`, FastAPI on Vercel | Checks every permission again |
| Database | Neon PostgreSQL | Changed only by Alembic |
| Daily run | Cron job in Vercel | Needs `CRON_SECRET` |

## Change the database

1. Change `backend/app/models.py`.
2. `python -m alembic revision --autogenerate -m "short text"`, then read the new file.
3. `python -m alembic upgrade head`, first on your own computer or a Neon branch.
4. `python -m alembic check` must say that nothing is missing.

Never change a migration that has already run online.

## Run the tests

They need an empty PostgreSQL database that may be deleted. **Never use the real database.**

    $env:TEST_DATABASE_URL = "postgresql://USER@localhost:5432/cims_test"
    python -m pytest -q

## Add or correct a translation

Use **System > Languages**. No code is needed.

## When something breaks

| What you see | What to do |
| --- | --- |
| The website is broken after a push | Vercel > Deployments > last good one > Promote to Production, in both projects |
| "Tables are up to date" is red | `python -m alembic upgrade head` in `backend` |
| Saved AI keys stopped working | `APP_ENCRYPTION_KEY` was changed. Put the old value back |
| Nobody gets birthday greetings | Look at the cron job and `CRON_SECRET` in Vercel |
| A key or password was seen by somebody | Change it at once: in Neon (Roles > Reset password) or at the service. Then change it in Vercel and redeploy |

## Never do this

- Never put `.env`, a connection string or `staff-accounts.txt` in GitHub or in a chat.
- Never change `APP_ENCRYPTION_KEY`.
- Never use `git push --force`.
