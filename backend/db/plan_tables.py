"""Production Plan tables share the Backend SQLAlchemy Core metadata."""
from sqlalchemy import Index
from backend.db.models import model

HASH = "content_hash ~ '^[0-9a-f]{64}$'"
plan = model("production_plan", "id:t project_id:t", unique=("project_id", "id project_id"),
             refs=(("project_id", "project.id"),))
version = model("production_plan_version",
    "id:t plan_id:t project_id:t version:i input_project_revision:i requirements_snapshot:j email_snapshot:j "
    "producer_result:j result_schema_version:t snapshot_id:t rate_snapshot:j content_hash:t created_by:t synthetic:z",
    unique=("plan_id version", "id project_id", "id project_id content_hash"),
    checks=(HASH, "version > 0", "input_project_revision > 0", "synthetic",
            "jsonb_typeof(producer_result) = 'object'", "jsonb_typeof(rate_snapshot) = 'array'",
            "jsonb_typeof(requirements_snapshot) = 'object'", "jsonb_typeof(email_snapshot) = 'object'"),
    refs=(("plan_id project_id", "production_plan.id production_plan.project_id"), ("created_by", "principal.id")))
evidence = model("production_plan_evidence",
    "id:t plan_version_id:t project_id:t ref_id:t claim_path:t kind:t target_id:t email_id:t? chunk_id:t? "
    "source_id:t? source_hash:t chunk_text_hash:t?",
    unique=("plan_version_id claim_path ref_id",), checks=(
        "source_hash ~ '^[0-9a-f]{64}$'",
        "(kind = 'project' AND target_id = project_id AND email_id IS NULL AND chunk_id IS NULL "
        "AND source_id IS NULL AND chunk_text_hash IS NULL) OR "
        "(kind = 'email' AND email_id IS NOT NULL AND target_id = email_id AND chunk_id IS NULL "
        "AND source_id IS NULL AND chunk_text_hash IS NULL) OR "
        "(kind = 'rag' AND email_id IS NULL AND chunk_id IS NOT NULL AND target_id = chunk_id "
        "AND source_id IS NOT NULL AND chunk_text_hash IS NOT NULL)"),
    refs=(("plan_version_id project_id", "production_plan_version.id production_plan_version.project_id"),
          ("email_id project_id", "email.id email.project_id"), ("chunk_id", "chunk.id"),
          ("source_id source_hash", "source.id source.source_hash")))
review = model("production_plan_review",
    "id:t plan_version_id:t project_id:t content_hash:t selected_option_id:t? decision:t "
    "reviewed_by:t reason:t review_context:j",
    unique=("plan_version_id", "id plan_version_id project_id content_hash selected_option_id decision"),
    checks=("decision in ('accepted','rejected')", "selected_option_id IN ('A','B')",
            "decision <> 'accepted' OR selected_option_id IS NOT NULL"),
    refs=(("plan_version_id project_id content_hash",
           "production_plan_version.id production_plan_version.project_id production_plan_version.content_hash"),
          ("reviewed_by", "principal.id")))
estimate_link = model("production_plan_estimate_link",
    "estimate_document_version_id:t project_id:t plan_version_id:t review_id:t option_id:t plan_hash:t decision:t",
    pk="estimate_document_version_id", checks=("decision = 'accepted'",),
    refs=(("estimate_document_version_id", "estimate.document_version_id"),
          ("estimate_document_version_id project_id", "document_version.id document_version.project_id"),
          ("review_id plan_version_id project_id plan_hash option_id decision",
           "production_plan_review.id production_plan_review.plan_version_id production_plan_review.project_id "
           "production_plan_review.content_hash production_plan_review.selected_option_id production_plan_review.decision")))
Index("ix_plan_evidence_version", evidence.c.plan_version_id)
PLAN_TABLES = (plan, version, evidence, review, estimate_link)
