"""Conservative disk reservation; never replays a possibly submitted write.

Execution recovery record only, not a business database. Successful responses
are NOT enough to release a reservation. Operator reconciliation is separate.
Losing this directory loses protection; back it up and restrict its access.
"""
import hashlib
import json
import os
from pathlib import Path
import re

class FileReservationLedger:
    def __init__(self, directory):
        self.directory = Path(directory).resolve(strict=True)
        if not self.directory.is_dir():
            raise ValueError('RECOVERY_DIRECTORY_REQUIRED')

    def reserve(self, key, digest):
        if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError('RECOVERY_DIGEST_INVALID')
        identity = hashlib.sha256(json.dumps(key, ensure_ascii=True,
            separators=(',', ':'), allow_nan=False).encode()).hexdigest()
        path = self.directory / (identity + '.reservation.json')
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            return False
        # Even a partial write remains a reservation. Never delete on failure.
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump({'request_digest': digest, 'state': 'RESERVED_RECONCILE_BEFORE_RETRY'}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        return True
