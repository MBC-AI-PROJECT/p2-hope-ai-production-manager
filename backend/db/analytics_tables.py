from sqlalchemy import (BigInteger, CheckConstraint, Column, Date, ForeignKey, MetaData,
                        Table, Text, UniqueConstraint)

metadata = MetaData(schema="analytics_data")
REVISION = "0005_analytics"
batch = Table(
    "analysis_batch", metadata,
    Column("batch_id", Text, primary_key=True),
    Column("source_key", Text, nullable=False, unique=True),
    *(Column(key, BigInteger, nullable=False) for key in
      ("attempted_count", "success_count", "failed_count", "excluded_count")),
    Column("content_hash", Text, nullable=False),
    Column("analysis_date", Date, nullable=False),
    Column("collection_date", Date, nullable=False),
    Column("review_status", Text, nullable=False),
    CheckConstraint("success_count >= 5 AND failed_count >= 5 AND excluded_count >= 5 "
                    "AND attempted_count = success_count + failed_count + excluded_count"),
    CheckConstraint("content_hash ~ '^[0-9a-f]{64}$'"),
    CheckConstraint("review_status IN ('review_required','local_reviewed')"),
)
metric = Table(
    "analysis_metric", metadata,
    Column("id", Text, primary_key=True),
    Column("batch_id", Text, ForeignKey(batch.c.batch_id, ondelete="RESTRICT"), nullable=False),
    Column("category", Text, nullable=False),
    Column("metric_key", Text, nullable=False),
    Column("value", BigInteger, nullable=False),
    Column("unit", Text, nullable=False),
    Column("denominator", BigInteger, nullable=False),
    Column("basis", Text, nullable=False),
    UniqueConstraint("batch_id", "category", "metric_key"),
    CheckConstraint("value >= 5 AND denominator - value >= 5"),
)
