"""Validate serialized P2 fixtures and record which Backend checks remain unmeasured."""

import argparse
import codecs
import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NotRequired, TypedDict

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from scripts.fixture_spec import EQUIPMENT, LAYOUTS, PERSONNEL, POLICIES, PROJECTS, VERSION, fields, policy_path

GENERATOR = ROOT / "scripts" / "generate_synthetic_data.py"
NESTED = {"lines": "estimates", "events": "contracts", "allocations": "invoices"}
COUNTS = dict(clients=10, projects=10, emails=10, rates=20, estimates=10, lines=38, contracts=1,
              events=17, payments=2, deliveries=1, invoices=1, allocations=1, evaluation=30,
              dictionary=sum(len(fields(entity)) for entity in LAYOUTS), cleaning=5, sources=20)
CATEGORIES = ("수치", "일정 및 범위", "근거", "승인", "중복 및 재무", "운영")
EXPECTED_FILES = {row[0] for row in LAYOUTS.values()} | {policy_path(key) for key in POLICIES}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def decode_cell(raw, code):
    if raw == "" and code.endswith("?"):
        return None
    if code == "n" and re.fullmatch(r"0|[1-9][0-9]*", raw):
        return int(raw)
    if code == "b" and raw in ("true", "false"):
        return raw == "true"
    return raw


def typed(value, code):
    if value is None:
        return code == "x" or code.endswith("?")
    if code[0] in "dt":
        if type(value) is not str:
            return False
        if code[0] == "d":
            return date.fromisoformat(value).isoformat() == value
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ") == value
    return {
        "s": lambda: type(value) is str and bool(value.strip()),
        "n": lambda: type(value) is int,
        "b": lambda: type(value) is bool,
        "o": lambda: type(value) is dict and bool(value),
        "a": lambda: type(value) is list and all(type(item) is dict for item in value),
        "l": lambda: type(value) is list and all(type(item) is str and bool(item) for item in value),
        "x": lambda: False,
    }[code[0]]()


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON field: {key}")
        result[key] = value
    return result


def load(root):
    tables = {}
    for entity, (relative, _, _) in LAYOUTS.items():
        if entity in NESTED:
            continue
        path = root / relative
        if path.suffix == ".json":
            require(not path.read_bytes().startswith(codecs.BOM_UTF8), f"JSON BOM: {relative}")
            tables[entity] = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_object)
            require(type(tables[entity]) is list, f"JSON array: {relative}")
            continue
        require(path.read_bytes().startswith(codecs.BOM_UTF8), f"CSV BOM missing: {relative}")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            schema = fields(entity)
            require(reader.fieldnames == list(schema), f"CSV header: {relative}")
            rows = []
            for row in reader:
                require(set(row) == set(schema) and None not in row.values(), f"CSV row width: {relative}:{reader.line_num}")
                require(all(not raw.lstrip().startswith(("=", "+", "-", "@")) for raw in row.values()),
                        f"CSV spreadsheet expression: {relative}:{reader.line_num}")
                rows.append({key: decode_cell(raw, schema[key]) for key, raw in row.items()})
            tables[entity] = rows
    return tables


def count_and_schema(tables):
    for entity in LAYOUTS:
        rows = tables[entity]
        require(len(rows) == COUNTS[entity], f"{entity}: expected {COUNTS[entity]}, got {len(rows)}")
        schema = fields(entity)
        primary = LAYOUTS[entity][1].split(",")
        keys = set()
        for index, row in enumerate(rows, 1):
            context = f"{entity}[{index}]"
            require(type(row) is dict and row.keys() == schema.keys(), f"{context}: fields")
            for field, code in schema.items():
                require(typed(row[field], code), f"{context}.{field}: expected {code}")
                if code == "n":
                    number = row[field]
                    if type(number) is not int:
                        raise ValueError(f"{context}.{field}: expected {code}")
                    lower, upper = 0, 10**12
                    if field in ("quantity", "days", "shoot_days"):
                        lower, upper = 1, 10**6
                    elif field.endswith("_bps"):
                        upper = 10000
                    elif field in ("requested_budget_krw", "unit_price_krw", "line_amount_krw", "amount_krw"):
                        lower = 1
                    require(lower <= number <= upper, f"{context}.{field}: outside {lower}–{upper}")
            key = tuple(row[field] for field in primary)
            require(key not in keys, f"{context}: duplicate primary key {key}")
            keys.add(key)
            require(row["synthetic"] is True, f"{context}: synthetic flag")
            require(row.get("currency", "KRW") == "KRW", f"{context}: currency")


