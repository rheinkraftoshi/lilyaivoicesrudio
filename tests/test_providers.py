import os

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from api import providers, rate_limit, speech  # noqa: E402
from engine import kokoro_engine  # noqa: E402
from engine.providers.kokoro import KokoroProvider  # noqa: E402


@pytest.fixture(autouse=True)
def clean_state():
    kokoro_engine._kokoro = None
    kokoro_engine._japanese_g2p = None
    rate_limit._hits.clear()


def write_model_files(directory):
    (directory / kokoro_engine.MODEL_FILENAME).write_bytes(b"x" * 2000)
    (directory / kokoro_engine.VOICES_FILENAME).write_bytes(b"x")


def test_voices_describe_the_japanese_kokoro_voices(tmp_path):
    write_model_files(tmp_path)
    provider = KokoroProvider(tmp_path, tmp_path / "audio")
    voices = provider.voices()
    assert [voice["id"] for voice in voices] == [
        "jf_alpha",
        "jf_gongitsune",
        "jf_nezumi",
        "jf_tebukuro",
        "jm_kumo",
    ]
    alpha = voices[0]
    assert alpha["name"] == "alpha" and alpha["gender"] == "female"
    assert alpha["language"] == "ja_JP" and alpha["language_name"] == "Japanese"
    assert alpha["quality"] == "82m" and alpha["sample_rate"] == 24000
    assert alpha["size_mb"] == 0.0 and alpha["loaded"] is False


def test_health_reports_missing_package_and_missing_model_files(tmp_path, monkeypatch):
    provider = KokoroProvider(tmp_path, tmp_path / "audio")
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    health = provider.health()
    assert health["ok"] is False and "not installed" in health["detail"]
    monkeypatch.setattr("importlib.util.find_spec", lambda name: object())
    assert provider.health() == {"ok": False, "detail": "Kokoro model files are missing", "voices": 5}
    write_model_files(tmp_path)
    assert provider.health() == {"ok": True, "detail": "ready", "voices": 5}


def test_bare_and_prefixed_voice_ids_resolve():
    provider, voice_id = providers.resolve("jf_alpha")
    assert (provider.name, voice_id) == ("kokoro", "jf_alpha")
    provider, voice_id = providers.resolve("kokoro:jf_alpha")
    assert (provider.name, voice_id) == ("kokoro", "jf_alpha")


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError):
        providers.resolve("nope:whatever")


def test_all_voices_get_provider_prefixed_ids():
    voices = [voice for voice in providers.all_voices() if voice["provider"] == "kokoro"]
    assert [voice["id"] for voice in voices][0] == "kokoro:jf_alpha"
    assert all(voice["language"] == "ja_JP" for voice in voices)


class FakeProvider:
    name = "fake"

    def __init__(self):
        self.spoken = []

    def voices(self):
        return [
            {"id": "v1", "name": "jenny_dioco", "language": "en_GB"},
            {"id": "v2", "name": "thorsten", "language": "de_DE"},
        ]

    def synthesize(self, text, voice_id, speed):
        self.spoken.append((text, voice_id, speed))
        return "0" * 32


@pytest.fixture
def fake(monkeypatch):
    provider = FakeProvider()
    monkeypatch.setitem(providers._providers, "fake", provider)
    return provider


def test_voice_ids_are_prefixed_and_filtered_by_language(fake):
    ids = [v["id"] for v in speech.list_voices("de")]
    assert ids == ["fake:v2"]
    assert "fake:v1" in [v["id"] for v in speech.list_voices()]


def test_unknown_voice_is_rejected(fake):
    with pytest.raises(ValueError):
        speech.get_voice("fake:missing")


def test_preview_speaks_a_fixed_japanese_sentence(fake):
    result = speech.preview_voice("fake:v1")
    assert result == {"audio_id": "0" * 32, "voice": "fake:v1"}
    assert fake.spoken == [(speech.PREVIEW_TEXT, "v1", 1.0)]
