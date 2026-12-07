"""Read-only public-reference catalog, independent of rates and RAG."""
from datetime import date
from hashlib import sha256
from typing import Literal

from pydantic import BaseModel, JsonValue
from sqlalchemy import select

from backend.api.core import ApiError
from backend.api.service import decode_cursor, dto, paginated
from backend.db.models import source
from backend.db.reference_tables import reference_item as item

Category = Literal["crew_role", "equipment_model", "facility", "production_type", "price_observation"]


class ReferenceSource(BaseModel):
    source_id: str
    url: str
    provider: str | None
    license: str
    terms_url: str
    source_revision: str | None
    notice: str
    related_source_ids: list[str]
    related_source_urls: list[str]


class ReferenceItem(BaseModel):
    id: str
    category: Category
    name: str
    dataset: str
    batch_id: str
    collected_date: date
    reference_date: date | None
    review_status: str
    synthetic: Literal[False]
    details: dict[str, JsonValue]
    source: ReferenceSource


def query():
    return select(item, source.c.uri, source.c.provider, source.c.license).join(
        source, item.c.source_id == source.c.id)


def as_item(row):
    values = dict(row)
    values["source"] = dict(source_id=row["source_id"], url=row["uri"], provider=row["provider"],
                            license=row["license"], **row["attribution"])
    return dto(ReferenceItem, values)


def list_items(db, category, q, limit, cursor):
    search = q.strip() if q else ""
    # Fingerprint the search so long Unicode terms fit the shared cursor size limit.
    scope = ["reference_items", category, sha256(search.encode()).hexdigest()]
    after = decode_cursor(scope, cursor)
    stmt = query()
    if category is not None:
        stmt = stmt.where(item.c.category == category)
    if search:
        stmt = stmt.where(item.c.name.icontains(search, autoescape=True))
    if after is not None:
        stmt = stmt.where(item.c.id > after)
    rows = db.execute(stmt.order_by(item.c.id).limit(limit + 1)).mappings().all()
    return paginated(rows, limit, scope, "id", as_item)


def detail(db, item_id):
    row = db.execute(query().where(item.c.id == item_id)).mappings().one_or_none()
    if row is None:
        raise ApiError(404)
    return as_item(row)