def lookup(tables, entity, key):
    return {row[key]: row for row in tables[entity]}


def links_and_split(tables, root):
    clients = lookup(tables, "clients", "client_id")
    projects = lookup(tables, "projects", "project_id")
    emails = lookup(tables, "emails", "email_id")
    estimates = lookup(tables, "estimates", "estimate_id")
    sources = lookup(tables, "sources", "source_id")
    for number, (kind, budget, days, _) in enumerate(PROJECTS, 1):
        project = projects[f"PRJ-{number:03}"]
        require((project["project_type"], project["requested_budget_krw"], project["shoot_days"]) == (kind, budget, days),
                f"{project['project_id']}: input profile")
        start, end, due = map(date.fromisoformat, (project["shoot_start"], project["shoot_end"], project["delivery_due"]))
        require((end - start).days + 1 == days and due >= end, f"{project['project_id']}: schedule")
    require(Counter(row["client_id"] for row in projects.values()) == Counter(clients.keys()), "client/project pairing")
    for name, rows in (("email", emails), ("estimate", estimates)):
        require(Counter(row["project_id"] for row in rows.values()) == Counter(projects.keys()), f"{name}/project pairing")
    require(len({row["source_message_id"] for row in emails.values()}) == len(emails), "duplicate source message")
    for row in emails.values():
        require(row["sender"] == clients[projects[row["project_id"]]["client_id"]]["email"], "email sender relationship")
    for entity in ("dictionary", "cleaning"):
        require(all(row["source_id"] in sources for row in tables[entity]), f"{entity}: source relationship")
    require({(row["entity"], row["field"]) for row in tables["dictionary"]} ==
            {(entity, field) for entity in LAYOUTS for field in fields(entity)}, "dictionary field coverage")
    for row in tables["dictionary"]:
        require(row["file"] == LAYOUTS[row["entity"]][0], "dictionary file relationship")
    for source in sources.values():
        relative = source["local_path"]
        require(relative in EXPECTED_FILES and source["url"] is None and source["collected_at"] is None
                and source["usage_terms"] is None and source["review_status"] == "synthetic_local", "source registry scope")
        require(hashlib.sha256((root / relative).read_bytes()).hexdigest() == source["sha256"], f"{relative}: source hash mismatch")
    require({row["local_path"] for row in sources.values()} == EXPECTED_FILES - {LAYOUTS["sources"][0]}, "source coverage")
    for policy_id in POLICIES:
        path = policy_path(policy_id)
        require(sources[policy_id]["local_path"] == path and f"{policy_id} · synthetic: true" in
                (root / path).read_text(encoding="utf-8"), f"{policy_id}: policy evidence")

    cases = tables["evaluation"]
    dev_families = {row["project_family_id"] for row in projects.values()}
    eval_families = {row["project_family_id"] for row in cases}
    require(len(dev_families) == 10 and len(eval_families) == 30 and not dev_families & eval_families, "project family split")
    require(all(f.startswith("DEV-FAM-") for f in dev_families) and
            all(f.startswith("EVAL-FAM-") for f in eval_families), "family namespaces")
    require([row["category"] for row in cases] == [key for key in CATEGORIES for _ in range(5)], "QA category order/count")
    dev_ids = dev_families | clients.keys() | projects.keys() | emails.keys() | estimates.keys()
    for entity in ("contracts", "payments", "deliveries", "invoices", "lines", "events", "allocations"):
        dev_ids.update(lookup(tables, entity, LAYOUTS[entity][1]))
    for number, row in enumerate(cases, 1):
        require(row["case_id"] == f"QA-{number:03}" and row["project_family_id"] == f"EVAL-FAM-{number:03}"
                and row["input_payload"].get("scenario_source_id") == f"EVAL-BASE-{number:03}", "evaluation provenance")
        payload = json.dumps(row["input_payload"], ensure_ascii=False)
        require(not any(re.search(rf"(?<![\w-]){re.escape(key)}(?![\w-])", payload) for key in dev_ids), "development ID in QA payload")
        require(bool(row["evidence_ids"]) and set(row["evidence_ids"]) <= POLICIES.keys() and
                len(set(row["evidence_ids"])) == len(row["evidence_ids"]), "QA evidence linkage")
        require(row["rule_result"] == row["retest_result"] == "NOT_TESTED" and row["human_verdict"] == "REVIEW_REQUIRED",
                "unmeasured Backend result must remain unmeasured")


