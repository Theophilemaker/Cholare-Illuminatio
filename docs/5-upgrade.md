# Move from an older version to this one

## The easy way (from version 18.2)

1. Save the file `CIMS-v….zip` in your Downloads folder. Do not open it.
2. Open the folder `Cholare-Illuminatio` and double-click **Update CIMS**.
3. Wait for the green word **DONE**. The website is new about 3 minutes later.

If you see a red **STOP**, read the sentence behind it and correct that. Starting the program again is always safe. It never deletes your files, and it refuses to send passwords or secret files to GitHub.


Your members, pictures and texts stay. Make a backup first (see the deployment guide, section 8).

1. Stop both PowerShell windows with **Ctrl + C**.
2. Unzip the new version into a **new** folder.
3. Copy these from the old `backend` folder into the new one: `.env`, the `storage` folder (your uploaded pictures) and `staff-accounts.txt` if you still need it.
4. Copy `.env.local` from the old `frontend` folder into the new one.
5. In the new `backend` folder:

       python -m venv .venv
       .venv\Scripts\python -m pip install -r requirements.txt
       .venv\Scripts\python -m alembic upgrade head
       .venv\Scripts\python -m app.cli seed

   This adds the new tables, gives the new permissions to the existing roles, and adds the finance categories. It does not change your accounts or content.
6. In the new `frontend` folder run `npm install`, then start both parts as before.

If you keep the project in GitHub, copy the new files over the old ones instead, and check the changes before you commit.
