"""Spec 006 – load test for GET /tickets/{id}/similar (Mini-Project 2 latency: p95 < 1.5 s locally).

1. Start the API:  uv run uvicorn app.main:app --port 8001
2. Run (another terminal, in backend/):
   uv run locust -f eval/locustfile.py --headless -u 5 -r 5 -t 30s --host http://127.0.0.1:8001 --csv eval/kb_latency
Signs in as LOCUST_EMAIL (default user0@example.com). Local runs only: the token is created from the
local database and JWT_SECRET in backend/.env, so no password is needed. Set LOCUST_PASSWORD to log in
through /auth/token instead.
Set KB_QUERY_CACHE=0 on the API to measure every request with a fresh embedding call.
"""
import os
import random
import sys
from pathlib import Path

from locust import HttpUser, between, task
from locust.exception import StopUser

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

EMAIL = os.environ.get("LOCUST_EMAIL", "user0@example.com")


def local_token() -> str:
    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import User
    from app.security import create_access_token

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == EMAIL))
        if user is None:
            raise SystemExit(f"No user {EMAIL} in the local database")
        return create_access_token(user.id, user.role.value)


TOKEN = None if os.environ.get("LOCUST_PASSWORD") else local_token()


class Agent(HttpUser):
    wait_time = between(0.2, 0.5)

    def on_start(self):
        token = TOKEN
        if token is None:
            r = self.client.post("/auth/token", data={"username": EMAIL, "password": os.environ["LOCUST_PASSWORD"]})
            if r.status_code != 200:
                print(f"Login failed ({r.status_code}): check LOCUST_EMAIL / LOCUST_PASSWORD. Stopping this user.")
                raise StopUser()
            token = r.json()["access_token"]
        self.client.headers["Authorization"] = f"Bearer {token}"
        page = self.client.get("/tickets?page_size=50", name="/tickets").json()
        self.ticket_ids = [t["id"] for t in page["items"]] or [1]

    @task
    def similar(self):
        tid = random.choice(self.ticket_ids)
        self.client.get(f"/tickets/{tid}/similar", name="/tickets/[id]/similar")
