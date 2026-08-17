"""
Downloads one saved Media item and renames instagrapi's output to match
our own naming scheme (organizer.py), rather than instagrapi's default
`{username}_{media_pk}` filenames.

instagrapi's media_type values: 1 = photo, 2 = video (includes Reels/clips
-- product_type distinguishes them but the download call is the same),
8 = album/carousel (each item in `media.resources` is its own photo or
video).
"""

from __future__ import annotations

from pathlib import Path

from instagrapi import Client

PHOTO, VIDEO, ALBUM = 1, 2, 8


def _ext_for(media_type: int) -> str:
    return "jpg" if media_type == PHOTO else "mp4"


def download_media(client: Client, media, dest_dir: Path, basename: str) -> list[Path]:
    """Downloads `media` into `dest_dir`, renamed to `basename` (or
    `basename_1`, `basename_2`, ... for a multi-item album).

    Returns the list of final file paths (more than one only for albums).
    """
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    if media.media_type == PHOTO:
        downloaded = client.photo_download(media.pk, folder=dest_dir)
        return [_rename(downloaded, dest_dir / f"{basename}.jpg")]

    if media.media_type == VIDEO:
        downloaded = client.video_download(media.pk, folder=dest_dir)
        return [_rename(downloaded, dest_dir / f"{basename}.mp4")]

    if media.media_type == ALBUM:
        downloaded_paths = client.album_download(media.pk, folder=dest_dir)
        final_paths = []
        for i, (downloaded, resource) in enumerate(zip(downloaded_paths, media.resources), start=1):
            ext = _ext_for(resource.media_type)
            final_paths.append(_rename(downloaded, dest_dir / f"{basename}_{i}.{ext}"))
        return final_paths

    raise ValueError(f"Unsupported media_type {media.media_type} for media pk={media.pk}")


def _rename(src: Path, dst: Path) -> Path:
    src = Path(src)
    if src != dst:
        src.replace(dst)
    return dst
