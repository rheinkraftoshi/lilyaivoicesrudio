import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from api import config, library, rate_limit  # noqa: E402
from engine import audio_edit, audio_store  # noqa: E402
from engine import library as store  # noqa: E402

DATA = b"RIFFfake-audio"
SPEECH = {"source": "speech", "voice": "piper:en_US-amy-low", "text": "Hello world, this is a test."}


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "AUDIO_DIR", str(tmp_path / "audio"))
    monkeypatch.setattr(config, "LIBRARY_DIR", str(tmp_path / "library"))
    monkeypatch.setattr(audio_edit, "probe_duration", lambda path: 1.5)
    rate_limit._hits.clear()


def make_audio(suffix=".wav", meta=SPEECH, data=DATA):
    audio_id, path = audio_store.new_file(config.AUDIO_DIR, suffix)
    path.write_bytes(data)
    if meta is not None:
        audio_store.write_meta(config.AUDIO_DIR, audio_id, meta)
    return audio_id


def saved(title="Hello, World!", **kwargs):
    return library.save_item(make_audio(**kwargs), title=title)


def test_save_keeps_the_audio_its_provenance_and_cleans_tags(monkeypatch):
    monkeypatch.setattr(library, "_persistent", lambda: False)
    item = library.save_item(make_audio(), tags=["Greeting", "greeting", " Demo "], notes=" first ")
    assert item["title"] == "Hello world, this is a test."
    assert item["tags"] == ["greeting", "demo"] and item["notes"] == "first"
    assert item["source"] == SPEECH and item["duration"] == 1.5 and item["format"] == "wav"
    assert "warning" in item
    record, path = store.get(config.LIBRARY_DIR, item["id"])
    assert path.read_bytes() == DATA and record["sha256"] == hashlib.sha256(DATA).hexdigest()


def test_no_warning_when_a_persistent_disk_is_detected(monkeypatch):
    monkeypatch.setattr(library, "_persistent", lambda: True)
    assert "warning" not in saved()


def test_only_generated_or_edited_audio_can_be_saved():
    with pytest.raises(ValueError):
        library.save_item(make_audio(".upload"))
    with pytest.raises(FileNotFoundError):
        library.save_item("a" * 32)
    with pytest.raises(ValueError):
        library.save_item(None)


@pytest.mark.parametrize("tags", ["not-a-list", [1], ["x" * 33], [f"t{i}" for i in range(11)]])
def test_bad_tags_are_rejected(tags):
    with pytest.raises(ValueError):
        library.save_item(make_audio(), tags=tags)


def test_overlong_title_and_notes_are_rejected():
    with pytest.raises(ValueError):
        library.save_item(make_audio(), title="x" * 121)
    with pytest.raises(ValueError):
        library.save_item(make_audio(), notes="x" * 501)


def test_a_full_library_refuses_more_items(monkeypatch):
    monkeypatch.setattr(config, "MAX_LIBRARY_ITEMS", 1)
    saved()
    with pytest.raises(ValueError):
        saved()


def test_list_filters_by_tag_and_text_and_returns_short_summaries():
    a = library.save_item(make_audio(meta={**SPEECH, "text": "good morning"}), title="Morning", tags=["greeting"])
    b = library.save_item(make_audio(meta={**SPEECH, "text": "farewell friends"}), title="Night", tags=["bye"])
    assert [item["id"] for item in library.list_items(tag="Greeting")] == [a["id"]]
    assert [item["id"] for item in library.list_items(query="FAREWELL")] == [b["id"]]
    assert len(library.list_items()) == 2 and len(library.list_items(limit=1)) == 1
    assert "notes" not in library.list_items()[0] and "source" not in library.list_items()[0]
    with pytest.raises(ValueError):
        library.list_items(limit=0)


def test_newest_items_come_first_and_unreadable_records_are_skipped():
    directory = Path(config.LIBRARY_DIR)
    directory.mkdir(parents=True)
    for name, created in (("a" * 32, "2026-01-01T00:00:00+00:00"), ("b" * 32, "2026-03-01T00:00:00+00:00")):
        (directory / f"{name}.json").write_text(json.dumps({"id": name, "created_at": created}))
    (directory / f"{'c' * 32}.json").write_text("not json")
    assert [record["id"] for record in store.list_items(config.LIBRARY_DIR)] == ["b" * 32, "a" * 32]


def test_delete_removes_the_audio_and_the_record():
    item = saved()
    _, path = store.get(config.LIBRARY_DIR, item["id"])
    assert library.delete_item(item["id"]) == {"deleted": item["id"]}
    assert not path.exists() and not list(Path(config.LIBRARY_DIR).glob("*.json"))
    with pytest.raises(FileNotFoundError):
        library.get_item(item["id"])
    with pytest.raises(FileNotFoundError):
        library.delete_item(item["id"])


def test_a_record_with_an_unknown_format_is_not_served():
    directory = Path(config.LIBRARY_DIR)
    directory.mkdir(parents=True)
    (directory / f"{'d' * 32}.json").write_text(json.dumps({"id": "d" * 32, "format": "exe"}))
    with pytest.raises(FileNotFoundError):
        store.get(config.LIBRARY_DIR, "d" * 32)