def half_up(amount, bps):
    quotient, remainder = divmod(amount * bps, 10000)
    return quotient + int(remainder >= 5000)


def calculate_estimates(tables):
    rates = {(row["rate_id"], row["version"]): row for row in tables["rates"]}
    require(Counter(row["kind"] for row in rates.values()) == {"personnel": 10, "equipment": 10}, "rate kind counts")
    for prefix, kind, entries in (("P", "personnel", ((name, price, "person/day") for name, price in PERSONNEL)),
                                  ("E", "equipment", EQUIPMENT)):
        for number, expected in enumerate(entries, 1):
            row = rates[(f"RATE-{prefix}-{number:02}", VERSION)]
            require((row["name"], row["unit_price_krw"], row["unit"]) == expected and row["kind"] == kind, "rate fixture profile")
            require((row["valid_from"], row["valid_until"]) == ("2026-12-01", "2026-12-31"), "rate validity policy")
    for estimate in tables["estimates"]:
        estimate_id = estimate["estimate_id"]
        require(estimate["version"] == VERSION and estimate["lines"], f"{estimate_id}: version or lines")
        subtotal = 0
        for line in estimate["lines"]:
            rate = rates[(line["rate_id"], line["rate_version"])]
            require(rate["valid_from"] <= estimate["pricing_date"] <= rate["valid_until"], f"{estimate_id}: inactive rate")
            require((line["unit_price_krw"], line["unit"]) == (rate["unit_price_krw"], rate["unit"]), f"{estimate_id}: rate snapshot")
            amount = rate["unit_price_krw"] * line["quantity"] * line["days"]
            require(amount == line["line_amount_krw"], f"{estimate_id}: line amount")
            subtotal += amount
        require((estimate["fee_bps"], estimate["tax_bps"]) == (1000, 1000), f"{estimate_id}: fixture bps policy")
        fee = half_up(subtotal, estimate["fee_bps"])
        taxable = subtotal + fee
        tax = half_up(taxable, estimate["tax_bps"])
        actual = tuple(estimate[f"{field}_krw"] for field in ("subtotal", "fee", "taxable", "tax", "total"))
        require(actual == (subtotal, fee, taxable, tax, taxable + tax), f"{estimate_id}: estimate totals")
    require((half_up(300005, 1000), half_up(300004, 1000)) == (30001, 30000), "HALF_UP boundary")


def paid_at(payments, at):
    return [row for row in payments if row["status"] == "confirmed" and row["confirmed_at"] <= at]


