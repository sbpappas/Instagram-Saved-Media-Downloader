"""
Wraps instagrapi's Saved Collections endpoints.

Instagram always exposes one default pseudo-collection (commonly named
"All posts") containing *every* saved item regardless of whether it's
also filed into a custom collection. We deliberately don't treat that one
like the others -- syncing it by default would duplicate every item into
a giant catch-all folder alongside its real collection. Callers decide
whether to include it (see cli.py's `--include-uncategorized`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

from instagrapi import Client

DEFAULT_COLLECTION_NAMES = {"all posts"}  # matched case-insensitively


@dataclass
class SavedCollection:
    id: str
    name: str
    media_count: int
    is_default: bool


def list_collections(client: Client) -> list[SavedCollection]:
    return [
        SavedCollection(
            id=str(item.id),
            name=item.name,
            media_count=item.media_count,
            is_default=item.name.strip().lower() in DEFAULT_COLLECTION_NAMES,
        )
        for item in client.collections()
    ]


def iter_collection_media(client: Client, collection_id: str) -> Iterator:
    """Yields every instagrapi Media object saved into the given collection.

    `amount=0` tells instagrapi's paginator to keep following `next_max_id`
    until Instagram reports no more pages, instead of stopping at its
    default page size of 21.
    """
    yield from client.collection_medias(collection_id, amount=0)
