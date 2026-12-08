"""Integration tests for the dedicated P2 test database."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from threading import Event
from uuid import uuid4

from alembic import command
from alembic.config import Config
from psycopg import Error as PsycopgError
import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import DBAPIError, IntegrityError

from backend.db import models as m
from backend.db.connection import TEST, verify_target
from backend.db.hashing import content_hash
from backend.db.seed import EXPECTED, intake, seed
from postgres_cluster import new_engine

ROOT = Path(__file__).resolve().parents[1]
AT = datetime(2026, 12, 1, tzinfo=timezone.utc)
HASH = content_hash({"synthetic": True})


def test_canonical_json():
    assert content_hash({"b": 1, "a": "한"}) == content_hash({"a": "한", "b": 1})
    with pytest.raises(TypeError):
        content_hash({"money": 0.5})


def test_seed_input():
    assert {table.name: len(rows) for table, rows in intake()} == EXPECTED


@pytest.fixture(scope="module")
def engine(postgres_url):
    engine = new_engine(postgres_url)
    try:
        with engine.begin() as c:
            verify_target(c, TEST)
            cfg = Config(str(ROOT / "alembic.ini"))
            cfg.attributes["connection"] = c
            # This fixture verifies the original public schema at revision 0003.
            command.upgrade(cfg, "0003_production_plan")
            command.upgrade(cfg, "0003_production_plan")
            assert set(inspect(c).get_table_names()) == set(m.metadata.tables) | {"alembic_version"}
            assert c.exec_driver_sql("select version_num from alembic_version").scalar_one() == "0003_production_plan"
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db(engine):
    with engine.connect() as c:
        transaction = c.begin()
        try:
            yield c
        finally:
            transaction.rollback()


def add(c, table, **values):
    c.execute(table.insert().values(**values))


def reject(c, code, operation):
    with pytest.raises(IntegrityError) as failure:
        with c.begin_nested():
            operation()
    original = failure.value.orig
    assert isinstance(original, PsycopgError)
    assert original.sqlstate == code


def test_seed_twice_and_conflict_rollback(db):
    result = seed(db)
    assert all(value["inserted"] + value["unchanged"] == EXPECTED[key] for key, value in result.items())
    assert all(value["inserted"] == 0 for value in seed(db).values())
    for table in m.metadata.tables.values():
        assert db.scalar(select(func.count()).select_from(table)) == EXPECTED.get(table.name, 0)
    with pytest.raises(ValueError, match="Seed conflict"):
        with db.begin_nested():
            seed(db, [(m.client, [
                dict(id="ROLLBACK-CLIENT", display_name="Synthetic", email=None, synthetic=True),
                dict(id="CLI-001", display_name="Conflicting fixture", email=None, synthetic=True),
            ])])
    assert db.scalar(select(m.client.c.id).where(m.client.c.id == "ROLLBACK-CLIENT")) is None


def document(c, key, kind, target=None, *, project="PRJ-003"):
    add(c, m.document_version, id=key, project_id=project, target_type=kind,
        target_id=target or key, target_version=1, content_hash=HASH,
        materialization_status="assembling", status="draft")


def ready(c, key):
    c.execute(m.document_version.update().where(m.document_version.c.id == key).values(materialization_status="ready"))


def quote(c, key, *, project="PRJ-003"):
    document(c, key, "ESTIMATE", project=project)
    add(c, m.estimate, document_version_id=key, project_id=project, target_type="ESTIMATE",
        currency="KRW", pricing_date=date(2026, 12, 1), scope_json={}, fee_bps=1000, tax_bps=1000,
        subtotal_krw=1600000, fee_krw=160000, taxable_krw=1760000, tax_krw=176000, total_krw=1936000)


def item(c, doc, key, rate_id, price, version=1, quantity=2):
    add(c, m.estimate_item, id=key, estimate_document_id=doc, rate_id=rate_id, rate_version=version,
        quantity=quantity, days=1, unit_price_krw=price, amount_krw=quantity * price)


def approval(c, key, kind, validation=None, state="approved"):
    if validation is None:
        validation = f"VAL-{key}"
        add(c, m.validation, id=validation, document_version_id=key, content_hash=HASH,
            result="passed", rule_version="fixture", errors_json=[])
    add(c, m.approval, id=f"APP-{key}", document_version_id=key, validation_id=validation,
        target_type=kind, target_id=key, target_version=1, content_hash=HASH, approval_status=state,
        requested_by="synthetic-test", approved_by="synthetic-test" if state == "approved" else None,
        approved_at=AT if state == "approved" else None)


def test_document_and_rate_constraints(db):
    seed(db)
    document(db, "MISSING", "EMAIL")
    reject(db, "23514", lambda: ready(db, "MISSING"))
    reject(db, "23503", lambda: add(db, m.automation_action, document_version_id="MISSING",
                                   target_type="AUTOMATION_ACTION", provider="test", scope_json={}, payload_json={}))
    reject(db, "23505", lambda: document(db, "MISSING", "EMAIL"))
    reject(db, "23503", lambda: add(db, m.project, id="BAD-FK", client_id="BAD", project_family_id="TEST",
                                   status="inquiry", revision=1, requirements_json={}, synthetic=True))
    quote(db, "QUOTE")
    reject(db, "23503", lambda: item(db, "QUOTE", "BAD-VERSION", "RATE-P-03", 600000, version=99))
    reject(db, "23514", lambda: item(db, "QUOTE", "BAD-PRICE", "RATE-P-03", 1))
    reject(db, "23514", lambda: item(db, "QUOTE", "BAD-QTY", "RATE-P-03", 600000, quantity=0))
    reject(db, "23514", lambda: ready(db, "QUOTE"))
    item(db, "QUOTE", "CREW", "RATE-P-03", 600000)
    item(db, "QUOTE", "CAM", "RATE-E-01", 200000)
    ready(db, "QUOTE")
    reject(db, "23514", lambda: item(db, "QUOTE", "EXTRA", "RATE-E-01", 200000))
    reject(db, "23514", lambda: db.execute(m.estimate_item.delete().where(m.estimate_item.c.id == "CAM")))
    reject(db, "23514", lambda: db.execute(m.document_version.update().where(m.document_version.c.id == "QUOTE").values(content_hash="0"*64)))
    approval(db, "QUOTE", "ESTIMATE")
    document(db, "MAIL", "EMAIL")
    add(db, m.email_draft, document_version_id="MAIL", target_type="EMAIL", recipients_json=[], subject="test", body="test")
    ready(db, "MAIL")
    reject(db, "23503", lambda: approval(db, "MAIL", "EMAIL", "VAL-QUOTE", state="pending"))


def contract(c, key, *, project="PRJ-003", email_id="EML-003"):
    quote(c, key, project=project)
    item(c, key, key+"-CREW", "RATE-P-03", 600000)
    item(c, key, key+"-CAM", "RATE-E-01", 200000)
    ready(c, key)
    approval(c, key, "ESTIMATE")
    evidence = "SRC-" + key
    add(c, m.source, id=evidence, project_id=project, uri="fixture:"+key,
        synthetic=True, title="Synthetic test evidence", review_status="fixture")
    add(c, m.customer_response, id="RESP-"+key, project_id=project, estimate_document_id=key, email_id=email_id,
        response_type="explicit_acceptance", evidence_id=evidence, unresolved_conditions_json=[],
        verified_by="synthetic-test", observed_at=AT)
    add(c, m.contract, id=key, project_id=project, estimate_document_id=key, customer_response_id="RESP-"+key,
        internal_approval_id="APP-"+key, currency="KRW", total_krw=1936000, payment_terms_json={},
        deposit_due_krw=500000, status="active")


def payment(c, key, contract_id, amount, confirmed=True, reference=None):
    add(c, m.payment, id=key, contract_id=contract_id, reference=reference or key,
        kind="deposit", currency="KRW", amount_krw=amount, paid_at=AT, revision=1,
        confirmation_status="confirmed" if confirmed else "pending",
        evidence_id="SRC-"+contract_id, confirmed_at=AT if confirmed else None,
        confirmed_by="synthetic-test" if confirmed else None)


def balance(c, key):
    return c.exec_driver_sql("select remaining_balance_krw from contract_balance where contract_id=%s", (key,)).scalar_one()


def test_prj003_finance(db):
    seed(db)
    contract(db, "C1")
    contract(db, "C2")
    values = db.execute(select(m.estimate.c.subtotal_krw, m.estimate.c.fee_krw, m.estimate.c.tax_krw,
                               m.estimate.c.total_krw).where(m.estimate.c.document_version_id == "C1")).one()
    assert tuple(values) == (1600000, 160000, 176000, 1936000)
    payment(db, "DEP", "C1", 500000, False)
    assert balance(db, "C1") == 1936000
    db.execute(m.payment.update().where(m.payment.c.id == "DEP").values(confirmation_status="confirmed",
               confirmed_at=AT, confirmed_by="synthetic-test"))
    assert balance(db, "C1") == 1436000
    reject(db, "23514", lambda: db.execute(m.payment.delete().where(m.payment.c.id == "DEP")))
    reject(db, "23505", lambda: payment(db, "DUP", "C1", 1, reference="DEP"))
    reject(db, "23514", lambda: payment(db, "OVER", "C1", 1436001))
    payment(db, "PENDING", "C1", 1, False)
    payment(db, "OTHER", "C2", 1)
    document(db, "INV", "INVOICE")
    add(db, m.invoice, document_version_id="INV", target_type="INVOICE", contract_id="C1",
        kind="final", currency="KRW", contract_total_krw=1936000, credited_paid_snapshot_krw=500000,
        amount_due_krw=1436000, payment_snapshot_hash=HASH)
    ready(db, "INV")
    approval(db, "INV", "INVOICE")

    def allocate(key, payment_id, amount):
        add(db, m.payment_allocation, id=key, payment_id=payment_id, invoice_document_id="INV", amount_krw=amount)

    reject(db, "23514", lambda: allocate("PEND", "PENDING", 1))
    reject(db, "23514", lambda: allocate("CROSS", "OTHER", 1))
    reject(db, "23514", lambda: allocate("OVER", "DEP", 500001))
    allocate("A", "DEP", 500000)
    assert balance(db, "C1") == 1436000
    payment(db, "BAL", "C1", 1436000)
    assert balance(db, "C1") == 0


def test_concurrent_confirmation(engine):
    schema = "be02_race_" + uuid4().hex
    ddl = ROOT / "backend" / "migrations" / "versions"
    key = "CONCURRENCY-FIXTURE"

    def use_schema(connection):
        connection.exec_driver_sql(f"set local search_path to {schema}")

    with engine.begin() as setup:
        setup.exec_driver_sql(f"create schema {schema}")
    try:
        with engine.begin() as setup:
            use_schema(setup)
            for name in ("0001_tables.sql", "0001_guards.sql"):
                setup.exec_driver_sql(
                    (ddl / name).read_text(encoding="utf-8"),
                    execution_options={"no_parameters": True}
                )
            from importlib import import_module
            from alembic.migration import MigrationContext
            from alembic.operations import Operations

            migration = import_module("backend.migrations.versions.0002_project_title")
            with Operations.context(MigrationContext.configure(setup)):
                migration.upgrade()
            seed(setup)
            contract(setup, key)

        started = Event()
        timed_out = Event()
        committed = Event()

        def competitor():
            with engine.connect() as other:
                with other.begin():
                    use_schema(other)
                    other.exec_driver_sql("set local lock_timeout='1s'")
                    started.set()
                    with pytest.raises(DBAPIError) as blocked:
                        with other.begin_nested():
                            payment(other, "RACE-B", key, 1200000)
                    original = blocked.value.orig
                    assert isinstance(original, PsycopgError)
                    assert original.sqlstate == "55P03"
                timed_out.set()
                assert committed.wait(5)
                with other.begin():
                    use_schema(other)
                    reject(other, "23514", lambda: payment(other, "RACE-B", key, 1200000))

        with engine.connect() as first:
            with ThreadPoolExecutor(max_workers=1) as workers:
                tx = first.begin()
                try:
                    use_schema(first)
                    payment(first, "RACE-A", key, 1200000)
                    future = workers.submit(competitor)
                    assert started.wait(5)
                    assert timed_out.wait(5)
                    tx.commit()
                    committed.set()
                    future.result(timeout=8)
                finally:
                    if tx.is_active:
                        tx.rollback()
    finally:
        with engine.begin() as cleanup:
            cleanup.exec_driver_sql(f"drop schema {schema} cascade")
