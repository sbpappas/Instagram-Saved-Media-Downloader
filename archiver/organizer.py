"""
Pure, dependency-free path/filename logic: where a given piece of saved
media should live on disk. Kept separate from anything that touches the
network so it can be unit tested without an Instagram session.

Layout:

    <root>/<collection>/<owner>_<YYYY-MM-DD>_<shortcode>.<ext>
    <root>/<collection>/<owner>_<YYYY-MM-DD>_<shortcode>.json   (metadata sidecar)
    <root>/_uncategorized/...                                    (saved but not in a custom collection)
    <root>/index.json                                             (see archive_index.py)

Albums (carousels) produce more than one media file per saved item, named
<basename>_1.<ext>, <basename>_2.<ext>, ... -- see media.py.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

UNCATEGORIZED_DIRNAME = "_uncategorized"

# Anything that isn't safe (or sane) across macOS/Linux/Windows filesystems.
_UNSAFE_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sanitize_component(name: str, *, max_length: int = 120) -> str:
    """Make an arbitrary string (collection name, username, caption fragment)
    safe to use as a single path component.
    """
    if not name:
        return "untitled"

    cleaned = _UNSAFE_CHARS.sub("_", name).strip().strip(".")
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = cleaned[:max_length].rstrip()
    return cleaned or "untitled"


def collection_dirname(collection_name: str | None) -> str:
    """None/empty means 'saved but not filed into any custom collection'."""
    if not collection_name:
        return UNCATEGORIZED_DIRNAME
    return sanitize_component(collection_name)


def collection_dir(root: Path, collection_name: str | None) -> Path:
    return Path(root) / collection_dirname(collection_name)


def build_basename(owner_username: str, taken_at: datetime, shortcode: str) -> str:
    date_str = taken_at.strftime("%Y-%m-%d")
    return f"{sanitize_component(owner_username)}_{date_str}_{sanitize_component(shortcode)}"


def sidecar_path(
    root: Path,
    collection_name: str | None,
    owner_username: str,
    taken_at: datetime,
    shortcode: str,
) -> Path:
    directory = collection_dir(root, collection_name)
    basename = build_basename(owner_username, taken_at, shortcode)
    return directory / f"{basename}.json"
