import hashlib
import os
import time
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from api import config, downloads, library, providers, rate_limit, speech  # noqa: E402
from engine import audio_edit, audio_store  # noqa: E402

DATA = b"RIFFfake-audio"
SPEECH = {"source": "speech", "voice": "piper:en_US-amy-low", "text": "Hello world"}


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "AUDIO_DIR", str(tmp_path / "audio"))
    monkeypatch.setattr(config, "LIBRARY_DIR", str(tmp_path / "library"))
    monkeypatch.setattr(config, "PUBLIC_BASE_URL", "https://studio.example")
    monkeypatch.setattr(audio_edit, "probe_duration", lambda path: 1.5)
    rate_limit._hits.clear()


def make_audio():
    audio_id, path = audio_store.new_file(config.AUDIO_DIR, ".wav")
    path.write_bytes(DATA)
    audio_store.write_meta(config.AUDIO_DIR, audio_id, SPEECH)
    return audio_id


def saved(title="Hello, World!"):
    return library.save_item(make_audio(), title=title)


def test_export_gives_a_signed_link_and_a_checksum():
    item = saved()
    manifest = library.export_audio(item["id"])
    assert manifest["kind"] == "library" and manifest["filename"] == "hello-world.wav"
    assert manifest["sha256"] == hashlib.sha256(DATA).hexdigest() and manifest["size_bytes"] == len(DATA)
    assert manifest["mime_type"] == "audio/wav" and "base64" not in manifest
    url = urlparse(manifest["download_url"])
    query = parse_qs(url.query)
    assert f"https://studio.example/download/{item['id']}" in manifest["download_url"]
    assert downloads.verify(url.path.rsplit("/", 1)[1], int(query["expires"][0]), query["sig"][0])


def test_export_can_carry_small_audio_inline_but_not_large(monkeypatch):
    item = saved()
    assert library.export_audio(item["id"], inline_base64=True)["base64"] == "UklGRmZha2UtYXVkaW8="
    monkeypatch.setattr(config, "MAX_INLINE_BYTES", 3)
    with pytest.raises(ValueError):
        library.export_audio(item["id"], inline_base64=True)


def test_temporary_audio_can_be_exported_without_saving_it():
    audio_id = make_audio()
    manifest = library.export_audio(audio_id)
    assert manifest["kind"] == "temporary" and manifest["filename"] == f"{audio_id}.wav"
    assert manifest["sha256"] == hashlib.sha256(DATA).hexdigest()


def test_export_without_a_public_url_says_how_to_get_the_bytes(monkeypatch):
    monkeypatch.setattr(config, "PUBLIC_BASE_URL", "")
    manifest = library.export_audio(saved()["id"])
    assert manifest["download_url"] is None and "inline_base64" in manifest["note"]


def test_export_rejects_unknown_and_missing_ids():
    with pytest.raises(FileNotFoundError):
        library.export_audio("a" * 32)
    with pytest.raises(FileNotFoundError):
        library.export_audio("not-an-id")
    with pytest.raises(ValueError):
        library.export_audio(None)


def test_download_links_reject_tampering_and_expiry():
    ref = "a" * 32
    expires = int(time.time()) + 60
    signature = downloads._signature(ref, expires)
    assert downloads.verify(ref, expires, signature)
    assert not downloads.verify("b" * 32, expires, signature)
    assert not downloads.verify(ref, expires + 1, signature)
    assert not downloads.verify(ref, expires, "0" * 64)
    assert not downloads.verify(ref, expires, chr(233))
    past = int(time.time()) - 1
    assert not downloads.verify(ref, past, downloads._signature(ref, past))


def test_the_provenance_note_is_not_mistaken_for_audio():
    audio_id = make_audio()
    assert audio_store.path_for(config.AUDIO_DIR, audio_id).suffix == ".wav"
    note_only, _ = audio_store.new_file(config.AUDIO_DIR, ".wav")
    audio_store.write_meta(config.AUDIO_DIR, note_only, {"source": "speech"})
    with pytest.raises(FileNotFoundError):
        audio_store.path_for(config.AUDIO_DIR, note_only)


class FakeProvider:
    name = "fake"

    def voices(self):
        return []

    def synthesize(self, text, voice_id, speed):
        return "0" * 32


def test_speech_leaves_a_provenance_note_for_the_library(monkeypatch):
    monkeypatch.setitem(providers._providers, "fake", FakeProvider())
    result = speech.create_speech("Hello there", "fake:v1", 1.25)
    assert audio_store.read_meta(config.AUDIO_DIR, result["audio_id"]) == {
        "source": "speech",
        "voice": "fake:v1",
        "speed": 1.25,
        "text": "Hello there",
    }
