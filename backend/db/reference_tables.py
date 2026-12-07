"""Storage for the separate public-reference catalog."""
from sqlalchemy import Boolean, CheckConstraint, Column, Date, ForeignKey, Index, MetaData, Table, Text
from sqlalchemy.dialects.postgresql import JSONB

from backend.db.models import source

SCHEMA = "reference_data"
PREVIOUS_REVISION = "0003_production_plan"
REFERENCE_REVISION = "0004_reference_items"
CATEGORIES = ("crew_role", "equipment_model", "facility", "production_type", "price_observation")

reference_item = Table(
    "reference_item", MetaData(),
    Column("id", Text, primary_key=True),
    Column("category", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("source_id", Text, ForeignKey(source.c.id, ondelete="RESTRICT"), nullable=False),
    Column("dataset", Text, nullable=False),
    Column("batch_id", Text, nullable=False),
    Column("collected_date", Date, nullable=False),
    Column("reference_date", Date),
    Column("review_status", Text, nullable=False),
    Column("synthetic", Boolean, nullable=False),
    Column("details", JSONB, nullable=False),
    Column("attribution", JSONB, nullable=False),
    CheckConstraint("NOT synthetic", name="ck_reference_item_public"),
    CheckConstraint("jsonb_typeof(details) = 'object' AND jsonb_typeof(attribution) = 'object'",
                    name="ck_reference_item_json_objects"),
    CheckConstraint("category IN ('crew_role','equipment_model','facility','production_type','price_observation')",
                    name="ck_reference_item_category"),
    schema=SCHEMA,
)
Index("ix_reference_item_category_id", reference_item.c.category, reference_item.c.id)
