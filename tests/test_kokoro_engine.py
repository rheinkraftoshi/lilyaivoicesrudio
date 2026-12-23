import os
import sys
import types
import wave

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from engine import kokoro_engine  # noqa: E402


@pytest.fixture(autouse=True)
def clean_state():
    kokoro_engine._kokoro = None
    kokoro_engine._japanese_g2p = None


def write_model_files(directory):
    (directory / kokoro_engine.MODEL_FILENAME).write_bytes(b"x" * 2000)
    (directory / kokoro_engine.VOICES_FILENAME).write_bytes(b"x")


created = []


class FakeKokoro:
    def __init__(self, model_path, voices_path):
        self.model_path = model_path
        self.voices_path = voices_path
        self.calls = []
        created.append(self)

    def create(self, text, voice, speed, is_phonemes):
        self.calls.append((text, voice, speed, is_phonemes))
        return [0.0, 0.5, -0.5], 24000


def test_synthesize_loads_once_phonemizes_and_writes_a_wav(tmp_path, monkeypatch):
    write_model_files(tmp_path)
    fake_module = types.ModuleType("kokoro_onnx")
    fake_module.Kokoro = FakeKokoro
    monkeypatch.setitem(sys.modules, "kokoro_onnx", fake_module)
    monkeypatch.setattr(kokoro_engine, "_phonemize", lambda text: "koɲiʨiwa")
    written = []

    def fake_write(path, audio, sample_rate):
        written.append((audio, sample_rate))
        path.write_bytes(b"RIFFwav")

    monkeypatch.setattr(kokoro_engine, "_write_wav", fake_write)
    created.clear()
    audio_dir = tmp_path / "audio"
    first = kokoro_engine.synthesize("こんにちは", "jf_alpha", 1.25, tmp_path, audio_dir)
    second = kokoro_engine.synthesize("またね", "jf_alpha", 1.0, tmp_path, audio_dir)
    assert first != second and len(created) == 1
    assert created[0].calls == [
        ("koɲiʨiwa", "jf_alpha", 1.25, True),
        ("koɲiʨiwa", "jf_alpha", 1.0, True),
    ]
    assert written == [([0.0, 0.5, -0.5], 24000)] * 2
    assert kokoro_engine.is_loaded() is True
    assert (audio_dir / f"{first}.wav").read_bytes() == b"RIFFwav"


def test_unknown_kokoro_voice_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        kokoro_engine.synthesize("hi", "missing", 1.0, tmp_path, tmp_path / "audio")
    assert not (tmp_path / "audio").exists()


def test_failed_synthesis_removes_the_partial_file(tmp_path, monkeypatch):
    write_model_files(tmp_path)

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    kokoro_engine._kokoro = types.SimpleNamespace(create=boom)
    monkeypatch.setattr(kokoro_engine, "_phonemize", lambda text: "phonemes")
    audio_dir = tmp_path / "audio"
    with pytest.raises(RuntimeError):
        kokoro_engine.synthesize("こんにちは", "jf_alpha", 1.0, tmp_path, audio_dir)
    assert list(audio_dir.glob("*")) == []


def test_missing_model_files_are_rejected(tmp_path):
    with pytest.raises(ValueError):
        kokoro_engine._load(tmp_path)


def test_phonemize_uses_misaki_japanese_g2p(monkeypatch):
    calls = []

    class FakeG2P:
        def __call__(self, text):
            calls.append(text)
            return "phonemes", None

    misaki = types.ModuleType("misaki")
    ja = types.ModuleType("misaki.ja")
    ja.JAG2P = FakeG2P
    misaki.ja = ja
    monkeypatch.setitem(sys.modules, "misaki", misaki)
    monkeypatch.setitem(sys.modules, "misaki.ja", ja)
    assert kokoro_engine._phonemize("こんにちは") == "phonemes"
    assert calls == ["こんにちは"]


def test_empty_phonemes_are_rejected(monkeypatch):
    monkeypatch.setattr(kokoro_engine, "_japanese_g2p", lambda text: (" ", None))
    with pytest.raises(ValueError):
        kokoro_engine._phonemize("!!!")


def test_write_wav_writes_24khz_mono_pcm(tmp_path):
    np = pytest.importorskip("numpy")
    path = tmp_path / "out.wav"
    kokoro_engine._write_wav(path, np.array([0.0, 0.5, -0.5], dtype=np.float32), 24000)
    with wave.open(str(path), "rb") as wav:
        assert wav.getnchannels() == 1 and wav.getsampwidth() == 2
        assert wav.getframerate() == 24000 and wav.getnframes() == 3
