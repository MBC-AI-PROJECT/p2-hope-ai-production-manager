"""Register verified policy chunks atomically; TEST only for this milestone."""
import argparse
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from backend.db import models as m
from backend.db.connection import database, engine_for, verify_target
from backend.rag.policy_documents import load_policies, verify_reference, PolicyError


def ingest(connection):
    documents = load_policies()
    inserted = 0
    for key, doc in sorted(documents.items()):
        source = connection.execute(select(m.source).where(m.source.c.id == key)
            .with_for_update()).mappings().one_or_none()
        if source is None or any(source[k] != v for k, v in dict(
            project_id=None, synthetic=True, review_status="synthetic_local",
            uri=doc.uri, source_hash=doc.source_hash).items()):
            raise PolicyError("policy source mismatch")
        added = connection.execute(insert(m.chunk).values(**doc.row())
            .on_conflict_do_nothing().returning(m.chunk.c.id)).scalar_one_or_none()
        row = connection.execute(select(m.chunk).where(m.chunk.c.source_id == key,
            m.chunk.c.ordinal == doc.ordinal).with_for_update()).mappings().one_or_none()
        if row is None:
            raise PolicyError("chunk registration conflict")
        verify_reference(dict(source_id=key, chunk_id=row["id"], source_hash=row["source_hash"],
            text=row["text"], ordinal=row["ordinal"], uri=source["uri"], project_id=source["project_id"],
            synthetic=source["synthetic"], review_status=source["review_status"]), documents)
        inserted += int(added is not None)
    return {"inserted": inserted, "unchanged": len(documents) - inserted}


def main():
    name = database(argparse.ArgumentParser(description=__doc__), test_only=True)
    engine = engine_for(name)
    try:
        with engine.begin() as connection:
            verify_target(connection, name)
            result = ingest(connection)
        print(result)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
