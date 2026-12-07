"""Stored estimate verification, independent of HTTP and database transport."""
import re
from hmac import compare_digest

from backend.db.hashing import content_hash
from backend.rag.policy_documents import PINS, PolicyError, load_policies, verify_reference

POLICY_SOURCE_ID = "POL-01"
POLICY_SOURCE_HASH = PINS[POLICY_SOURCE_ID][1]
REFERENCE_CLAIM = "reference_only"
DOCUMENT_KEYS = ("document_version_id", "project_id", "target_type", "target_id", "target_version",
                 "currency", "fee_bps", "tax_bps", "subtotal_krw", "fee_krw", "taxable_krw",
                 "tax_krw", "total_krw", "scope")
ITEM_KEYS = ("item_id", "rate_id", "rate_version", "quantity", "days", "unit_price_krw", "amount_krw")
PUBLIC_EVIDENCE = ("evidence_link_id", "chunk_id", "source_id", "claim")
HEX_SHA256 = re.compile(r"[0-9a-f]{64}")


class EstimateIntegrityError(ValueError):
    """A fixed reason code suitable for a review response."""


def estimate_content_hash(document, items, references):
    """Reconstruct the original B14/B15 digest with the authored draft status."""
    payload = {key: document[key] for key in DOCUMENT_KEYS}
    payload["status"] = "draft"
    payload["pricing_date"] = document["pricing_date"].isoformat()
    payload["items"] = [{key: item[key] for key in ITEM_KEYS}
                        for item in sorted(items, key=lambda row: row["item_id"])]
    payload["evidence_refs"] = [{key: ref[key] for key in (*PUBLIC_EVIDENCE, "source_hash")}
                                for ref in sorted(references, key=lambda row: row["evidence_link_id"])]
    return content_hash(payload)


def valid_hash(value):
    return isinstance(value, str) and HEX_SHA256.fullmatch(value) is not None


def verify_stored_estimate(document, items, references):
    """Verify a coherent snapshot and return only the public evidence references."""
    scope = document["scope"]
    expected = ("evidence_source_hashes", "evidence_text_hashes", "pricing_policy_source_id",
                "pricing_policy_source_hash", "evidence_usage", "rate_units")
    if not isinstance(scope, dict):
        raise EstimateIntegrityError("invalid_estimate_snapshot")
    if any(key not in scope for key in expected):
        raise EstimateIntegrityError("estimate_snapshot_missing")
    sources, texts, units = (scope[key] for key in ("evidence_source_hashes", "evidence_text_hashes", "rate_units"))
    for mapping in (sources, texts):
        if (not isinstance(mapping, dict) or not mapping
                or any(not isinstance(key, str) or not key or not valid_hash(value) for key, value in mapping.items())):
            raise EstimateIntegrityError("invalid_estimate_snapshot")
    item_ids = {item["item_id"] for item in items}
    if (not items or len(item_ids) != len(items) or not isinstance(units, dict)
            or set(units) != item_ids or any(not isinstance(unit, str) or not unit.strip() for unit in units.values())):
        raise EstimateIntegrityError("invalid_estimate_snapshot")
    if scope["pricing_policy_source_id"] != POLICY_SOURCE_ID or scope["pricing_policy_source_hash"] != POLICY_SOURCE_HASH:
        raise EstimateIntegrityError("estimate_policy_mismatch")
    if scope["evidence_usage"] != REFERENCE_CLAIM:
        raise EstimateIntegrityError("invalid_evidence_usage")

    ids = [row["chunk_id"] for row in references]
    link_ids = {row["evidence_link_id"] for row in references}
    if len(set(ids)) != len(ids) or len(link_ids) != len(ids):
        raise EstimateIntegrityError("duplicate_estimate_evidence")
    if set(ids) != set(sources) or set(ids) != set(texts):
        raise EstimateIntegrityError("estimate_evidence_set_mismatch")
    if not any(row["source_id"] == POLICY_SOURCE_ID for row in references):
        raise EstimateIntegrityError("estimate_policy_missing")

    try:
        documents = load_policies()
    except PolicyError:
        raise EstimateIntegrityError("policy_original_unverified") from None
    for row in references:
        key = row["chunk_id"]
        if row["claim"] != REFERENCE_CLAIM:
            raise EstimateIntegrityError("invalid_evidence_usage")
        if (row["resolved_chunk_id"] != key or row["source_id"] is None
                or row["source_id"] != row["chunk_source_id"]):
            raise EstimateIntegrityError("estimate_evidence_reference_missing")
        if not valid_hash(row["source_hash"]) or row["source_hash"] != row["registered_source_hash"] or sources[key] != row["source_hash"]:
            raise EstimateIntegrityError("estimate_evidence_source_hash_mismatch")
        try:
            text_hash = verify_reference(row, documents)
        except PolicyError:
            raise EstimateIntegrityError("estimate_evidence_unverified") from None
        if texts[key] != text_hash:
            raise EstimateIntegrityError("estimate_evidence_text_hash_mismatch")

    digest = document["content_hash"]
    try:
        matches = valid_hash(digest) and compare_digest(digest, estimate_content_hash(document, items, references))
    except (AttributeError, KeyError, TypeError, ValueError):
        raise EstimateIntegrityError("invalid_estimate_snapshot") from None
    if not matches:
        raise EstimateIntegrityError("estimate_content_hash_mismatch")
    return [{key: row[key] for key in PUBLIC_EVIDENCE} for row in references]
