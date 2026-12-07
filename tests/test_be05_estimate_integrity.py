"""Original digest compatibility and B17 verification on stored document versions."""
from datetime import UTC, date, datetime

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.api import history_repository as repo
from backend.api.core import connection
from backend.db import models as m
from backend.db.hashing import content_hash
from backend.finance import estimate_integrity as integrity
from backend.main import create_app
from backend.rag.policy_documents import load_policies, PolicyError
from test_be03_write_api import credentials, database, headers
from test_be05_estimate_api import estimate_db, BODY, B14, POL, b15, revise


@pytest.fixture
def stored():
    docs = load_policies()
    references = []
    for index, doc in enumerate((docs["POL-01"], docs["POL-03"]), 1):
        references.append(dict(evidence_link_id=f"REF-{index:03}", chunk_id=doc.chunk_id, source_id=doc.source_id,
            claim="reference_only", source_hash=doc.source_hash, resolved_chunk_id=doc.chunk_id,
            chunk_source_id=doc.source_id, registered_source_hash=doc.source_hash,
            text=doc.text, ordinal=doc.ordinal, uri=doc.uri, project_id=None,
            synthetic=True, review_status="synthetic_local"))
    items = [dict(item_id="ITEM-001", rate_id="RATE-P-03", rate_version=1, quantity=2, days=1,
                  unit_price_krw=600000, amount_krw=1200000),
             dict(item_id="ITEM-002", rate_id="RATE-E-01", rate_version=1, quantity=2, days=1,
                  unit_price_krw=200000, amount_krw=400000)]
    scope = dict(evidence_source_hashes={row["chunk_id"]: row["source_hash"] for row in references},
                 evidence_text_hashes={doc.chunk_id: doc.text_hash for doc in (docs["POL-01"], docs["POL-03"])},
                 pricing_policy_source_id="POL-01", pricing_policy_source_hash=docs["POL-01"].source_hash,
                 rate_units={row["item_id"]: "day" for row in items}, evidence_usage="reference_only")
    document = dict(document_version_id="DOC-TEST", target_id="EST-TEST", target_type="ESTIMATE",
                    target_version=1, project_id="PRJ-003", pricing_date=date(2026,12,2), status="draft",
                    currency="KRW", subtotal_krw=1600000, fee_krw=160000, taxable_krw=1760000,
                    tax_krw=176000, total_krw=1936000, fee_bps=1000, tax_bps=1000, scope=scope)
    # Independent copy of the pre-change B14/B15 payload structure.
    keys = ("evidence_link_id", "chunk_id", "source_id", "source_hash", "claim")
    original = dict(document, pricing_date="2026-12-02", items=items,
                    evidence_refs=[{key: row[key] for key in keys} for row in references])
    document["content_hash"] = content_hash(original)
    document.update(created_at=datetime(2026,12,2,tzinfo=UTC), materialization_status="ready")
    return document, items, references


def test_original_digest_and_later_workflow_status(stored):
    document, items, references = stored
    assert integrity.estimate_content_hash(document, items[::-1], references[::-1]) == document["content_hash"]
    document.update(status="approved", created_at=datetime(2026,12,4,tzinfo=UTC))
    result = integrity.verify_stored_estimate(document, items, references)
    assert {row["source_id"] for row in result} == {"POL-01", "POL-03"}
    assert set(result[0]) == {"evidence_link_id", "chunk_id", "source_id", "claim"}


@pytest.mark.parametrize(("field","value","reason"), [
    ("text", "tampered", "estimate_evidence_unverified"),
    ("uri", "wrong", "estimate_evidence_unverified"),
    ("ordinal", 1, "estimate_evidence_unverified"),
    ("project_id", "OTHER", "estimate_evidence_unverified"),
    ("synthetic", False, "estimate_evidence_unverified"),
    ("review_status", "pending", "estimate_evidence_unverified"),
    ("source_hash", "0"*64, "estimate_evidence_source_hash_mismatch"),
    ("registered_source_hash", "0"*64, "estimate_evidence_source_hash_mismatch"),
    ("chunk_source_id", "OTHER", "estimate_evidence_reference_missing"),
    ("resolved_chunk_id", None, "estimate_evidence_reference_missing"),
    ("claim", "verified", "invalid_evidence_usage"),
])
def test_changed_evidence_is_never_filtered(stored, field, value, reason):
    document, items, references = stored
    references[1][field] = value
    with pytest.raises(integrity.EstimateIntegrityError, match=f"^{reason}$"):
        integrity.verify_stored_estimate(document, items, references)


