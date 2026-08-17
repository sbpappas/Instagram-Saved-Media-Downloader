"""
`index.json` at the root of the archive: one entry per (media, collection)
pair that has been downloaded. Two jobs:

1. Dedup/resume — re-running `sync` should skip anything already fetched,
   so the tool is safe to interrupt and re-run, and cheap to run again
   later to pick up newly-saved items.
2. A single browsable/searchable manifest across the whole archive, since
   the same media item can legitimately live under more than one
   collection folder.

A single media item can be saved into more than one collection, so the
dedup key is (media pk, collection name) rather than just the pk.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

# instagrapi media_type -> human-readable label
_MEDIA_TYPE_NAMES = {1: "photo", 2: "video", 8: "album"}


@dataclass
class IndexEntry:
    pk: str
    collection: str
    owner_username: str
    caption: str
    taken_at: str  # ISO 8601
    permalink: str
    media_type: str
    paths: list[str] = field(default_factory=list)  # relative to archive root; >1 for albums


def build_index_entry(media, collection_key: str, relative_paths: list[str]) -> IndexEntry:
    """Builds an IndexEntry from an instagrapi Media object (or any object
    duck-typing the same attributes: pk, code, taken_at, caption_text,
    user.username, media_type, product_type).
    """
    is_reel = getattr(media, "product_type", "") == "clips"
    url_segment = "reel" if is_reel else "p"
    return IndexEntry(
        pk=str(media.pk),
        collection=collection_key,
        owner_username=media.user.username,
        caption=media.caption_text or "",
        taken_at=media.taken_at.isoformat(),
        permalink=f"https://www.instagram.com/{url_segment}/{media.code}/",
        media_type=_MEDIA_TYPE_NAMES.get(media.media_type, str(media.media_type)),
        paths=relative_paths,
    )


class ArchiveIndex:
    def __init__(self, entries: list[IndexEntry] | None = None):
        self._entries: dict[tuple[str, str], IndexEntry] = {}
        for entry in entries or []:
            self._entries[(entry.pk, entry.collection)] = entry

    @classmethod
    def load(cls, path: Path) -> "ArchiveIndex":
        path = Path(path)
        if not path.exists():
            return cls()
        with open(path) as f:
            raw = json.load(f)
        return cls([IndexEntry(**item) for item in raw])

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump([asdict(e) for e in self._entries.values()], f, indent=2, sort_keys=True)

    def has(self, pk: str, collection: str) -> bool:
        return (pk, collection) in self._entries

    def add(self, entry: IndexEntry) -> None:
        self._entries[(entry.pk, entry.collection)] = entry

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self):
        return iter(self._entries.values())
