"""Starts the server in a fresh process with good and bad settings."""
import json
import os
import subprocess
import sys

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/cims_test")
GOOD = {"ENVIRONMENT": "production", "STORAGE_BACKEND": "database", "APP_URL": "https://x.example", "APP_ENCRYPTION_KEY": "k" * 20, "CRON_SECRET": "c" * 20,
        "PROXY_SECRET": "p" * 20, "DATABASE_URL": "postgresql://u:topsecret@ep-none.invalid/neondb"}
CODE = """import json
from fastapi.testclient import TestClient
from app.main import app
r = TestClient(app).get('/api/health'); print(json.dumps([r.status_code, r.json()]))"""


def start(**changes):
    env = {k: v for k, v in os.environ.items() if k not in (*GOOD, "DATABASE_URL_DIRECT", "SMTP_HOST")} | {k: v for k, v in {**GOOD, **changes}.items() if v is not None}
    r = subprocess.run([sys.executable, "-c", CODE], env=env, capture_output=True, text=True)
    assert "topsecret" not in r.stdout, r.stdout
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_missing_settings_are_named():
    code, d = start(CRON_SECRET=None, PROXY_SECRET="", DATABASE_URL=None)
    assert code == 503 and all(n in d["message"] for n in ("CRON_SECRET", "PROXY_SECRET", "DATABASE_URL"))


def test_bad_number_and_unknown_host_do_not_leak():
    assert start(SMTP_PORT="abc")[1]["message"].startswith("SMTP_PORT")
    code, d = start()
    assert code == 503 and "server name" in d["message"]


def test_messy_pasting_is_cleaned():
    code, d = start(ENVIRONMENT=" Production \n", STORAGE_BACKEND='"database"\r\n', APP_URL=" https://x.example/ ", SMTP_PORT="", CRON_SECRET=" " + "c" * 20 + "\n",
                    DATABASE_URL="psql 'postgresql://u:topsecret@ep-none.invalid/neondb'\n")
    assert code == 503 and "server name" in d["message"]  # every setting was accepted; only the invented host is unknown
