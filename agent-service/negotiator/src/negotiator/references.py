"""호출자 신뢰 설정에서 전달한 anchor만 사용한다. 고객 입력 anchor를 사용하면 안 된다."""
from pathlib import Path, PureWindowsPath
from .canonical_hash import canonical_hash, raw_sha256, strict_loads, CONTEXT_MAX_BYTES
from .schema_validation import validate

class ReferenceVerificationError(ValueError):
    def __init__(self,code):
        self.code=code
        super().__init__(code)

def _fail(code): raise ReferenceVerificationError(code)

def verify_references(manifest, *, trusted_anchor, source_root):
    """Return integrity evidence without mutating the manifest or promoting authority.

    trusted_anchor must originate in a separately approved launcher configuration.
    This low-level API cannot authenticate a Python caller's assertion of provenance.
    """
    if trusted_anchor is None: _fail('NEG_TRUST_ANCHOR_MISSING')
    try:
        validate('manifest',manifest)
        validate('trust-anchor',trusted_anchor)
    except ValueError as exc:
        raise ReferenceVerificationError('NEG_REFERENCE_SCHEMA_INVALID') from exc
    if canonical_hash('manifest',manifest)!=trusted_anchor['approved_manifest_hash']:
        _fail('NEG_MANIFEST_HASH_MISMATCH')
    entries=manifest['entries']; pins=trusted_anchor['pinned_sources']
    if len({e['reference_id'] for e in entries})!=len(entries): _fail('NEG_DUPLICATE_REFERENCE')
    if len({p['reference_id'] for p in pins})!=len(pins): _fail('NEG_DUPLICATE_PIN')
    pin_map={p['reference_id']:p for p in pins}
    if set(pin_map)!={e['reference_id'] for e in entries}: _fail('NEG_REFERENCE_PIN_SET_MISMATCH')
    try: root=Path(source_root).resolve(strict=True)
    except OSError as exc: raise ReferenceVerificationError('NEG_REFERENCE_ROOT_MISSING') from exc
    results=[]
    for entry in entries:
        pin=pin_map[entry['reference_id']]
        if entry['source_uri']!=pin['source_uri'] or entry['raw_sha256']!=pin['raw_sha256']:
            _fail('NEG_REFERENCE_PIN_MISMATCH')
        relative=entry['local_relative_path']
        if not relative: _fail('NEG_REFERENCE_PATH_MISSING')
        win=PureWindowsPath(relative)
        if win.is_absolute() or win.drive or ':' in relative or '\\' in relative or Path(relative).is_absolute() or '..' in Path(relative).parts:
            _fail('NEG_REFERENCE_PATH_ESCAPE')
        try:
            source=(root/relative).resolve(strict=True)
            if not source.is_relative_to(root): _fail('NEG_REFERENCE_PATH_ESCAPE')
            if not source.is_file(): _fail('NEG_REFERENCE_MISSING')
            if source.stat().st_size>CONTEXT_MAX_BYTES: _fail('NEG_REFERENCE_SIZE_EXCEEDED')
            with source.open('rb') as handle: raw=handle.read(CONTEXT_MAX_BYTES+1)
        except OSError as exc: raise ReferenceVerificationError('NEG_REFERENCE_MISSING') from exc
        if len(raw)>CONTEXT_MAX_BYTES: _fail('NEG_REFERENCE_SIZE_EXCEEDED')
        if len(raw)!=entry['byte_length'] or raw_sha256(raw)!=pin['raw_sha256']:
            _fail('NEG_REFERENCE_HASH_MISMATCH')
        # Canonical hash is optional; its local projection uses the record domain.
        if entry['canonical_hash'] is not None:
            try: observed=canonical_hash('record',strict_loads(raw,max_bytes=CONTEXT_MAX_BYTES))
            except ValueError as exc: raise ReferenceVerificationError('NEG_REFERENCE_CANONICAL_INVALID') from exc
            if observed!=entry['canonical_hash']: _fail('NEG_REFERENCE_CANONICAL_MISMATCH')
        if entry['authority_status']=='approved' and entry['approval_reference_id'] is None:
            _fail('NEG_REFERENCE_APPROVAL_MISSING')
        results.append({'reference_id':entry['reference_id'],'status':'VERIFIED','raw_sha256':pin['raw_sha256'],'authority_status':entry['authority_status']})
    return {'status':'VERIFIED','manifest_id':manifest['manifest_id'],'manifest_hash':trusted_anchor['approved_manifest_hash'],'trust_anchor_id':trusted_anchor['anchor_id'],'entries':results}
