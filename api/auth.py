"""Authentication, user isolation, and demo mode rate-limiting."""

import os
import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import date

import jwt
from fastapi import Header, HTTPException, Request, status


@dataclass
class UserContext:
    user_id: str
    is_demo: bool
    collection_name: str


# In-memory rate limiters for demo mode (per-IP hourly + global daily Gemini cap)
_DEMO_IP_REQUESTS: dict[str, list[float]] = defaultdict(list)
_DEMO_DAILY_GEMINI_CALLS: dict[str, int] = defaultdict(int)

DEMO_IP_LIMIT_PER_HOUR = int(os.getenv("DEMO_IP_LIMIT_PER_HOUR", "15"))
DEMO_GLOBAL_DAILY_CAP = int(os.getenv("DEMO_GLOBAL_DAILY_CAP", "200"))


def get_current_user(
    authorization: str | None = Header(default=None),
    x_demo_mode: str | None = Header(default=None),
) -> UserContext:
    """Verify JWT token (Supabase/Clerk) or allow read-only demo mode."""
    if x_demo_mode and x_demo_mode.lower() == "true":
        return UserContext(
            user_id="demo",
            is_demo=True,
            collection_name="doc_qa_demo",
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header.",
        )

    token = authorization.split(" ", 1)[1].strip()
    jwt_secret = os.getenv("SUPABASE_JWT_SECRET") or os.getenv("AUTH_JWT_SECRET")

    try:
        if jwt_secret:
            payload = jwt.decode(
                token,
                jwt_secret,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
        else:
            # Fallback for local dev/testing when no secret is configured
            payload = jwt.decode(token, options={"verify_signature": False})
        user_id = str(payload.get("sub") or "")
        if not user_id:
            raise ValueError("Missing 'sub' claim")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {exc}",
        ) from exc

    safe_id = "".join(c if c.isalnum() or c in "_-" else "_" for c in user_id)
    return UserContext(
        user_id=user_id,
        is_demo=False,
        collection_name=f"doc_qa_{safe_id}",
    )


def enforce_demo_limits(request: Request, user: UserContext) -> None:
    """Enforce per-IP hourly limit and global daily Gemini cap in demo mode."""
    if not user.is_demo:
        return

    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window_start = now - 3600
    recent = [t for t in _DEMO_IP_REQUESTS[client_ip] if t > window_start]
    if len(recent) >= DEMO_IP_LIMIT_PER_HOUR:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demo rate limit exceeded for this IP. Please try again later or sign in.",
        )
    recent.append(now)
    _DEMO_IP_REQUESTS[client_ip] = recent

    today = date.today().isoformat()
    if _DEMO_DAILY_GEMINI_CALLS[today] >= DEMO_GLOBAL_DAILY_CAP:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Global daily demo quota reached. Please sign in with your own account.",
        )
    _DEMO_DAILY_GEMINI_CALLS[today] += 1
