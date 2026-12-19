import json
import os
import sys
import types

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from api import providers, rate_limit, speech  # noqa: E402
from engine import voices  # noqa: E402
from engine.providers.piper import PiperProvider  # noqa: E402

CONFIG = {
    "audio": {"sample_rate": 22050, "quality": "medium"},
    "language": {"code": "en_GB", "name_english": "English"},
    "num_speakers": 1,
}


def write_voice(directory, voice_id, config=None, raw=None):
    (directory / f"{voice_id}.onnx").write_bytes(b"x" * 2000)
    if config is not None:
        raw = json.dumps(config)
    if raw is not None:
        (directory / f"{voice_id}.onnx.json").write_text(raw)


@pytest.fixture(autouse=True)
def clean_state():
    voices._loaded.clear()
    rate_limit._hits.clear()


def test_details_come_from_the_voice_config(tmp_path):
    write_voice(tmp_path, "en_GB-alan-low", CONFIG)
    details = voices.voice_details(tmp_path, "en_GB-alan-low")
    assert details["language"] == "en_GB" and details["language_name"] == "English"
    assert details["quality"] == "medium" and details["sample_rate"] == 22050
    assert details["name"] == "alan" and details["size_mb"] == 0.0 and details["loaded"] is False


@pytest.mark.parametrize("raw", [None, "not json", "[1, 2]"])
def test_details_fall_back_to_the_file_name(tmp_path, raw):
    write_voice(tmp_path, "de_DE-thorsten-low", raw=raw)
    details = voices.voice_details(tmp_path, "de_DE-thorsten-low")
    assert (details["language"], details["name"], details["quality"]) == ("de_DE", "thorsten", "low")
    assert details["sample_rate"] is None


def test_health_reports_missing_package_and_missing_voices(tmp_path, monkeypatch):
    provider = PiperProvider(tmp_path, tmp_path, 1)
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    assert provider.health()["ok"] is False
    monkeypatch.setattr("importlib.util.find_spec", lambda name: object())
    assert provider.health() == {"ok": False, "detail": "no voice models found", "voices": 0}
    write_voice(tmp_path, "en_US-amy-low", CONFIG)
    assert provider.health() == {"ok": True, "detail": "ready", "voices": 1}


def test_bare_and_prefixed_voice_ids_resolve():
    provider, voice_id = providers.resolve("en_US-amy-low")
    assert (provider.name, voice_id) == ("piper", "en_US-amy-low")
    provider, voice_id = providers.resolve("piper:en_US-amy-low")
    assert (provider.name, voice_id) == ("piper", "en_US-amy-low")


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError):
        providers.resolve("nope:whatever")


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


def test_preview_speaks_a_fixed_sentence_with_the_voice_name(fake):
    result = speech.preview_voice("fake:v1")
    assert result == {"audio_id": "0" * 32, "voice": "fake:v1"}
    assert fake.spoken == [("Hello, this is the jenny dioco voice.", "v1", 1.0)]


def fake_piper(monkeypatch, loads):
    class FakeVoice:
        @staticmethod
        def load(model, config_path):
            loads.append(model)
            return object()

    package = types.ModuleType("piper")
    module = types.ModuleType("piper.voice")
    module.PiperVoice = FakeVoice
    monkeypatch.setitem(sys.modules, "piper", package)
    monkeypatch.setitem(sys.modules, "piper.voice", module)


def test_only_the_most_recent_voices_stay_loaded(tmp_path, monkeypatch):
    loads = []
    fake_piper(monkeypatch, loads)
    for voice_id in ("en_US-a-low", "en_US-b-low"):
        write_voice(tmp_path, voice_id, CONFIG)
    voices.load_voice(tmp_path, "en_US-a-low", 1)
    voices.load_voice(tmp_path, "en_US-b-low", 1)
    assert list(voices._loaded) == ["en_US-b-low"]
    voices.load_voice(tmp_path, "en_US-a-low", 1)
    assert len(loads) == 3


def test_a_loaded_voice_is_not_loaded_twice(tmp_path, monkeypatch):
    loads = []
    fake_piper(monkeypatch, loads)
    for voice_id in ("en_US-a-low", "en_US-b-low"):
        write_voice(tmp_path, voice_id, CONFIG)
    for voice_id in ("en_US-a-low", "en_US-b-low", "en_US-a-low"):
        voices.load_voice(tmp_path, voice_id, 2)
    assert len(loads) == 2


def test_unknown_piper_voice_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        voices.load_voice(tmp_path, "missing", 1)
