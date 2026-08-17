#!/usr/bin/env python3
"""instagram-saved-archiver CLI: back up your Instagram Saved collections, organized by folder."""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path

from . import collections as collections_mod
from . import media as media_mod
from . import organizer
from .archive_index import ArchiveIndex, build_index_entry
from .auth import DEFAULT_SESSION_PATH, SessionError, load_session, login_with_sessionid


def _cmd_login(args: argparse.Namespace) -> int:
    sessionid = os.environ.get("IG_SESSIONID") or getpass.getpass(
        "Paste your Instagram 'sessionid' cookie value (input hidden): "
    )
    if not sessionid.strip():
        print("error: no sessionid provided", file=sys.stderr)
        return 1

    session_path = Path(args.session_path)
    login_with_sessionid(sessionid.strip(), session_path)
    print(f"Logged in. Session saved to {session_path}")
    return 0


def _cmd_list_collections(args: argparse.Namespace) -> int:
    client = load_session(Path(args.session_path))  # SessionError handled in main()
    for coll in collections_mod.list_collections(client):
        marker = " (default -- everything you've ever saved)" if coll.is_default else ""
        print(f"{coll.name}\t{coll.media_count} item(s){marker}")
    return 0


def _sync_one(client, media, collection_name: str | None, root: Path, index: ArchiveIndex, args) -> int:
    collection_key = organizer.collection_dirname(collection_name)
    if not args.force and index.has(str(media.pk), collection_key):
        return 0

    dest_dir = organizer.collection_dir(root, collection_name)
    basename = organizer.build_basename(media.user.username, media.taken_at, media.code)

    if args.dry_run:
        print(f"[dry-run] {collection_key}/{basename}")
        return 1

    file_paths = media_mod.download_media(client, media, dest_dir, basename)
    relative_paths = [str(p.relative_to(root)) for p in file_paths]

    entry = build_index_entry(media, collection_key, relative_paths)
    sidecar = organizer.sidecar_path(root, collection_name, media.user.username, media.taken_at, media.code)
    sidecar.write_text(json.dumps(asdict(entry), indent=2))

    index.add(entry)
    print(f"downloaded {collection_key}/{basename}")
    time.sleep(args.delay)
    return 1


def _cmd_sync(args: argparse.Namespace) -> int:
    client = load_session(Path(args.session_path))  # SessionError handled in main()
    root = Path(args.root)
    index_path = root / "index.json"
    index = ArchiveIndex.load(index_path)

    all_collections = collections_mod.list_collections(client)
    custom = [c for c in all_collections if not c.is_default]

    if args.all:
        targets = custom
    elif args.collections:
        wanted = {name.strip().lower() for name in args.collections.split(",") if name.strip()}
        targets = [c for c in custom if c.name.strip().lower() in wanted]
        found_names = {c.name.strip().lower() for c in targets}
        for missing in wanted - found_names:
            print(f"warning: no saved collection named '{missing}'", file=sys.stderr)
    else:
        print('error: specify --all or --collections "Name1,Name2"', file=sys.stderr)
        return 1

    covered_pks: set[str] = set()
    new_count = 0

    for coll in targets:
        print(f"== {coll.name} ({coll.media_count} item(s)) ==")
        for item in collections_mod.iter_collection_media(client, coll.id):
            covered_pks.add(str(item.pk))
            new_count += _sync_one(client, item, coll.name, root, index, args)

    if args.include_uncategorized:
        default_coll = next((c for c in all_collections if c.is_default), None)
        if default_coll:
            print(f"== uncategorized (from '{default_coll.name}') ==")
            for item in collections_mod.iter_collection_media(client, default_coll.id):
                if str(item.pk) in covered_pks:
                    continue
                new_count += _sync_one(client, item, None, root, index, args)

    if not args.dry_run:
        index.save(index_path)

    verb = "would download" if args.dry_run else "downloaded"
    print(f"done: {verb} {new_count} new item(s); {len(index)} total in index")
    return 0


def main(argv: list[str] | None = None) -> int:
    # `--session-path` is defined on a shared parent applied to each
    # *subparser* only (not the top-level parser too) so it works as
    # `archiver sync --session-path X`. Registering the same option on both
    # the top-level parser and its subparsers is an argparse footgun: the
    # subparser's own default silently clobbers whatever the top-level
    # parser already put in the namespace.
    session_parent = argparse.ArgumentParser(add_help=False)
    session_parent.add_argument(
        "--session-path",
        default=str(DEFAULT_SESSION_PATH),
        help=f"Path to the saved session file (default: {DEFAULT_SESSION_PATH})",
    )

    parser = argparse.ArgumentParser(prog="archiver", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("login", help="Bootstrap a session from your browser's sessionid cookie", parents=[session_parent])
    sub.add_parser(
        "list-collections", help="List your Instagram Saved collections", parents=[session_parent]
    )

    sync_p = sub.add_parser(
        "sync", help="Download saved media, organized by collection", parents=[session_parent]
    )
    sync_p.add_argument("--root", default="./saved_archive", help="Output directory (default: ./saved_archive)")
    group = sync_p.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="Sync every custom collection")
    group.add_argument("--collections", help='Comma-separated collection names, e.g. "Recipes,Travel"')
    sync_p.add_argument(
        "--include-uncategorized",
        action="store_true",
        help="Also fetch items saved but not filed into any custom collection, into _uncategorized/",
    )
    sync_p.add_argument("--delay", type=float, default=3.0, help="Seconds to wait between downloads (default: 3.0)")
    sync_p.add_argument("--force", action="store_true", help="Re-download items already in the index")
    sync_p.add_argument("--dry-run", action="store_true", help="Show what would be downloaded without downloading")

    args = parser.parse_args(argv)

    try:
        if args.command == "login":
            return _cmd_login(args)
        if args.command == "list-collections":
            return _cmd_list_collections(args)
        if args.command == "sync":
            return _cmd_sync(args)
        return 1
    except SessionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
