"""Local demo policy for a single Uvicorn process."""
import json
import math
import os
import secrets
import time
from collections import deque

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


def load_tokens():
    raw = os.getenv("TASK6_USER_TOKENS")
    if raw is None:
        return {}
    values = json.loads(raw)
    if not isinstance(values, dict) or not values:
        raise ValueError("Expected a nonempty user token mapping")
    result = {}
    for key, token in values.items():
        if (not key.isdecimal() or str(int(key)) != key or not 0 < int(key) <= 2147483647
                or not isinstance(token, str) or len(token) < 32 or not token.isascii()
                or not token.isprintable() or " " in token or token in result):
            raise ValueError("Invalid user ID or token configuration")
        result[token] = int(key)
    return result


TOKENS = load_tokens()
LIMIT = int(os.getenv("TASK6_REQUESTS_PER_MINUTE", "120"))
if not 1 <= LIMIT <= 10000:
    raise ValueError("Invalid request limit")
windows = {}


def current_user_id(request: Request):
    if not TOKENS:
        return 1  # Local single-user compatibility mode
    scheme, _, supplied = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() == "bearer" and supplied.isascii():
        for token, user_id in TOKENS.items():
            if secrets.compare_digest(token, supplied):
                return user_id
    raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})


def retry_delay(client, now):
    # Called synchronously on the API event loop. Bound the number of clients.
    if client not in windows and len(windows) >= 4096:
        for key in list(windows):
            if windows[key][-1] <= now - 60:
                del windows[key]
        if len(windows) >= 4096:
            return 60
    history = windows.setdefault(client, deque())
    while history and history[0] <= now - 60:
        history.popleft()
    if len(history) >= LIMIT:
        return math.ceil(history[0] + 60 - now)
    history.append(now)
    return 0


async def api_policy(request, call_next):
    if not request.url.path.startswith("/api/"):
        return await call_next(request)
    delay = retry_delay(request.client.host if request.client else "unknown", time.monotonic())
    if delay:
        response = JSONResponse({"detail": "Too many requests"}, status_code=429,
                                headers={"Retry-After": str(delay)})
    else:
        response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
