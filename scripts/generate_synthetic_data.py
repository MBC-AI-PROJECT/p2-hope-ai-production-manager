"""Generate the versioned P2 BE-01 fixtures using only the standard library."""

import argparse
import csv
import hashlib
import json
import sys
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluation_spec import evaluation_cases
from scripts.fixture_spec import (
    AS_OF, EQUIPMENT, LAYOUTS, PERSONNEL, POLICIES, PROJECTS, TYPE_NAMES,
    VALID_FROM, VALID_UNTIL, VERSION, fields, policy_path,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

SOURCE_IDS = {
    "clients": "SRC-CLIENTS", "projects": "SRC-PROJECTS", "emails": "SRC-EMAILS",
    "rates": "SRC-RATES", "estimates": "SRC-ESTIMATES", "contracts": "SRC-CONTRACTS",
    "payments": "SRC-PAYMENTS", "deliveries": "SRC-DELIVERIES", "invoices": "SRC-INVOICES",
    "evaluation": "SRC-EVALUATION", "dictionary": "SRC-DICTIONARY", "cleaning": "SRC-CLEANING",
}
EVIDENCE = {"deposit": "EV-DEP-003", "balance": "EV-BAL-003", "delivery": "EV-DEL-003"}

REFERENCES = {
    "projects.client_id": "clients.client_id", "emails.project_id": "projects.project_id",
    "estimates.project_id": "projects.project_id", "lines.rate_id": "rates.rate_id (with rate_version)",
    "lines.rate_version": "rates.version (with rate_id)", "contracts.project_id": "projects.project_id",
    "contracts.estimate_id": "estimates.estimate_id", "contracts.estimate_version": "estimates.version",
    "events.subject_id": "email, estimate, contract, payment, delivery or invoice ID",
    "payments.contract_id": "contracts.contract_id", "payments.evidence_id": "sources.source_id",
    "deliveries.contract_id": "contracts.contract_id", "deliveries.evidence_id": "sources.source_id",
    "invoices.contract_id": "contracts.contract_id", "invoices.delivery_id": "deliveries.delivery_id",
    "invoices.confirmed_payment_ids": "payments.payment_id", "allocations.payment_id": "payments.payment_id",
    "evaluation.evidence_ids": "sources.source_id", "dictionary.source_id": "sources.source_id",
    "cleaning.source_id": "sources.source_id",
}
ALLOWED = {
    "synthetic": "true", "currency": "KRW", "kind": "rates: personnel/equipment, payments: deposit/balance",
    "unit": "rates/lines: person/day, device/day, set/day. sources/dictionary: descriptive",
    "status": "pending or confirmed", "approval_mode": "expected_fixture",
    "expected_final_state": "closed", "expected_status": "deliveries: completed, invoices: approved",
    "rule_result": "NOT_TESTED", "retest_result": "NOT_TESTED", "human_verdict": "REVIEW_REQUIRED",
    "category": "수치, 일정 및 범위, 근거, 승인, 중복 및 재무, 운영", "quantity": "1–1000000",
    "version": VERSION, "rate_version": VERSION, "estimate_version": VERSION,
}
MEANINGS = {
    "requested_budget_krw": "고객 희망 예산", "total_krw": "견적 세금 포함 총액 또는 계약 확정 기준 총액",
    "taxable_krw": "소계와 수수료의 합", "unit_price_krw": "일 단가. 견적 행에는 복제한 스냅샷",
    "project_family_id": "개발·평가 간 중복을 금지하는 원본 및 변형 그룹 ID",
    "scheduled_deposit_krw": "예정 선금. 지급 원장 집계에 포함하지 않음",
    "confirmed_paid_snapshot_krw": "인보이스 생성 시점의 확정 지급 합계",
    "amount_due_krw": "인보이스 생성 시 계약 총액에서 확정 지급 합계를 차감한 금액",
    "confirmed_payment_ids": "청구 시점에 확인된 지급 원장 ID 목록",
    "allocations": "지급과 인보이스의 연결. 지급 원장 잔액을 추가 차감하지 않음",
    "expected_state": "합성 이벤트에서 기대하는 상태", "approval_mode": "승인 표기의 출처 구분",
    "input_payload": "평가용 원본 ID와 독립 입력. 의도적 결측·오류 포함 가능",
    "evidence_ids": "해당 사례 판정 기준인 합성 정책 ID 목록",
    "observed_result": "Backend 관측값. 미측정은 null",
    "expected_result": "실행 전에 작성한 제품 QA 기대값",
    "sha256": "등록된 로컬 파일 바이트의 SHA-256",
    "synthetic": "개발용 합성 자료 표시",
}


def synthetic(**values):
    return {**values, "synthetic": True}


def utc(day, hour=0):
    return f"2026-12-{day:02}T{hour:02}:00:00Z"


def round_bps(amount, bps):
    return int((Decimal(amount) * bps / 10000).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def catalog():
    rates = []
    for prefix, kind, entries in (
        ("P", "personnel", [(name, amount, "person/day") for name, amount in PERSONNEL]),
        ("E", "equipment", EQUIPMENT),
    ):
        for number, (name, amount, unit) in enumerate(entries, 1):
            rates.append(synthetic(rate_id=f"RATE-{prefix}-{number:02}", version=VERSION, kind=kind,
                                   name=name, unit=unit, unit_price_krw=amount, valid_from=VALID_FROM,
                                   valid_until=VALID_UNTIL, currency="KRW"))
    return rates


def build_estimate(number, project_id, shoot_days, rates):
    camera_lines = [("RATE-P-03", 2), ("RATE-E-01", 2)]
    selections = camera_lines.copy()
    if number != 3:
        selections += [("RATE-E-02", 1), ("RATE-P-08", 1)]
    lines = []
    for order, (rate_id, quantity) in enumerate(selections, 1):
        rate = rates[rate_id]
        days = 1 if rate_id == "RATE-P-08" else shoot_days
        price = rate["unit_price_krw"]
        lines.append(synthetic(line_id=f"LINE-{number:03}-{order:02}", rate_id=rate_id,
                               rate_version=rate["version"], unit=rate["unit"], unit_price_krw=price,
                               quantity=quantity, days=days, line_amount_krw=price * quantity * days))
    subtotal = sum(line["line_amount_krw"] for line in lines)
    fee = round_bps(subtotal, 1000)
    taxable = subtotal + fee
    tax = round_bps(taxable, 1000)
    return synthetic(estimate_id=f"EST-{number:03}", project_id=project_id, version=VERSION,
                     pricing_date=AS_OF, currency="KRW", fee_bps=1000, tax_bps=1000,
                     subtotal_krw=subtotal, fee_krw=fee, taxable_krw=taxable, tax_krw=tax,
                     total_krw=taxable + tax, lines=lines)


def build_workflow(estimate, project):
    contract_id = "CON-003"
    total = estimate["total_krw"]
    deposit = 500000
    payments = [
        synthetic(payment_id=f"PAY-003-{index:02}", contract_id=contract_id,
                  reference=f"SYNTH-TXN-003-{index:02}", kind=kind, currency="KRW", amount_krw=amount,
                  status="confirmed", recorded_at=recorded, confirmed_at=confirmed, evidence_id=EVIDENCE[kind])
        for index, (kind, amount, recorded, confirmed) in enumerate((
            ("deposit", deposit, utc(2, 3), utc(2, 5)),
            ("balance", total - deposit, utc(8, 1), utc(9, 1)),
        ), 1)
    ]
    delivery = synthetic(delivery_id="DEL-003", contract_id=contract_id, delivered_at=utc(7, 2),
                         deliverable=project["deliverable"], expected_status="completed",
                         evidence_id=EVIDENCE["delivery"])
    created_at = utc(7, 3)
    snapshot = [row for row in payments if row["status"] == "confirmed" and row["confirmed_at"] <= created_at]
    confirmed = sum(row["amount_krw"] for row in snapshot)
    invoice = synthetic(invoice_id="INV-003", contract_id=contract_id, delivery_id=delivery["delivery_id"],
                        version=VERSION, currency="KRW", created_at=created_at, approved_at=utc(7, 4),
                        expected_status="approved", approval_mode="expected_fixture", contract_total_krw=total,
                        confirmed_paid_snapshot_krw=confirmed, amount_due_krw=total - confirmed,
                        confirmed_payment_ids=[row["payment_id"] for row in snapshot],
                        allocations=[synthetic(allocation_id="ALLOC-003-01", payment_id=payments[0]["payment_id"],
                                               amount_krw=deposit)])
    event_specs = (
        ("inquiry", utc(1), "EML-003", "received"),
        ("estimate", utc(1, 1), "EST-003", "draft"),
        ("validation", utc(1, 2), "EST-003", "passed"),
        ("estimate_approval", utc(1, 3), "EST-003", "approved"),
        ("email_approval", utc(1, 4), "EST-003", "approved"),
        ("email_simulated_send", utc(1, 5), "EST-003", "simulated_sent"),
        ("customer_consent", utc(2, 1), "EST-003", "explicit"),
        ("contract", utc(2, 2), contract_id, "active"),
        ("deposit_pending", payments[0]["recorded_at"], payments[0]["payment_id"], "pending"),
        ("deposit_confirmed", payments[0]["confirmed_at"], payments[0]["payment_id"], "confirmed"),
        ("production", utc(5, 1), contract_id, "in_production"),
        ("delivery", delivery["delivered_at"], delivery["delivery_id"], "completed"),
        ("invoice_draft", created_at, invoice["invoice_id"], "draft"),
        ("invoice_approval", invoice["approved_at"], invoice["invoice_id"], "approved"),
        ("balance_pending", payments[1]["recorded_at"], payments[1]["payment_id"], "pending"),
        ("balance_confirmed", payments[1]["confirmed_at"], payments[1]["payment_id"], "confirmed"),
        ("close", utc(9, 2), contract_id, "closed"),
    )
    events = [synthetic(event_id=f"EVENT-003-{index:02}", event_type=event, at=at, subject_id=subject,
                        expected_state=state) for index, (event, at, subject, state) in enumerate(event_specs, 1)]
    contract = synthetic(contract_id=contract_id, project_id=project["project_id"], estimate_id=estimate["estimate_id"],
                         estimate_version=estimate["version"], currency="KRW", total_krw=total,
                         scheduled_deposit_krw=deposit, created_at=utc(2, 2), expected_final_state="closed",
                         approval_mode="expected_fixture", events=events)
    return dict(contracts=[contract], payments=payments, deliveries=[delivery], invoices=[invoice])


def development_rows():
    datasets = dict(clients=[], projects=[], emails=[], rates=catalog(), estimates=[])
    rate_lookup = {row["rate_id"]: row for row in datasets["rates"]}
    for number, (kind, budget, days, deliverable) in enumerate(PROJECTS, 1):
        suffix = f"{number:03}"
        project_id = f"PRJ-{suffix}"
        email = f"client-{suffix}@example.invalid"
        start = date(2026, 12, 5 if number == 3 else 5 + number)
        end = start + timedelta(days=days - 1)
        due = end + timedelta(days=2 if number == 3 else 5)
        project = synthetic(project_id=project_id, client_id=f"CLI-{suffix}", project_family_id=f"DEV-FAM-{suffix}",
                            project_type=kind, requested_budget_krw=budget, shoot_days=days,
                            shoot_start=start.isoformat(), shoot_end=end.isoformat(), delivery_due=due.isoformat(),
                            location_code=f"SYNTH-SET-{suffix}", deliverable=deliverable, included_revision_rounds=1)
        datasets["clients"].append(synthetic(client_id=project["client_id"], name=f"합성 고객사 {suffix}", email=email))
        datasets["projects"].append(project)
        datasets["emails"].append(synthetic(email_id=f"EML-{suffix}", source_message_id=f"SYNTH-MSG-{suffix}",
            project_id=project_id, sender=email, received_at=utc(1), subject=f"[합성 문의] {kind} 제작",
            body=f"{start.isoformat()}부터 {days}일 촬영, {due.isoformat()}까지 {deliverable} 납품을 요청합니다. "
                 f"장소 {project['location_code']}, 수정 1회, 희망 예산 {budget}원입니다."))
        datasets["estimates"].append(build_estimate(number, project_id, days, rate_lookup))
    return {**datasets, **build_workflow(datasets["estimates"][2], datasets["projects"][2])}


def dictionary_rows():
    parent = {"lines": "estimates", "events": "contracts", "allocations": "invoices", "sources": "dictionary"}
    for entity, (path, identity, _) in LAYOUTS.items():
        for field, code in fields(entity).items():
            unit = ("KRW" if field.endswith("_krw") else "bps" if field.endswith("_bps")
                    else "day" if field in ("days", "shoot_days") else "none")
            allowed = ALLOWED.get(field, "")
            if not allowed and unit in ("KRW", "day", "bps"):
                allowed = "1–1000000" if unit == "day" else "0–10000" if unit == "bps" else "0–1000000000000"
                if field in ("requested_budget_krw", "unit_price_krw", "line_amount_krw", "amount_krw"):
                    allowed = "1–1000000000000"
            yield synthetic(entity=entity, file=path, field=field, data_type=TYPE_NAMES[code[0]],
                            nullable=code.endswith("?") or code == "x", unit=unit,
                            meaning=MEANINGS.get(field, field.replace("_", " ")),
                            key_or_reference="PK" if field in identity.split(",") else REFERENCES.get(f"{entity}.{field}", "none"),
                            allowed_values=allowed or "형식 및 문맥 규칙 적용", source_id=SOURCE_IDS[parent.get(entity, entity)])


def cleaning_rows():
    rules = (
        ("projects", "요청의 프로젝트 조건 10종", "금액과 일수 정규화", "KRW 표기와 촬영 일수", "정수 필드", "PRJ-001~PRJ-010"),
        ("emails", "합성 고객 ID", "메일 주소 템플릿", "직접 생성한 고객 코드", "example.invalid 주소", "EML-001~EML-010"),
        ("rates", "요청의 가상 단가 목록", "단가 메타데이터 부여", "가상 금액과 항목명", "일 단위·버전·유효기간·KRW", "RATE-P-01~RATE-E-10"),
        ("estimates", "합성 단가 및 제작 항목", "단가 스냅샷 및 HALF_UP", "수량·일수·단가", "행 금액 및 계산 단계", "EST-001~EST-010"),
        ("evaluation", "MASTER PLAN 13.2 및 별도 작성 사례", "평가 원본 분리", "독립 입력 및 기대값", "평가 family 및 미측정값 null", "QA-001~QA-030"),
    )
    return [synthetic(log_id=f"LOG-{index:03}", source_id=SOURCE_IDS[entity], input_ref=original, rule=rule,
                      before=before, after=after, output_ref=output, action="normalized_at_generation",
                      applied_at=utc(1)) for index, (entity, original, rule, before, after, output) in enumerate(rules, 1)]


def write_rows(root, entity, rows):
    path = root / LAYOUTS[entity][0]
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".json":
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        return
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields(entity), lineterminator="\r\n")
        writer.writeheader()
        writer.writerows({k: str(v).lower() if type(v) is bool else v for k, v in row.items()} for row in rows)


def generate(root):
    datasets = {**development_rows(), "evaluation": evaluation_cases(),
                "dictionary": list(dictionary_rows()), "cleaning": cleaning_rows()}
    sources = []

    def register(source_id, title, path, origin, unit):
        sources.append(synthetic(source_id=source_id, title=title, origin=origin, local_path=path, url=None,
                                 provider="HOPE 합성 데이터 생성기", reference_date=AS_OF, collected_at=None,
                                 unit=unit, update_cycle="수동 버전 개정", usage_terms=None,
                                 sha256=hashlib.sha256((root / path).read_bytes()).hexdigest(),
                                 review_status="synthetic_local"))

    for entity, rows in datasets.items():
        write_rows(root, entity, rows)
        unit = "KRW" if entity in ("rates", "estimates", "contracts", "payments", "invoices") else "record"
        register(SOURCE_IDS[entity], entity, LAYOUTS[entity][0], "작업 지시와 로컬 합성 fixture 정의에서 생성", unit)
    for policy_id, (title, policy) in POLICIES.items():
        path = policy_path(policy_id)
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(f"# {title} {VERSION}\n\n합성 개발 정책 · {policy_id} · synthetic: true\n\n{policy}\n",
                                 encoding="utf-8", newline="\n")
        register(policy_id, title, path, "작업 지시와 개발 계획을 바탕으로 작성한 합성 정책", "document")
    for kind, evidence_id in EVIDENCE.items():
        entity = "deliveries" if kind == "delivery" else "payments"
        register(evidence_id, kind, LAYOUTS[entity][0], "대표 시나리오의 evidence_id가 표시된 합성 원장 행", "record")
    write_rows(root, "sources", sources)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR, help="data 루트")
    args = parser.parse_args()
    generate(args.output_dir)
    print(f"Generated P2 BE-01 {VERSION} in {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
