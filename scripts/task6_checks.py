"""Run with Python inside the API image. No live database, queue or HTTP traffic."""
import asyncio
import json
import os
import secrets
import time
from types import SimpleNamespace
from unittest.mock import patch

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
tokens = {str(i): secrets.token_urlsafe(32) for i in (1, 2)}
os.environ["TASK6_USER_TOKENS"] = json.dumps(tokens)
os.environ["TASK6_REQUESTS_PER_MINUTE"] = "3"

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from app import main

engine = create_engine("sqlite://", poolclass=StaticPool,
                       connect_args={"check_same_thread": False})
main.SessionLocal.configure(bind=engine)
main.Base.metadata.create_all(engine)
main.logger.disabled = True
with main.SessionLocal() as db:
    db.add_all([main.User(id=i, email=f"user{i}@example.invalid") for i in (1, 2)])
    db.commit()


async def request(path, user=1, client="test", payload=None):
    headers = [(b"content-type", b"application/json"), (b"idempotency-key", b"sample")]
    if user:
        headers.append((b"authorization", b"Bearer " + tokens[str(user)].encode()))
    scope = dict(type="http", method="POST" if payload else "GET", path=path,
                 headers=headers, query_string=b"", client=(client, 1),
                 http_version="1.1", scheme="http", server=("test", 80))
    messages = []
    sent = False

    async def receive():
        nonlocal sent
        if sent:
            await asyncio.Event().wait()
        sent = True
        return dict(type="http.request", body=json.dumps(payload).encode())

    async def send(message):
        messages.append(message)

    start = time.perf_counter()
    await main.app(scope, receive, send)
    elapsed = (time.perf_counter() - start) * 1000
    head = messages[0]
    body = json.loads(b"".join(m.get("body", b"") for m in messages))
    return head["status"], dict(head["headers"]), body, round(elapsed, 2)


async def check():
    credits = "/api/demo/credits"
    results = [await request(credits, client="quota") for _ in range(5)]
    codes = [r[0] for r in results]
    headers = results[0][1]
    print("Synthetic credits reads, limit setting 3/minute:", codes)
    print("ASGI milliseconds:", [r[3] for r in results])
    print("Cache-Control:", headers.get(b"cache-control"))
    print("X-Content-Type-Options:", headers.get(b"x-content-type-options"))
    assert (await request("/health", None))[0] == 200
    print("Health: 200")
    if os.getenv("TASK6_BASELINE") == "1":
        return
    assert codes == [200, 200, 200, 429, 429]
    assert int(results[-1][1][b"retry-after"]) > 0
    assert headers[b"cache-control"] == b"no-store"
    assert headers[b"x-content-type-options"] == b"nosniff"
    payload = {"product_name": "Fictional pencil"}
    with patch.object(main.generation_queue, "enqueue", return_value=SimpleNamespace(id="fake")) as queue:
        for user in (1, 2):
            async def submit():
                return await request("/api/generate", user, f"writer{user}", payload)
            status, _, data, _ = await submit()
            assert status == 202
            assert (await submit())[2]["job_id"] == data["job_id"]
            assert (await request("/api/jobs/" + data["job_id"], user, f"reader{user}"))[0] == 200
            assert (await request(credits, user, f"reader{user}"))[2]["reserved"] == 10
        assert queue.call_count == 2
    print("Two users: own job reads, idempotency and one reservation each passed")


asyncio.run(check())

# Local policy contracts only. No network requests, passwords or real accounts.
from fastapi import HTTPException, Request
from app.api_policy import current_user_id

try:
    current_user_id(Request({"type": "http", "headers": []}))
except HTTPException as exc:
    assert exc.status_code == 401
else:
    raise AssertionError("Expected the empty identity to be rejected")
print("Empty identity dependency: 401")

with main.SessionLocal() as db:
    rows = db.query(main.GenerationJob).all()
    assert len(rows) == 2 and {row.user_id for row in rows} == {1, 2}
    for row in rows:
        for account in (1, 2):
            try:
                result = main.get_job_status(row.id, user_id=account)
            except HTTPException as exc:
                assert account != row.user_id and exc.status_code == 404
            else:
                assert account == row.user_id and result["job_id"] == row.id
    db.get(main.User, 2).credits_available = 77
    db.commit()
    assert main.get_demo_credits(user_id=1)["available"] == 90
    assert main.get_demo_credits(user_id=2)["available"] == 77
print("SQLite handler contracts: 2 owner matches, 2 non-owner exclusions (404), distinct balances")
