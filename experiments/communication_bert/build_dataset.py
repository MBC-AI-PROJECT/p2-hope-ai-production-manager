"""Reproducible export of AI-authored scenarios. Refuses to overwrite human reviews."""
import csv
import json
import argparse
from .core import DATA, FIELDS, LABELS, row_hash, validate_rows, write_json


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh-provisional',action='store_true')
    args=parser.parse_args()
    review_path = DATA / "label_review.csv"
    if review_path.exists():
        with review_path.open(encoding='utf-8-sig',newline='') as f:
            existing=list(csv.DictReader(f))
        if not args.refresh_provisional or any(r.get('review_status')!='pending' or any(r.get(k,'').strip() for k in
             ('approved_label','reviewer','reviewed_at','review_notes')) for r in existing):
            raise SystemExit("Existing review CSV preserved; only wholly untouched provisional exports may be refreshed explicitly.")
    scenarios = json.loads((DATA / "scenarios.json").read_text(encoding="utf-8"))
    rows = []
    reasons = ["정보를 묻고 있으며 수락·수정 지시는 없음", "판단 유보 또는 수신 확인만 있으며 의사결정 불명확",
               "구체적 변경 요구, 변경 충족 시 수락 약속은 없음", "조건 충족을 전제로 한 수락, 현재 확정 수락 아님",
               "현재 제안 전체에 대한 명확하고 무조건적인 수락", "현재 제안의 진행을 명시적으로 거절"]
    for index, s in enumerate(scenarios):
        for j, (label, text) in enumerate(zip(LABELS, s["texts"], strict=True)):
            rows.append(dict(sample_id=f"BERT-A-{index+1:02d}-{j+1}", split=s["split"],
                scenario_family_id=f"sf_{s['family']}", translation_group_id="",
                language="ko" if (index+j)%2==0 else "en", text=text, label=label,
                label_status="provisional", source="ai_synthetic", scope="existing_proposal_response",
                rationale=reasons[j], edge_case=("conditional_vs_explicit" if j in (3,4) else
                "revision_vs_conditional" if j==2 else "acknowledgement_not_acceptance" if j==1 else "none")))
    report = validate_rows(rows)
    if report["errors"]:
        raise SystemExit(json.dumps(report, ensure_ascii=False, indent=2))
    (DATA / "dataset.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows), encoding="utf-8")
    for split in ("train","validation","test"):
        (DATA / f"{split}.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows if r['split']==split),encoding="utf-8")
    with review_path.open("w",encoding="utf-8-sig",newline="") as f:
        fields = list(FIELDS)+["source_sha256","review_status","approved_label","reviewer","reviewed_at","review_notes"]
        writer = csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows(dict(r,source_sha256=row_hash(r),review_status="pending",approved_label="",reviewer="",reviewed_at="",review_notes="") for r in rows)
    write_json(DATA / "quality_report.json", report)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
