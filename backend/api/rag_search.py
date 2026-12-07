"""B12 adapter for verified synthetic policy retrieval."""
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from sqlalchemy import select

from backend.api.core import ApiError
from backend.api.schemas import Identifier
from backend.api.write_schemas import Input
from backend.api.write_service import require_project
from backend.db import models as m
from backend.rag.policy_documents import PolicyError, load_policies, verify_reference
from backend.rag.search import DEMO_THRESHOLD, SearchEngine, SearchUnavailable

engine = SearchEngine()
Query = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512,
                                         pattern=r"^[^\x00]+$")]


class SearchRequest(Input):
    query: Query
    top_k: Annotated[int, Field(strict=True, ge=1, le=5)] = 5
    project_id: Identifier | None = None


class Match(BaseModel):
    chunk_id: str
    source_id: str
    text: str
    uri: str
    score: Annotated[float, Field(ge=-1, le=1)]


class SearchResponse(BaseModel):
    matches: list[Match]
    needs_review: bool


def verified_corpus(db):
    documents = load_policies()
    source, chunk = m.source, m.chunk
    statement = select(chunk.c.id.label("chunk_id"), chunk.c.source_id, chunk.c.source_hash,
                       chunk.c.text, chunk.c.ordinal, source.c.source_hash.label("registered_source_hash"),
                       source.c.uri, source.c.project_id,
                       source.c.synthetic, source.c.review_status).select_from(
        chunk.join(source, chunk.c.source_id == source.c.id)
    ).where(source.c.id.in_(sorted(documents))).with_for_update(read=True, of=(source, chunk))
    verified = []
    for row in db.execute(statement).mappings():
        if row["registered_source_hash"] != row["source_hash"]:
            raise PolicyError("source hash mismatch")
        verify_reference(row, documents)
        verified.append(documents[row["source_id"]])
    return verified if len(verified) == len(documents) else []


def search(db, actor, trace, payload, project_id):
    if payload.project_id is not None:
        require_project(db, payload.project_id, allow_closed=True)
    try:
        corpus = verified_corpus(db)
        ranked = engine.rank(payload.query, corpus)
    except (PolicyError, SearchUnavailable):
        raise ApiError(503) from None
    matches = [Match(chunk_id=doc.chunk_id, source_id=doc.source_id, text=doc.text, uri=doc.uri, score=score)
               for doc, score in ranked[:payload.top_k] if score >= DEMO_THRESHOLD]
    return SearchResponse(matches=matches, needs_review=not matches)


def revalidate_replay(db, actor, trace, payload, project_id, prior_response):
    # Preserve the original envelope only after current authorization, source validation and relevance checks.
    current = search(db, actor, trace, payload, project_id)
    if prior_response.get("data") != current.model_dump(mode="json"):
        raise ApiError(409, "search_result_changed")
