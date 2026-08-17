from dataclasses import dataclass
from datetime import datetime

from archiver.archive_index import ArchiveIndex, IndexEntry, build_index_entry


@dataclass
class _FakeUser:
    username: str


@dataclass
class _FakeMedia:
    pk: int
    code: str
    taken_at: datetime
    caption_text: str
    user: _FakeUser
    media_type: int
    product_type: str = ""


def _make_entry(pk="1", collection="Recipes"):
    return IndexEntry(
        pk=pk,
        collection=collection,
        owner_username="some_creator",
        caption="a caption",
        taken_at="2024-03-07T15:30:00",
        permalink=f"https://www.instagram.com/p/abc{pk}/",
        media_type="photo",
        paths=[f"{collection}/some_creator_2024-03-07_abc{pk}.jpg"],
    )


def test_has_and_add_round_trip():
    index = ArchiveIndex()
    assert not index.has("1", "Recipes")

    index.add(_make_entry("1", "Recipes"))
    assert index.has("1", "Recipes")
    assert len(index) == 1


def test_same_media_in_two_collections_is_not_deduped_against_each_other():
    index = ArchiveIndex()
    index.add(_make_entry("1", "Recipes"))
    index.add(_make_entry("1", "Travel"))

    assert index.has("1", "Recipes")
    assert index.has("1", "Travel")
    assert len(index) == 2


def test_save_and_load_round_trip(tmp_path):
    index = ArchiveIndex()
    index.add(_make_entry("1", "Recipes"))
    index.add(_make_entry("2", "Travel"))

    path = tmp_path / "index.json"
    index.save(path)

    reloaded = ArchiveIndex.load(path)
    assert len(reloaded) == 2
    assert reloaded.has("1", "Recipes")
    assert reloaded.has("2", "Travel")


def test_load_missing_file_returns_empty_index(tmp_path):
    index = ArchiveIndex.load(tmp_path / "does_not_exist.json")
    assert len(index) == 0


def test_build_index_entry_from_photo():
    media = _FakeMedia(
        pk=12345,
        code="Cabc123XYZ",
        taken_at=datetime(2024, 3, 7, 15, 30),
        caption_text="a nice photo",
        user=_FakeUser(username="some_creator"),
        media_type=1,
    )
    entry = build_index_entry(media, "Recipes", ["Recipes/some_creator_2024-03-07_Cabc123XYZ.jpg"])

    assert entry.pk == "12345"
    assert entry.collection == "Recipes"
    assert entry.owner_username == "some_creator"
    assert entry.media_type == "photo"
    assert entry.permalink == "https://www.instagram.com/p/Cabc123XYZ/"
    assert entry.paths == ["Recipes/some_creator_2024-03-07_Cabc123XYZ.jpg"]


def test_build_index_entry_reel_uses_reel_permalink():
    media = _FakeMedia(
        pk=999,
        code="Creel001",
        taken_at=datetime(2024, 1, 1),
        caption_text="",
        user=_FakeUser(username="creator2"),
        media_type=2,
        product_type="clips",
    )
    entry = build_index_entry(media, "_uncategorized", ["_uncategorized/creator2_2024-01-01_Creel001.mp4"])

    assert entry.media_type == "video"
    assert entry.permalink == "https://www.instagram.com/reel/Creel001/"


def test_build_index_entry_album_has_multiple_paths():
    media = _FakeMedia(
        pk=42,
        code="Calbum1",
        taken_at=datetime(2024, 6, 1),
        caption_text="carousel",
        user=_FakeUser(username="creator3"),
        media_type=8,
    )
    paths = [
        "Recipes/creator3_2024-06-01_Calbum1_1.jpg",
        "Recipes/creator3_2024-06-01_Calbum1_2.mp4",
    ]
    entry = build_index_entry(media, "Recipes", paths)

    assert entry.media_type == "album"
    assert entry.paths == paths
