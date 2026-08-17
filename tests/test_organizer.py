from datetime import datetime
from pathlib import Path

from archiver import organizer


def test_sanitize_component_strips_unsafe_chars():
    assert organizer.sanitize_component('a/b:c?"d') == "a_b_c__d"


def test_sanitize_component_collapses_whitespace_and_trims_dots():
    assert organizer.sanitize_component("  My   Trip.  ") == "My Trip"


def test_sanitize_component_empty_falls_back_to_untitled():
    assert organizer.sanitize_component("") == "untitled"
    assert organizer.sanitize_component("...") == "untitled"


def test_collection_dirname_none_is_uncategorized():
    assert organizer.collection_dirname(None) == organizer.UNCATEGORIZED_DIRNAME
    assert organizer.collection_dirname("") == organizer.UNCATEGORIZED_DIRNAME


def test_collection_dirname_sanitizes_custom_name():
    assert organizer.collection_dirname("Road Trip 2025") == "Road Trip 2025"


def test_collection_dir_joins_root_and_dirname():
    root = Path("/tmp/archive")
    assert organizer.collection_dir(root, "Recipes") == root / "Recipes"
    assert organizer.collection_dir(root, None) == root / organizer.UNCATEGORIZED_DIRNAME


def test_build_basename_formats_date_and_joins_fields():
    taken_at = datetime(2024, 3, 7, 15, 30)
    basename = organizer.build_basename("some_creator", taken_at, "Cabc123XYZ")
    assert basename == "some_creator_2024-03-07_Cabc123XYZ"


def test_sidecar_path_matches_basename_with_json_extension():
    root = Path("/tmp/archive")
    taken_at = datetime(2024, 3, 7, 15, 30)
    path = organizer.sidecar_path(root, "Recipes", "some_creator", taken_at, "Cabc123XYZ")
    assert path == root / "Recipes" / "some_creator_2024-03-07_Cabc123XYZ.json"


def test_sidecar_path_uncategorized_when_no_collection():
    root = Path("/tmp/archive")
    taken_at = datetime(2024, 3, 7, 15, 30)
    path = organizer.sidecar_path(root, None, "some_creator", taken_at, "Cabc123XYZ")
    assert path.parent.name == organizer.UNCATEGORIZED_DIRNAME
