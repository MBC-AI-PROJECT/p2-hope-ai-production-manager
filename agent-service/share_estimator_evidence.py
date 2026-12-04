"""Publish text evidence with user-home prefixes redacted; retain source hashes.

Run after verification, against a private evidence directory. This does not alter
test results or the source directory. Output must be a new directory.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

USER_HOME = re.compile(r'''(?i)[a-z]:[\\/]+Users[\\/]+[^\\/\s"'<>,]+''')


def sanitize(data):
    text = data.decode('utf-8')
    shared, count = USER_HOME.subn('<USER_HOME>', text)
    return shared.encode('utf-8'), count


def publish(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if not source.is_dir() or output == source or source in output.parents:
        raise ValueError('Separate source and output directories required')
    if output.exists():
        raise FileExistsError('Output must not already exist')
    prepared = []
    for path in sorted(source.rglob('*')):
        if path.is_symlink():
            raise ValueError('Symlink input is not supported')
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        if str(relative) == 'SHARED_EVIDENCE_MANIFEST.json':
            raise ValueError('Already-published evidence is not a raw source')
        raw = path.read_bytes()
        shared, count = sanitize(raw)
        prepared.append((relative, raw, shared, count))
    output.mkdir(parents=True, exist_ok=False)
    records = []
    for relative, raw, shared, count in prepared:
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(shared)
        records.append(dict(file=relative.as_posix(), original_sha256=sha256(raw).hexdigest(),
                            shared_sha256=sha256(shared).hexdigest(), replacements=count))
    manifest = dict(kind='SHARED DERIVATIVE; private raw source retained separately',
                    rule='Replace Windows user-home prefix only with <USER_HOME>; preserve all other bytes',
                    files=records)
    (output/'SHARED_EVIDENCE_MANIFEST.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = publish(args.source, args.output)
    print(json.dumps({'files': len(result['files']),
                      'replacements': sum(row['replacements'] for row in result['files'])}))
