# Put CIMS online

Checked against the Vercel documentation in December 2026. Check the current limits and prices of each service before launch: free plans are limited and can change.

## 1. GitHub

Create a **private** repository and push this folder. `.gitignore` already leaves out `.env`, passwords and uploads.

## 2. Picture storage

**Trial site:** set `STORAGE_BACKEND` to `database` and skip this section. Pictures are then kept in PostgreSQL and use its space, so change to `s3` when you have many. Pictures uploaded earlier keep working, and **System > Storage** in CIMS moves them with one button.

**Permanent site:** Vercel's disk is temporary, so uploaded pictures need outside storage. Create a **private** bucket at Cloudflare R2, Supabase Storage or any S3-compatible service. Make an access key limited to that bucket.

## 3. Server project

In Vercel choose **Add New > Project**, select the repository and set **Root Directory** to `backend`. Add these environment variables for Production:

| Name | Value |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `DATABASE_URL`, `DATABASE_URL_DIRECT` | from Neon |
| `APP_URL` | the public website address, with `https://` |
| `APP_ENCRYPTION_KEY`, `CRON_SECRET`, `PROXY_SECRET` | values from `python -m app.cli new-key`. For a database that is already in use, keep its `APP_ENCRYPTION_KEY` |
| `STORAGE_BACKEND` | `s3`, or `database` for a trial |
| `S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `S3_REGION` | from your storage |
| `SMTP_...` | from your email service |

If something required is missing, `/api/health` names it.

Create the production tables from your own computer. Put the production connection strings in `.env` for a moment, then run `alembic upgrade head` and `app.cli seed` as in the setup guide. Do the same after each update that has a new migration, **before** you deploy it.

## 4. Website project

Add the same repository a second time with **Root Directory** `frontend`:

| Name | Value |
| --- | --- |
| `BACKEND_URL` | the address of the server project |
| `SITE_URL` | the public website address |
| `PROXY_SECRET` | the same value as in the server project |

Connect your own domain to this project. `APP_URL` and `SITE_URL` must be exactly that address. Changing `BACKEND_URL` needs a new deployment.

Use a separate Neon branch and separate keys for Preview deployments, so tests never touch real members.

## 5. Email

Any SMTP service works. Verify your sending domain there (SPF and DKIM), or messages may land in spam. CIMS records whether the mail server **accepted** a message. That is not proof that it was delivered.

## 6. Google and Microsoft sign-in

Register an application with each provider and allow exactly these return addresses:

    https://YOUR-SITE/api/auth/oauth/google/callback
    https://YOUR-SITE/api/auth/oauth/microsoft/callback

- Google Cloud Console: OAuth client of type **Web application**; scopes `openid`, `email`, `profile`.
- Microsoft Entra: account type **any organizational directory and personal accounts**; platform **Web**.

Put the client IDs and secrets in the server project and deploy again. The buttons become active by themselves.

## 7. Daily job

`backend/vercel.json` runs birthdays, activity, task and practice reminders at 04:00 UTC, which is 06:00 in Kigali. On Vercel's Hobby plan a job runs at most once a day, at any minute of that hour. If a run is missed, open **Birthday greetings > Run now**. It never greets the same person twice in a year.

## 8. Backup, restore and rollback

- Backup, every week and before each update: `pg_dump "DIRECT_CONNECTION_STRING" -Fc -f cims.dump`. Keep it encrypted and away from GitHub. It does not contain pictures, so also copy the storage bucket.
- Restore into a **new** empty database and test it: `pg_restore --no-owner -d "NEW_CONNECTION_STRING" cims.dump`.
- To go back to an older version, choose **Instant Rollback** in both Vercel projects. If a migration changed tables, restore the backup too.
- Keep `APP_ENCRYPTION_KEY` in a password manager. Without it, enter the AI keys again, and reset the password of people who use two-step sign-in.

## Before launch

- [ ] Real staff names and emails; `staff-accounts.txt` deleted
- [ ] Two-step sign-in on for every leader
- [ ] Phone, email and location checked in **Design and banner > Contact**
- [ ] Privacy Policy and Terms reviewed by the leadership (they are drafts)
- [ ] Permission for every photo and song
- [ ] Kinyarwanda, French and Kiswahili words reviewed by fluent speakers
- [ ] One backup restored as a test
