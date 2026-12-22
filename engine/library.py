"""Permanent audio storage: one audio file plus one JSON record per item, in a directory."""
import hashlib
import json
import logging
import os
import re
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

FORMATS = ("wav", "mp3", "ogg")
_ITEM_ID = re.compile(r"^[0-9a-f]{32}$")


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _record_path(library_dir, item_id):
    if not _ITEM_ID.match(item_id):
        raise FileNotFoundError("Library item not found")
    return Path(library_dir) / f"{item_id}.json"


def _write_record(directory, record):
    path = Path(directory) / f"{record['id']}.json"
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(record))
        os.replace(temporary, path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise


def count(library_dir):
    return sum(1 for _ in Path(library_dir).glob("*.json"))


def add(library_dir, source_path, meta):
    """Copy an audio file into the library and write its record. Returns the record."""
    directory = Path(library_dir)
    directory.mkdir(parents=True, exist_ok=True)
    item_id = uuid.uuid4().hex
    audio = directory / f"{item_id}{source_path.suffix}"
    shutil.copyfile(source_path, audio)
    record = {
        **meta,
        "id": item_id,
        "format": audio.suffix[1:],
        "size_bytes": audio.stat().st_size,
        "sha256": sha256_of(audio),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    try:
        _write_record(directory, record)
    except OSError:
        audio.unlink(missing_ok=True)
        raise
    return record


def get(library_dir, item_id):
    """Return (record, audio path). Raises FileNotFoundError when the item is missing or unreadable."""
    record_path = _record_path(library_dir, item_id)
    try:
        record = json.loads(record_path.read_text())
        if record["format"] not in FORMATS:
            raise ValueError("unknown format")
    except OSError:
        raise FileNotFoundError("Library item not found")
    except (ValueError, KeyError, TypeError) as error:
        logger.error("Unreadable library record %s: %s", record_path.name, error)
        raise FileNotFoundError("Library item not found") from error
    audio = Path(library_dir) / f"{item_id}.{record['format']}"
    if not audio.is_file():
        raise FileNotFoundError("Library item not found")
    return record, audio


def update(library_dir, item_id, changes):
    """Change fields of an item's record and write it back. Returns the new record."""
    record, _ = get(library_dir, item_id)
    record = {**record, **changes}
    _write_record(library_dir, record)
    return record


def list_items(library_dir):
    """All readable records, newest first. An unreadable record is skipped, not fatal."""
    records = []
    for path in Path(library_dir).glob("*.json"):
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            logger.error("Skipping unreadable library record %s", path.name)
            continue
        if isinstance(record, dict):
            records.append(record)
    return sorted(records, key=lambda record: record.get("created_at", ""), reverse=True)


def remove(library_dir, item_id):
    _, audio = get(library_dir, item_id)
    # Record first: a leftover audio file is invisible, a leftover record would be a ghost in the list.
    _record_path(library_dir, item_id).unlink(missing_ok=True)
    audio.unlink(missing_ok=True)
