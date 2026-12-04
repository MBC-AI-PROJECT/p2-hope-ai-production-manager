"""Offline import of verified Drive bytes. Never downloads or overwrites files."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'estimator'


def supply(raw_dir, reference_dir=ROOT / 'references'):
    spec = json.loads((ROOT / 'reference-supply.json').read_text(encoding='utf-8'))
    manifest = json.loads((ROOT / 'references/manifest.json').read_text(encoding='utf-8'))
    expected = {entry['file']: entry['sha256'] for entry in manifest}
    prepared = []
    for entry in spec['files']:
        name = entry['file']
        source = Path(raw_dir) / name
        if not source.is_file():
            raise ValueError(f'RAW_MISSING: {name}; download original Drive file; see reference guide')
        raw = source.read_bytes()
        if len(raw) != entry['raw_bytes'] or hashlib.sha256(raw).hexdigest() != entry['raw_sha256']:
            raise ValueError(f'RAW_HASH_MISMATCH: {name}; do not export/convert or change manifest')
        derived = (raw.decode('utf-8').replace('\r\n', '\n') + '\n').encode('utf-8')
        if hashlib.sha256(derived).hexdigest() != expected[name]:
            raise ValueError(f'DERIVED_HASH_MISMATCH: {name}; source audit required')
        target = Path(reference_dir) / name
        if target.exists() and target.read_bytes() != derived:
            raise ValueError(f'EXISTING_FILE_CONFLICT: {name}; original preserved')
        prepared.append((target, derived))
    # Validate both inputs before writing either; exclusive creation prevents overwrite.
    for target, derived in prepared:
        if not target.exists():
            with target.open('xb') as stream:
                stream.write(derived)
    return {'verdict': 'PASS', 'raw_verified': len(prepared), 'derived_verified': len(prepared)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = supply(args.raw_dir)
    except (ValueError, OSError) as exc:
        # No input content or private absolute path in output.
        message = str(exc) if isinstance(exc, ValueError) and not isinstance(exc, UnicodeError) else 'REFERENCE_IO_OR_ENCODING_ERROR'
        print(json.dumps({'verdict': 'FAIL', 'error': message}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
