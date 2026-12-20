"""Immutable, deduplicated input receipts for fresh football forecast freezes."""

import hashlib
import json

from ..atomic import create_exclusive


def save_input_manifest(output, files, archive_sha):
    """Store checksums of bytes consumed by the loader, before linking a forecast."""
    payload = dict(spec="football-archive-inputs-v1", archive_sha256=archive_sha,
                   files=dict(sorted(files.items())))
    encoded = (json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    checksum = hashlib.sha256(encoded).hexdigest()
    path = output / "input_manifests" / (checksum + ".json")
    try:
        create_exclusive(path, encoded)
    except FileExistsError:
        if path.read_bytes() != encoded:
            raise ValueError("Frozen football input manifest mismatch") from None
    return checksum