def payment_and_workflow(tables):
    contract, = tables["contracts"]
    invoice, = tables["invoices"]
    delivery, = tables["deliveries"]
    sources = lookup(tables, "sources", "source_id")
    estimates = lookup(tables, "estimates", "estimate_id")
    projects = lookup(tables, "projects", "project_id")
    payments = tables["payments"]
    estimate = estimates[contract["estimate_id"]]
    project = projects[contract["project_id"]]
    require((estimate["project_id"], estimate["version"], estimate["total_krw"]) ==
            (project["project_id"], contract["estimate_version"], contract["total_krw"]), "contract estimate linkage")
    require(all(row["contract_id"] == contract["contract_id"] for row in [invoice, delivery, *payments]), "contract descendants")
    require(invoice["delivery_id"] == delivery["delivery_id"] and invoice["version"] == VERSION, "invoice link/version")
    require(delivery["deliverable"] == project["deliverable"] and delivery["expected_status"] == "completed", "delivery scope/status")
    require(len({row["reference"] for row in payments}) == len(payments), "duplicate payment reference")
    require(len({row["evidence_id"] for row in [delivery, *payments]}) == 3, "unique workflow evidence")
    for row in [delivery, *payments]:
        entity = "deliveries" if row is delivery else "payments"
        require(sources[row["evidence_id"]]["local_path"] == LAYOUTS[entity][0], "workflow evidence linkage")
    require(Counter(row["kind"] for row in payments) == {"deposit": 1, "balance": 1}, "payment kinds")
    for row in payments:
        require(row["status"] in ("pending", "confirmed") and (row["status"] == "confirmed") == bool(row["confirmed_at"])
                and contract["created_at"] <= row["recorded_at"] <= (row["confirmed_at"] or row["recorded_at"]), "payment status/timing")
    require(not paid_at([{"status": "pending", "confirmed_at": None, "amount_krw": 500000}], invoice["created_at"]),
            "pending payment must be excluded from confirmed totals")
    deposit = next(row for row in payments if row["kind"] == "deposit")
    balance = next(row for row in payments if row["kind"] == "balance")
    total = contract["total_krw"]
    require(0 < contract["scheduled_deposit_krw"] == deposit["amount_krw"] <= total, "planned deposit")
    require(delivery["delivered_at"] <= invoice["created_at"] < invoice["approved_at"], "invoice chronology")
    snapshot = {row["payment_id"]: row for row in paid_at(payments, invoice["created_at"])}
    ids = invoice["confirmed_payment_ids"]
    require(len(set(ids)) == len(ids) and set(ids) == snapshot.keys(), "snapshot IDs: unique and confirmed at creation")
    paid = sum(row["amount_krw"] for row in snapshot.values())
    require((invoice["contract_total_krw"], invoice["confirmed_paid_snapshot_krw"], invoice["amount_due_krw"]) ==
            (total, paid, total - paid) and paid <= total, "invoice snapshot amounts")
    allocation_ids = [row["payment_id"] for row in invoice["allocations"]]
    require(len(set(allocation_ids)) == len(allocation_ids), "duplicate payment allocation")
    for row in invoice["allocations"]:
        require(0 < row["amount_krw"] <= snapshot[row["payment_id"]]["amount_krw"], "allocation exceeds confirmed payment")
    require(contract["approval_mode"] == invoice["approval_mode"] == "expected_fixture" and
            (invoice["expected_status"], contract["expected_final_state"]) == ("approved", "closed"), "approval fixture status")

    events = contract["events"]
    times = [row["at"] for row in events]
    email, = [row for row in tables["emails"] if row["project_id"] == project["project_id"]]
    require(times == sorted(set(times)), "workflow event ordering")
    expected_events = (
        ("inquiry", email["email_id"], "received"), ("estimate", estimate["estimate_id"], "draft"),
        ("validation", estimate["estimate_id"], "passed"), ("estimate_approval", estimate["estimate_id"], "approved"),
        ("email_approval", estimate["estimate_id"], "approved"), ("email_simulated_send", estimate["estimate_id"], "simulated_sent"),
        ("customer_consent", estimate["estimate_id"], "explicit"), ("contract", contract["contract_id"], "active"),
        ("deposit_pending", deposit["payment_id"], "pending"), ("deposit_confirmed", deposit["payment_id"], "confirmed"),
        ("production", contract["contract_id"], "in_production"), ("delivery", delivery["delivery_id"], "completed"),
        ("invoice_draft", invoice["invoice_id"], "draft"), ("invoice_approval", invoice["invoice_id"], "approved"),
        ("balance_pending", balance["payment_id"], "pending"), ("balance_confirmed", balance["payment_id"], "confirmed"),
        ("close", contract["contract_id"], "closed"),
    )
    actual_events = tuple((row["event_type"], row["subject_id"], row["expected_state"]) for row in events)
    require(actual_events == expected_events, "workflow expected transitions and subject links")
    event_at = {row["event_type"]: row["at"] for row in events}
    anchors = dict(inquiry=email["received_at"], contract=contract["created_at"], deposit_pending=deposit["recorded_at"],
                   deposit_confirmed=deposit["confirmed_at"], delivery=delivery["delivered_at"],
                   invoice_draft=invoice["created_at"], invoice_approval=invoice["approved_at"],
                   balance_pending=balance["recorded_at"], balance_confirmed=balance["confirmed_at"])
    require(all(event_at[event] == at for event, at in anchors.items()), "workflow record timestamps")
    require(event_at["production"][:10] == project["shoot_start"] and delivery["delivered_at"][:10] <= project["delivery_due"],
            "workflow production/delivery schedule")
    return estimate, contract, invoice, payments, event_at


