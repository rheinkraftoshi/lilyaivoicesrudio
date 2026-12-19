import os

os.environ.setdefault("STUDIO_API_KEY", "test-key")

import pytest  # noqa: E402

from api import editing  # noqa: E402
from engine import audio_edit  # noqa: E402

CLIP = "a" * 32


@pytest.mark.parametrize(
    "kwargs",
    [
        {"audio_ids": []},
        {"audio_ids": "not-a-list"},
        {"audio_ids": [CLIP] * 99},
        {"audio_ids": [CLIP], "fmt": "flac"},
        {"audio_ids": [CLIP], "start": -1},
        {"audio_ids": [CLIP], "start": 5, "end": 2},
        {"audio_ids": [CLIP], "end": 0},
        {"audio_ids": [CLIP], "gain_db": 99},
        {"audio_ids": [CLIP], "start": float("nan")},
        {"audio_ids": [CLIP], "gain_db": "loud"},
    ],
)
def test_bad_edit_requests_are_rejected(kwargs):
    with pytest.raises(ValueError):
        editing.edit_audio(**kwargs)


def test_unknown_clip_is_not_found():
    with pytest.raises(FileNotFoundError):
        editing.edit_audio([CLIP])


def test_empty_upload_is_rejected():
    with pytest.raises(ValueError):
        editing.upload_audio(b"")


def graph_of(command):
    return command[command.index("-filter_complex") + 1]


def test_command_joins_then_trims_then_adjusts_volume():
    command = audio_edit.build_command(["a.wav", "b.wav"], "out.mp3", 1.5, 4, -6, "mp3")
    graph = graph_of(command)
    assert graph.count("aformat=") == 2
    assert "concat=n=2:v=0:a=1,atrim=start=1.500:end=4.000,asetpts=PTS-STARTPTS,volume=-6.000dB[out]" in graph
    assert "libmp3lame" in command and command[-1] == "out.mp3"


def test_command_skips_trim_and_volume_when_not_asked():
    graph = graph_of(audio_edit.build_command(["a.wav"], "out.wav", None, None, 0, "wav"))
    assert graph.endswith("concat=n=1:v=0:a=1[out]")
