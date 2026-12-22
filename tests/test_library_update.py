import os

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from api import config, editing, library, rate_limit  # noqa: E402
from engine import audio_edit, audio_store  # noqa: E402


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "AUDIO_DIR", str(tmp_path / "audio"))
    monkeypatch.setattr(config, "LIBRARY_DIR", str(tmp_path / "library"))
    monkeypatch.setattr(audio_edit, "probe_duration", lambda path: 1.5)
    rate_limit._hits.clear()


def make_item(title="Original", tags=None):
    audio_id, path = audio_store.new_file(config.AUDIO_DIR, ".wav")
    path.write_bytes(b"RIFFfake-audio")
    audio_store.write_meta(config.AUDIO_DIR, audio_id, {"source": "speech", "voice": "piper:v", "text": "spoken words"})
    return library.save_item(audio_id, title=title, tags=tags or ["one"], notes="first note")


def test_update_changes_only_the_given_fields():
    item = make_item()
    updated = library.update_item(item["id"], title="  Renamed  ")
    assert updated["title"] == "Renamed" and updated["tags"] == ["one"] and updated["notes"] == "first note"
    assert updated["id"] == item["id"] and updated["sha256"] == item["sha256"] and updated["source"] == item["source"]
    assert library.get_item(item["id"])["title"] == "Renamed"
    assert library.list_items()[0]["title"] == "Renamed"


def test_update_replaces_tags_and_can_clear_notes():
    item = make_item()
    updated = library.update_item(item["id"], tags=["B", "a", "b"], notes="")
    assert updated["tags"] == ["b", "a"] and updated["notes"] == ""
    assert library.update_item(item["id"], tags=[])["tags"] == []


@pytest.mark.parametrize(
    "changes",
    [{"title": "   "}, {"title": "x" * 121}, {"tags": "nope"}, {"tags": ["x" * 33]}, {"notes": "x" * 501}, {}],
)
def test_bad_updates_are_rejected_and_change_nothing(changes):
    item = make_item()
    with pytest.raises(ValueError):
        library.update_item(item["id"], **changes)
    assert library.get_item(item["id"])["title"] == "Original"


def test_update_needs_an_existing_item_id():
    with pytest.raises(FileNotFoundError):
        library.update_item("a" * 32, title="x")
    with pytest.raises(ValueError):
        library.update_item(None, title="x")


def test_edit_accepts_a_library_item_id(monkeypatch):
    item = make_item()
    seen = {}

    def fake_run(paths, output, start, end, gain_db, fmt):
        seen["paths"] = paths
        output.write_bytes(b"edited")

    monkeypatch.setattr(audio_edit, "run", fake_run)
    result = editing.edit_audio([item["id"]], start=0.5, fmt="mp3")
    assert seen["paths"][0].name == f"{item['id']}.wav"
    assert audio_store.path_for(config.AUDIO_DIR, result["audio_id"]).suffix == ".mp3"


def test_edit_rejects_an_unknown_id_of_either_kind():
    with pytest.raises(FileNotFoundError):
        editing.edit_audio(["a" * 32])