def fixed_answer(workflow):
    # Literal oracle from MASTER PLAN §6 and BE plan §12. Never imported from the generator.
    estimate, contract, invoice, payments, events = workflow
    require(estimate["estimate_id"] == "EST-003", "fixed fixture estimate ID")
    lines = [(row["rate_id"], row["unit_price_krw"], row["quantity"], row["days"]) for row in estimate["lines"]]
    require(lines == [("RATE-P-03", 600000, 2, 1), ("RATE-E-01", 200000, 2, 1)], "fixed fixture inputs")
    actual = tuple(estimate[f"{key}_krw"] for key in ("subtotal", "fee", "taxable", "tax", "total"))
    require(actual == (1600000, 160000, 1760000, 176000, 1936000), "fixed fixture estimate")
    require(contract["scheduled_deposit_krw"] == 500000, "fixed fixture scheduled deposit")
    require(invoice["confirmed_payment_ids"] == ["PAY-003-01"] and
            (invoice["confirmed_paid_snapshot_krw"], invoice["amount_due_krw"]) == (500000, 1436000), "fixed invoice snapshot")
    for key, expected in (("deposit_pending", 1936000), ("deposit_confirmed", 1436000), ("invoice_draft", 1436000),
                          ("balance_pending", 1436000), ("balance_confirmed", 0), ("close", 0)):
        actual = contract["total_krw"] - sum(row["amount_krw"] for row in paid_at(payments, events[key]))
        require(actual == expected, f"fixed fixture balance at {key}: {actual}")
    require(len(invoice["allocations"]) == 1 and invoice["allocations"][0]["payment_id"] == "PAY-003-01"
            and invoice["allocations"][0]["amount_krw"] == 500000, "fixed fixture recorded deposit allocation")


EMAIL_PATTERN = re.compile(r"[\w.+-]+@([\w.-]+\.[A-Za-z]{2,})")
RISK_PATTERNS = (
    re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\b(?:sk-|AIza|gh[pousr]_|xox[baprs]-)[A-Za-z0-9_-]{12,}"),
    re.compile(r"\b(?:api[_ -]?key|password|passwd|access[_ -]?token|secret)\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{8,}", re.I),
    re.compile(r"(?<!\d)\d{6}[- ]?[1-8]\d{6}(?!\d)"),
    re.compile(r"(?<!\d)(?:\+82[ -]?)?(?:0?1[016789]|0[2-6]\d?)[ -]\d{3,4}[ -]\d{4}(?!\d)"),
)


def privacy_scan(root, tables):
    require(all(row["name"].startswith("합성 고객사 ") and
                re.fullmatch(r"client-\d{3}@example\.invalid", row["email"]) for row in tables["clients"]), "client template")
    for relative in sorted(EXPECTED_FILES):
        contents = (root / relative).read_text(encoding="utf-8-sig")
        require(all(domain.lower() == "example.invalid" for domain in EMAIL_PATTERN.findall(contents)), f"{relative}: unexpected email domain")
        require(not any(pattern.search(contents) for pattern in RISK_PATTERNS), f"{relative}: secret or PII pattern")


