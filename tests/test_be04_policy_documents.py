from pathlib import Path
import shutil
from hashlib import sha256
import pytest
from backend.rag.policy_documents import ROOT, load_policies, verify_reference, PolicyError


def test_all_policy_bytes():
    docs = load_policies()
    assert len(docs) == 5
    assert len({d.chunk_id for d in docs.values()}) == 5
    for d in docs.values():
        assert d.text.encode("utf-8") == (ROOT / d.uri).read_bytes()
        assert d.text_hash == d.source_hash == sha256(d.text.encode("utf-8")).hexdigest()
    assert docs == load_policies()


def reference(doc):
    return dict(chunk_id=doc.chunk_id, source_id=doc.source_id, source_hash=doc.source_hash,
                uri=doc.uri, text=doc.text, ordinal=doc.ordinal, synthetic=True,
                review_status="synthetic_local", project_id=None)


@pytest.mark.parametrize("field,value", [("text","fake"),("chunk_id","fake"),("source_hash","0"*64),
    ("ordinal",1),("project_id","OTHER"),("synthetic",False),("review_status","pending"),
    ("uri","other.md"),("source_id","UNREGISTERED")])
def test_invalid_reference(field,value):
    docs = load_policies()
    row = reference(docs["POL-01"])
    assert verify_reference(row,docs) == docs["POL-01"].text_hash
    row[field] = value
    with pytest.raises(PolicyError):
        verify_reference(row,docs)


def test_modified_original(tmp_path):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    path = tmp_path / load_policies()["POL-01"].uri
    path.write_bytes(path.read_bytes() + b"tampered")
    with pytest.raises(PolicyError):
        load_policies(tmp_path)


def test_modified_registry(tmp_path):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    path = tmp_path / "data/metadata/source_registry.csv"
    raw = path.read_bytes()
    path.write_bytes(raw.replace(load_policies()["POL-01"].source_hash.encode(), b"0"*64))
    with pytest.raises(PolicyError):
        load_policies(tmp_path)
