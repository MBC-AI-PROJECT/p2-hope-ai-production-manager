"""Canonical JSON v1 for internal document and payment snapshot hashes."""
from datetime import datetime, timezone
from hashlib import sha256
import json


def normalize(value):
    if isinstance(value, datetime):
        if value.utcoffset() is None:
            raise ValueError("Datetime must have an offset")
        return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is list:
        return [normalize(item) for item in value]
    if type(value) is dict and all(type(key) is str for key in value):
        return {key: normalize(item) for key, item in value.items()}
    raise TypeError("Canonical JSON requires strings, integers, booleans, null, arrays or objects")


def content_hash(value):
    encoded = json.dumps(normalize(value), ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    return sha256(encoded).hexdigest()
