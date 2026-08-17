"""
Session handling.

Deliberately avoids ever asking for (or storing) an Instagram *password*.
Instead:

1. You log into instagram.com normally, in your own browser, and copy the
   `sessionid` cookie that login creates.
2. `login_with_sessionid()` hands that cookie to instagrapi once, then
   immediately persists the resulting session (cookies + device info) to
   disk so every later run can reuse it via `load_session()` without
   touching the browser again.

Because the login itself happened in a real browser, it looks like an
entirely ordinary login from Instagram's point of view -- this tool only
ever makes authenticated *read* requests afterward, using that
already-established session.
"""

from __future__ import annotations

from pathlib import Path

from instagrapi import Client

from .client import build_client

DEFAULT_SESSION_PATH = Path.home() / ".instagram-saved-archiver" / "session.json"


class SessionError(RuntimeError):
    """Raised when no valid session is available; the fix is always
    `archiver login`."""


def login_with_sessionid(sessionid: str, session_path: Path = DEFAULT_SESSION_PATH) -> Client:
    client = build_client()
    client.login_by_sessionid(sessionid)

    session_path = Path(session_path)
    session_path.parent.mkdir(parents=True, exist_ok=True)
    client.dump_settings(session_path)
    # Session files contain live auth cookies -- keep them off the record
    # for anyone but the owning user.
    session_path.chmod(0o600)

    return client


def load_session(session_path: Path = DEFAULT_SESSION_PATH) -> Client:
    session_path = Path(session_path)
    if not session_path.exists():
        raise SessionError(
            f"No saved session at {session_path}. Run `archiver login` first."
        )

    client = build_client()
    client.load_settings(session_path)
    return client
