# CIMS – Chorale Illuminatio Management System

Website: Next.js, React, TypeScript, Tailwind CSS (`frontend`). Server: Python, FastAPI, SQLAlchemy, Alembic (`backend`). Database: PostgreSQL (`database/schema.sql`).

1. Run it on your computer: [docs/1-setup-windows.md](docs/1-setup-windows.md)
2. Put it online: [docs/2-deploy-vercel.md](docs/2-deploy-vercel.md)
3. What is finished and what is planned: [docs/3-features.md](docs/3-features.md)
4. Daily use, and who does what: [docs/4-admin-guide.md](docs/4-admin-guide.md)
5. Already using the first version: [docs/5-upgrade.md](docs/5-upgrade.md)
6. For members: [docs/8-member-guide.md](docs/8-member-guide.md)
7. Technical maintenance: [docs/9-maintenance.md](docs/9-maintenance.md)
8. List of the API: [docs/10-api.md](docs/10-api.md)
9. Institutional programme and its phases: [docs/11-institution-programme.md](docs/11-institution-programme.md)
10. YouTube upload and private videos: [docs/7-youtube-and-videos.md](docs/7-youtube-and-videos.md)

## How the parts work together

The browser talks only to the website. Requests to `/api` are passed on to FastAPI, which checks every permission and is the only part that reads the database. AI keys are entered in the dashboard and stored encrypted.

    backend/app/core        settings, database, passwords, permissions, request checks
    backend/app/models.py   all database tables
    backend/app/schemas.py  validation of everything that can be edited
    backend/app/api/routes  the API, one file for each area
    backend/app/services    email, picture storage, notifications
    backend/app/ai          AI services and assistants
    backend/alembic         database migrations
    backend/tests           automatic tests
    frontend/app            pages
    frontend/components     page parts; the dashboards are in components/admin
    frontend/lib/i18n.ts    interface words in English, Kinyarwanda, French and Kiswahili

## After you change a database table

    .venv\Scripts\python -m alembic revision --autogenerate -m "what changed"
    .venv\Scripts\python -m alembic upgrade head

## Tests

Create an empty PostgreSQL database whose name contains `test`. The tests erase it.

    .venv\Scripts\python -m pip install -r requirements-dev.txt
    $env:TEST_DATABASE_URL="postgresql://postgres:PASSWORD@localhost:5432/cims_test"
    .venv\Scripts\python -m pytest