def regenerate(root):
    with TemporaryDirectory(prefix="p2-be01-") as temporary:
        copies = [root, Path(temporary) / "first", Path(temporary) / "second"]
        for copy in copies[1:]:
            subprocess.run([sys.executable, "-B", str(GENERATOR), "--output-dir", str(copy)], check=True, capture_output=True, text=True)
        for relative in sorted(EXPECTED_FILES):
            original, first, second = [(copy / relative).read_bytes() for copy in copies]
            require(original == first == second, f"{relative}: byte-for-byte regeneration mismatch")


class CheckResult(TypedDict):
    check: str
    status: str
    detail: NotRequired[str]


class ValidationReport(TypedDict):
    dataset_version: str
    python_version: str
    counts: dict[str, int]
    results: list[CheckResult]
    summary: dict[str, int]


def verify(root) -> ValidationReport:
    results: list[CheckResult] = []

    def check(name, operation, ready=True):
        if not ready:
            results.append({"check": name, "status": "NOT_TESTED", "detail": "선행 데이터 검증 실패"})
            return False, None
        try:
            value = operation()
        except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as exc:
            results.append({"check": name, "status": "FAIL", "detail": str(exc)})
            return False, None
        results.append({"check": name, "status": "PASS"})
        return True, value

    def read_tables():
        tables = load(root)
        for entity, parent in NESTED.items():
            tables[entity] = [item for row in tables[parent] for item in row[entity]]
        return tables

    loaded, tables = check("직렬화·UTF-8 인코딩·CSV 수식 접두사", read_tables)
    valid, _ = check("건수·기본 키·합성 표시·필수 필드·자료형·범위", lambda: count_and_schema(tables), loaded)
    check("참조 ID·출처 해시·개발 및 평가 원본 분리", lambda: links_and_split(tables, root), valid)
    check("단가 버전·유효기간·스냅샷·견적 금액", lambda: calculate_estimates(tables), valid)
    workflow_valid, workflow = check("정상 흐름·확정 지급·청구 스냅샷·중복 배분 방지", lambda: payment_and_workflow(tables), valid)
    check("MASTER PLAN 독립 고정 정답", lambda: fixed_answer(workflow), workflow_valid)
    check("정적 비밀 값 및 개인정보 패턴", lambda: privacy_scan(root, tables), valid)
    check("독립 프로세스 2회 데이터 바이트 일치", lambda: regenerate(root))
    results.extend((
        {"check": "Backend 업무 기능 및 제품 QA 30건", "status": "NOT_TESTED", "detail": "Backend 미구현. observed_result는 null"},
        {"check": "사람 검토", "status": "REVIEW_REQUIRED", "detail": "문맥상 실제 개인정보 또는 비밀 여부, 교육용 대표성, 팀 규약 및 다른 PC 재현 확인"},
    ))
    counts_by_status = Counter(row["status"] for row in results)
    return {
        "dataset_version": VERSION, "python_version": sys.version.split()[0],
        "counts": {**{key: len(rows) for key, rows in tables.items()},
                   "policies": sum((root / policy_path(key)).is_file() for key in POLICIES)} if tables is not None else {},
        "results": results,
        "summary": {status: counts_by_status[status] for status in ("PASS", "FAIL", "NOT_TESTED", "REVIEW_REQUIRED")},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--report", type=Path, help="optional UTF-8 JSON results path")
    args = parser.parse_args()
    report = verify(args.data_dir)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    for check in report["results"]:
        print(f"{check['status']} | {check['check']} | {check.get('detail', '')}")
    print(json.dumps(report["counts"], ensure_ascii=False))
    print(json.dumps(report["summary"]))
    return int(report["summary"].get("FAIL", 0) > 0)


if __name__ == "__main__":
    sys.exit(main())