@pytest.mark.parametrize(("change","reason"), [
    ("missing", "estimate_evidence_set_mismatch"), ("extra", "estimate_evidence_set_mismatch"),
    ("duplicate", "duplicate_estimate_evidence"), ("no_policy", "estimate_policy_missing"),
    ("missing_snapshot", "estimate_snapshot_missing"), ("malformed", "invalid_estimate_snapshot"),
    ("stored_source", "estimate_evidence_source_hash_mismatch"),
    ("stored_text", "estimate_evidence_text_hash_mismatch"), ("policy_hash", "estimate_policy_mismatch"),
    ("amount", "estimate_content_hash_mismatch"), ("line", "estimate_content_hash_mismatch"),
    ("link_id", "estimate_content_hash_mismatch"),
])
def test_stored_snapshot_and_set_checks(stored, change, reason):
    document, items, references = stored
    scope, key = document["scope"], references[0]["chunk_id"]
    if change == "missing":
        references.pop()
    elif change == "extra":
        references.append(dict(references[0], chunk_id="EXTRA", evidence_link_id="REF-003"))
    elif change == "duplicate":
        references.append(dict(references[0], evidence_link_id="REF-003"))
    elif change == "no_policy":
        references.pop(0)
        scope["evidence_source_hashes"].pop(key)
        scope["evidence_text_hashes"].pop(key)
    elif change == "missing_snapshot":
        scope.pop("evidence_text_hashes")
    elif change == "malformed":
        scope["evidence_text_hashes"] = [key]
    elif change == "stored_source":
        scope["evidence_source_hashes"][key] = "a"*64
    elif change == "stored_text":
        scope["evidence_text_hashes"][key] = "a"*64
    elif change == "policy_hash":
        scope["pricing_policy_source_hash"] = "a"*64
    elif change == "amount":
        document["total_krw"] += 1
    elif change == "line":
        items[0]["quantity"] += 1
    else:
        references[0]["evidence_link_id"] = "CHANGED-ID"
    with pytest.raises(integrity.EstimateIntegrityError, match=f"^{reason}$"):
        integrity.verify_stored_estimate(document, items, references)


def test_b17_contract_and_sanitized_original_failure(stored, credentials, monkeypatch):
    from backend.main import create_app

    document, items, references = stored
    app = create_app()
    app.dependency_overrides[connection] = lambda: None
    monkeypatch.setattr(repo, "estimate", lambda db, key: document)
    monkeypatch.setattr(repo, "estimate_rates_synthetic", lambda db, key: True)
    monkeypatch.setattr(repo, "estimate_items", lambda db, key: items)
    monkeypatch.setattr(repo, "estimate_evidence_snapshot", lambda db, key: references)
    with TestClient(app) as client:
        path, auth = "/api/v1/estimates/DOC-TEST", headers(credentials, "READ")
        original = client.get(path, headers=auth)
        assert original.status_code == 200
        assert original.json()["data"]["evidence_refs"][0] == {key: references[0][key]
            for key in ("evidence_link_id", "source_id", "chunk_id", "claim")}
        assert original.json()["data"]["total_krw"] == 1936000

        def unavailable():
            raise PolicyError("PRIVATE original or registry detail")

        monkeypatch.setattr(integrity, "load_policies", unavailable)
        rejected = client.get(path, headers=auth)
        assert rejected.status_code == 409 and "PRIVATE" not in rejected.text
        assert rejected.json()["error"]["details"]["reason"] == "policy_original_unverified"


def test_postgres_historical_reads_fail_closed_after_chunk_edit(estimate_db, credentials):
    engine, client = estimate_db
    auth = headers(credentials)
    one = client.post(B14, json=BODY, headers=auth)
    assert one.status_code == 201, one.json()
    first = one.json()["data"]["document_version_id"]
    two = client.post(b15(first), json=revise(), headers=headers(credentials))
    assert two.status_code == 201, two.json()
    second = two.json()["data"]["document_version_id"]
    read = headers(credentials, "READ")
    paths = [f"/api/v1/estimates/{key}" for key in (first, second)]
    for version, path in enumerate(paths, 1):
        result = client.get(path, headers=read)
        assert result.status_code == 200 and result.json()["data"]["target_version"] == version
    with engine.begin() as db:
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                db.execute(m.evidence_link.delete().where(m.evidence_link.c.document_version_id == first))
        db.execute(m.chunk.update().where(m.chunk.c.id == POL).values(text="changed"))
    watched = (m.document_version, m.estimate, m.estimate_item, m.evidence_link, m.approval, m.audit_log)
    with engine.connect() as db:
        before = [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched]
    for path in paths:
        result = client.get(path, headers=read)
        assert result.status_code == 409 and "data" not in result.json()
        assert result.json()["error"]["details"]["reason"] == "estimate_evidence_unverified"
    with engine.connect() as db:
        assert [db.execute(select(table).order_by(*table.primary_key.columns)).all() for table in watched] == before
