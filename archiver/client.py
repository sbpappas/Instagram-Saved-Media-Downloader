"""Thin wrapper around instagrapi.Client: conservative request pacing by default.

Kept as a single small function so the rest of the codebase never
constructs a raw instagrapi.Client directly -- if the pacing defaults need
to change, this is the one place to do it.
"""

from __future__ import annotations

from instagrapi import Client


def build_client(delay_range: tuple[float, float] = (1.0, 3.0)) -> Client:
    """A fresh, unauthenticated instagrapi client with randomized delays
    between private-API requests, to keep request volume low and avoid
    looking like a bot hammering the API in a tight loop.
    """
    client = Client()
    client.delay_range = list(delay_range)
    return client
