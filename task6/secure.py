"""Authenticated deployment. The migration container provisions the schema."""
import secrets
from fastapi import Depends, HTTPException, Request
from app.api_policy import TOKENS, current_user_id
from app.main import app
from app.queue import redis_connection

if not TOKENS:
    raise RuntimeError("The secured deployment requires a token mapping")


def authenticated_request(request: Request):
    user = current_user_id(request)
    if request.method == "POST" and request.url.path == "/api/generate":
        answer = request.headers.get("x-generation-challenge", "")
        if len(answer) != 43 or not redis_connection.getdel(f"challenge:{user}:{answer}"):
            raise HTTPException(403, "Fresh generation challenge required")
    return user


app.dependency_overrides[current_user_id] = authenticated_request


@app.get("/api/challenge")
def challenge(user: int = Depends(current_user_id)):
    """Single-use freshness check for API clients, not proof of a human."""
    value = secrets.token_urlsafe(32)
    redis_connection.set(f"challenge:{user}:{value}", "1", ex=30)
    return {"challenge": value, "expires_in": 30}
