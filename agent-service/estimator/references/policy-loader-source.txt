"""Verified full-document chunks for the five versioned synthetic policies."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[2]
PINS = {'POL-01': ('data/synthetic/policies/P2_BE_POL-01_견적단가_이진욱_20261201_v0.1.md', '0706bb3e6e1775505d0c3e7f0418a4c5c177f2dd0f7979489f8c1bf55cda74bb'), 'POL-02': ('data/synthetic/policies/P2_BE_POL-02_촬영및납품범위_이진욱_20261201_v0.1.md', 'bb71679758dbfd8a94a6c1c12a88926b7bd0599e20d85a7153ad36cc20cf751a'), 'POL-03': ('data/synthetic/policies/P2_BE_POL-03_근거관리_이진욱_20261201_v0.1.md', '2b40746634829be47bd66c2467742c7ce3a62f33cad9406d4d7a7d649d91b0fc'), 'POL-04': ('data/synthetic/policies/P2_BE_POL-04_승인및발송_이진욱_20261201_v0.1.md', 'c5db015fc992c874d9fe3b7a36d9e93ba9542898660e07032fbce5c16dd023ad'), 'POL-05': ('data/synthetic/policies/P2_BE_POL-05_정산및운영_이진욱_20261201_v0.1.md', 'a2c0f8e1e24df127767d3b465eb8b065bf481c77744119375e56e6d8b85b1cb2')}


class PolicyError(ValueError):
    pass


@dataclass(frozen=True)
class PolicyDocument:
    source_id: str
    uri: str
    source_hash: str
    text: str
    ordinal: int = 0

    @property
    def chunk_id(self):
        return f"CHUNK-{self.source_id}-{self.source_hash}"

    @property
    def text_hash(self):
        return sha256(self.text.encode("utf-8")).hexdigest()

    def row(self):
        return dict(id=self.chunk_id, source_id=self.source_id, source_hash=self.source_hash,
                    text=self.text, ordinal=self.ordinal)


def load_policies(root=None):
    root = Path(ROOT if root is None else root).resolve()
    try:
        with (root / "data/metadata/source_registry.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = [r for r in csv.DictReader(stream) if r["source_id"] in PINS]
        if len(rows) != len(PINS) or {r["source_id"] for r in rows} != set(PINS):
            raise PolicyError("missing or duplicate policy registry entries")
        result = {}
        for row in rows:
            key = row["source_id"]
            uri, digest = PINS[key]
            if ("data/" + row["local_path"], row["sha256"], row["synthetic"], row["review_status"]) != (uri, digest, "true", "synthetic_local"):
                raise PolicyError("policy registry mismatch")
            path = (root / uri).resolve(strict=True)
            if not path.is_relative_to(root / "data/synthetic/policies"):
                raise PolicyError("policy path outside trusted directory")
            raw = path.read_bytes()
            if sha256(raw).hexdigest() != digest:
                raise PolicyError("policy file hash mismatch")
            body = raw.decode("utf-8")
            if not body.strip():
                raise PolicyError("empty policy")
            result[key] = PolicyDocument(key, uri, digest, body)
        return result
    except (OSError, UnicodeError, KeyError, csv.Error) as exc:
        raise PolicyError("policy input unavailable") from exc


def verify_reference(row, documents):
    doc = documents.get(row["source_id"])
    if doc is None or any(row[key] != value for key, value in dict(
        chunk_id=doc.chunk_id, source_hash=doc.source_hash, project_id=None,
        synthetic=True, review_status="synthetic_local", uri=doc.uri,
        text=doc.text, ordinal=doc.ordinal).items()):
        raise PolicyError("unverified policy chunk")
    return doc.text_hash
