"""Local synthetic demo. Never print the generated credentials."""
import json
import secrets
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

path = Path(__file__).resolve().parents[1] / ".task6" / "local.env"
if sys.argv[1] == "init":
    path.parent.mkdir(mode=0o700, exist_ok=True)
    if not path.exists():
        with path.open("x") as out:
            for key in ("OWNER","API","WORKER","ONE","TWO"):
                print("T6_" + key, secrets.token_urlsafe(36), sep="=", file=out)
    sys.exit()

config = dict(line.split("=",1) for line in path.read_text().splitlines())


def call(route, data=None):
    headers = {"Authorization": "Bearer " + config["T6_ONE"],
               "Content-Type": "application/json", "Idempotency-Key": "task6-pencil-v1"}
    if data is not None:
        headers["X-Generation-Challenge"] = call("/api/challenge")["challenge"]
    req = Request("http://127.0.0.1:18000" + route, data, headers)
    start = time.perf_counter()
    try:
        response = urlopen(req, timeout=5)
    except HTTPError as exc:
        response = exc
    with response:
        raw = response.read()
        elapsed = round((time.perf_counter()-start)*1000, 2)
        print(req.get_method(), route.split("/")[2], response.status, elapsed, "ms", flush=True)
        if response.status == 429:
            return None
        if response.status not in (200,202):
            raise RuntimeError("Unexpected status")
        assert response.headers["X-Frame-Options"] == "DENY"
        assert response.headers["Cache-Control"] == "no-store"
        result = json.loads(raw)
        expected = {
            "challenge": {"challenge", "expires_in"},
            "demo": {"available", "reserved", "spent"},
            "jobs": {"job_id", "status", "product_name", "attempt_count", "result_url", "error_message"},
        }
        kind = route.split("/")[2]
        if kind == "generate":
            allowed = [expected["jobs"], {"job_id", "status", "message"}]
            assert set(result) in allowed
        else:
            assert set(result) == expected[kind]
        print("Response fields", kind, sorted(result))
        return result


if sys.argv[1] == "job":
    body = json.dumps({"product_name":"Fictional pencil"}).encode()
    job = call("/api/generate", body)
    assert call("/api/generate", body)["job_id"] == job["job_id"]
    for _ in range(24):
        result = call("/api/jobs/" + job["job_id"])
        if result["status"] == "COMPLETED":
            break
        time.sleep(5)
    assert result["status"] == "COMPLETED" and result["result_url"].startswith("demo://")
    balance = call("/api/demo/credits")
    assert balance == {"available":90, "spent":10, "reserved":0}
    print("Worker completed, duplicate returned same ID, demo URI, settled balance", balance)
elif sys.argv[1] == "quota":
    results = [call("/api/demo/credits") is not None for _ in range(5)]
    assert results == [True, True, True, False, False]
    print("5 synthetic reads, 3 accepted, 2 limited. Cache and frame headers passed.")

