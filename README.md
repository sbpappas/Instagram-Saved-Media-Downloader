# Instagram Saved Archiver

Back up everything in your Instagram **Saved** collections to your own
disk, organized into the same folders you already created inside
Instagram — not dumped into one giant pile.

```
$ archiver list-collections
Recipes         38 item(s)
Travel          112 item(s)
Home Projects   9 item(s)
All posts       159 item(s) (default -- everything you've ever saved)

$ archiver sync --all --include-uncategorized --root ./saved_archive
== Recipes (38 item(s)) ==
downloaded Recipes/some_creator_2024-03-07_Cabc123XYZ
...
done: 159 new item(s) downloaded; 159 total in index
```

```
saved_archive/
  Recipes/
    some_creator_2024-03-07_Cabc123XYZ.mp4
    some_creator_2024-03-07_Cabc123XYZ.json   <- caption, owner, date, permalink
  Travel/
    ...
  _uncategorized/                              <- saved, but not filed into a collection
    ...
  index.json                                    <- manifest of everything downloaded
```

## Why this exists

Instagram's own "Download Your Information" export does not reliably
include the actual saved video/photo files — saved posts belong to other
accounts, so the export mostly gives you links and captions, not media
bytes. [Instaloader](https://instaloader.github.io/), the most popular
tool for pulling your own saved posts, can fetch them but currently has
[no way to split saved posts into their original collection
folders](https://github.com/instaloader/instaloader/issues/2622) — every
saved item lands in one flat directory. This tool exists to fill that
specific gap, using [instagrapi](https://github.com/subzeroid/instagrapi)'s
support for Instagram's Saved Collections endpoints.

## ⚠️ Before you use this

- **This is an unofficial, third-party tool.** It is not affiliated with,
  endorsed by, or supported by Instagram or Meta.
- It authenticates using Instagram's *private* (mobile-app) API surface,
  which is outside Instagram's Terms of Service for third-party
  automation. Realistically, this carries some risk of a checkpoint
  challenge or a temporary lock on the account you run it against.
- **Run this well before you plan to delete or otherwise lose access to
  the account.** If Instagram does challenge the login, you'll need
  access to the account (and whatever 2FA/recovery method it uses) to
  clear it.
- Only use this against your own account, to back up your own saved
  bookmarks. Keep downloaded media for personal use — it still belongs to
  whoever originally posted it.
- Be conservative with `--delay` (default: 3 seconds between downloads).
  Slower is safer.

## How authentication works

The tool never asks for, stores, or transmits your Instagram *password*.
Instead, it reuses the session your browser already created when you
logged in normally:

1. Log into [instagram.com](https://instagram.com) in your browser, as
   you always do.
2. Open dev tools → Application/Storage → Cookies →
   `https://www.instagram.com`, and copy the value of the `sessionid`
   cookie.
   ([Chrome](https://developer.chrome.com/docs/devtools/storage/cookies/) /
   [Firefox](https://firefox-source-docs.mozilla.org/devtools-user/storage_inspector/index.html) instructions.)
3. Run `archiver login` and paste it in when prompted (input is hidden;
   you can also set the `IG_SESSIONID` environment variable instead to
   avoid the prompt).

This saves a full instagrapi session (cookies + device fingerprint) to
`~/.instagram-saved-archiver/session.json` by default — **outside** this
repo directory on purpose, so cloning or forking this project never risks
shipping a real session file. Every later command reuses that file, so
you only do this once (until the session expires, at which point re-run
`archiver login`).

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# One-time: bootstrap a session from your browser's sessionid cookie
python3 -m archiver login

# See what collections exist and how large they are
python3 -m archiver list-collections

# Sync everything, including saved items not filed into any collection
python3 -m archiver sync --all --include-uncategorized

# Or just specific collections
python3 -m archiver sync --collections "Recipes,Travel"

# Preview without downloading anything
python3 -m archiver sync --all --dry-run

# Re-run any time -- already-downloaded items are skipped automatically
python3 -m archiver sync --all
```

Full option list: `archiver sync --help`.

## Notes and limitations

- A saved item that lives in more than one of your collections is
  downloaded into each matching folder (simplest way to make every folder
  independently browsable; costs some duplicate disk space).
- `--include-uncategorized` only excludes items that were saved into one
  of the collections included in *that same run* — if you run
  `--collections "Recipes"` with `--include-uncategorized` (instead of
  `--all`), items only in a different, unsynced collection may also show
  up under `_uncategorized/`. Using `--all --include-uncategorized`
  avoids this.
- Albums (carousel posts) download as multiple numbered files
  (`..._1.jpg`, `..._2.mp4`, ...) sharing one metadata sidecar.
- `index.json` at the archive root is the source of truth for what's
  already been downloaded (keyed by Instagram's media ID + collection),
  which is what makes `sync` safe to interrupt and re-run.

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

Tests cover path-building, filename sanitization, and the dedup/index
logic against fake media objects — no Instagram session or network access
required.

## License

MIT — see [LICENSE](LICENSE).
