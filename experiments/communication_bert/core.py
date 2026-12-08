"""Pure data contracts and review gate; never calls a model or service."""
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "experiments/communication_bert/data"
LABELS = ("question", "unclear", "revision_requested", "conditional_acceptance",
          "explicit_acceptance", "rejected")
MODEL_ID = "distilbert/distilbert-base-multilingual-cased"
REVISION = "45c032ab32cc946ad88a166f7cb282f58c753c2e"
FIELDS = ("sample_id", "split", "scenario_family_id", "translation_group_id",
          "language", "text", "label", "label_status", "source", "scope",
          "rationale", "edge_case")


def validate_input(text, scope="existing_proposal_response"):
    if scope != "existing_proposal_response":
        raise ValueError("OUT_OF_SCOPE: Task A requires a response to an existing proposal")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("INVALID_INPUT: nonempty string required; no_response is not a text label")
    if len(text) > 10000:
        raise ValueError("INVALID_INPUT: maximum 10000 characters")
    return text.strip()


def normalized(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def row_hash(row):
    value = {k: row[k] for k in FIELDS}
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_rows(path=None):
    return [json.loads(line) for line in (Path(path) if path else DATA / "dataset.jsonl").read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def read_reviews(path=None):
    with (Path(path) if path else DATA / "label_review.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def validate_rows(rows, expected_counts=True):
    errors, near = [], []
    if not isinstance(rows, list) or not rows:
        return {"errors": ["dataset must be a nonempty list"]}
    valid = []
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or set(r) != set(FIELDS) or any(not isinstance(v, str) for v in r.values()):
            errors.append(f"schema:{i}")
            continue
        try:
            validate_input(r["text"], r["scope"])
        except ValueError as exc:
            errors.append(f"input:{i}:{exc}")
        if (r["label"] not in LABELS or r["split"] not in ("train", "validation", "test")
            or r["language"] not in ("ko", "en") or r["label_status"] != "provisional"
            or r["source"] != "ai_synthetic" or not r["sample_id"]
            or not r["scenario_family_id"] or not r["rationale"]):
            errors.append(f"enum_or_required:{i}")
        if r["language"] == "ko" and not re.search("[가-힣]", r["text"]):
            errors.append(f"language:{i}")
        if r["language"] == "en" and (not re.search("[a-zA-Z]", r["text"]) or re.search("[가-힣]", r["text"])):
            errors.append(f"language:{i}")
        valid.append(r)
    ids = Counter(r["sample_id"] for r in valid)
    errors += [f"duplicate_id:{k}" for k,v in ids.items() if v != 1]
    for field in ("scenario_family_id", "translation_group_id"):
        groups = defaultdict(set)
        for r in valid:
            if r[field]:
                groups[r[field]].add(r["split"])
        errors += [f"cross_split_{field}:{k}" for k,v in groups.items() if len(v) > 1]
    for i,a in enumerate(valid):
        na = normalized(a["text"])
        for b in valid[i+1:]:
            nb = normalized(b["text"])
            if na == nb:
                errors.append(f"duplicate_text:{a['sample_id']}:{b['sample_id']}")
            elif a["split"] != b["split"] and a["language"] == b["language"]:
                ratio = SequenceMatcher(None, na, nb, autojunk=False).ratio()
                wa = set(re.findall(r"\w+", a["text"].casefold()))
                wb = set(re.findall(r"\w+", b["text"].casefold()))
                jaccard = len(wa & wb) / max(1, len(wa | wb))
                if ratio >= 0.88 or (min(len(wa), len(wb)) >= 5 and jaccard >= 0.80):
                    near.append(dict(a=a["sample_id"], b=b["sample_id"], ratio=ratio, jaccard=jaccard))
    errors += [f"near_duplicate:{x['a']}:{x['b']}" for x in near]
    counts = Counter((r["split"],r["label"]) for r in valid)
    languages = Counter((r["split"],r["language"]) for r in valid)
    if expected_counts:
        for split,n in (("train",20),("validation",5),("test",10)):
            for label in LABELS:
                if counts[split,label] != n:
                    errors.append(f"count:{split}:{label}:{counts[split,label]}!={n}")
                lc = Counter(r["language"] for r in valid if r["split"]==split and r["label"]==label)
                if abs(lc["ko"]-lc["en"]) > 1:
                    errors.append(f"class_language_balance:{split}:{label}")
            for lang in ("ko","en"):
                if languages[split,lang] != n*3:
                    errors.append(f"language_balance:{split}:{lang}")
    return dict(errors=errors, rows=len(valid), families=len({r['scenario_family_id'] for r in valid}),
                counts={f"{s}/{l}":v for (s,l),v in sorted(counts.items())},
                languages={f"{s}/{l}":v for (s,l),v in sorted(languages.items())},
                near_duplicates=near, similarity_policy="NFKC alnum exact; cross-split same-language SequenceMatcher>=0.88 or word Jaccard>=0.80 (>=5 tokens)",
                semantic_review="REVIEW_REQUIRED: lexical heuristics cannot prove semantic/translation independence")


def reviewed_rows(rows, reviews):
    """Fail closed; CSV approval is a human workflow record, not authentication."""
    if len(rows) != len(reviews) or len({r.get('sample_id') for r in reviews}) != len(rows):
        raise ValueError("REVIEW_REQUIRED: missing or duplicate review rows")
    by_id = {r["sample_id"]:r for r in reviews}
    result = []
    for r in rows:
        v = by_id.get(r["sample_id"], {})
        if (v.get("review_status") != "approved" or v.get("approved_label") not in LABELS
            or v.get("reviewer", "").strip() != "김형석" or not v.get("reviewed_at", "").strip()):
            raise ValueError(f"REVIEW_REQUIRED:{r['sample_id']}")
        try:
            stamp = datetime.fromisoformat(v["reviewed_at"])
            if stamp.tzinfo is None:
                raise ValueError("timezone required")
        except ValueError as exc:
            raise ValueError("REVIEW_REQUIRED: ISO timestamp with timezone required") from exc
        if v.get("source_sha256") != row_hash(r) or any(v.get(k) != r[k] for k in FIELDS):
            raise ValueError(f"STALE_REVIEW:{r['sample_id']}")
        result.append(dict(r, label=v["approved_label"], label_status="human_reviewed"))
    return result


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
