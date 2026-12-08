"""Package-owned pinned references; callers cannot provide registry/manifest paths."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from .contracts import decode, ContractError
from .pins import MANIFEST_SHA256

ROOT=Path(__file__).resolve().parent
BACKEND_COMMIT="17b7b321f34accadadea7c224f43067bd6352c89"

def load():
    raw=(ROOT/"references/manifest.json").read_bytes()
    if sha256(raw).hexdigest()!=MANIFEST_SHA256: raise ContractError("manifest_integrity")
    manifest=decode(raw.decode("utf-8"))
    assets={}
    for entry in manifest["files"]:
        path=ROOT/entry["path"]
        if not path.resolve().is_relative_to(ROOT): raise ContractError("reference_path")
        data=path.read_bytes()
        if sha256(data).hexdigest()!=entry["sha256"]: raise ContractError("reference_integrity")
        assets[entry["path"]]=decode(data.decode("utf-8"), max_bytes=4194304)
    return deepcopy(assets),deepcopy(manifest)
