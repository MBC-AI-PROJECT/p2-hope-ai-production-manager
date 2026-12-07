"""Evaluate pinned BGE-M3 on verified source files without a DB connection."""
import argparse
import csv
from pathlib import Path

from backend.rag.policy_documents import load_policies
from backend.rag.search import DEMO_THRESHOLD, MODEL_REVISION, SearchEngine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--threshold", default=DEMO_THRESHOLD, type=float)
    parser.add_argument("--top-k", type=int, default=5, choices=range(1, 6))
    args = parser.parse_args()
    documents = list(load_policies().values())
    index = SearchEngine()
    dataset = Path(__file__).with_name("rag_evaluation_queries.csv")
    output_rows = []
    with dataset.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            expected = set(filter(None, row["expected_sources"].split("|")))
            ranked = index.rank(row["query"], documents)
            matches = [doc.source_id for doc, score in ranked[:args.top_k] if score >= args.threshold]
            output_rows.append({**row, "top_k": args.top_k, "threshold": args.threshold, "model_revision": MODEL_REVISION,
                "ranking": "|".join(f"{doc.source_id}:{score:.6f}" for doc, score in ranked),
                "returned": "|".join(matches), "needs_review": str(not matches).lower(),
                "hit_at_1": int(bool(matches and matches[0] in expected)) if expected else "",
                "recall_at_k": round(len(expected.intersection(matches)) / len(expected), 6) if expected else "",
                "unrelated_return": int(bool(matches)) if not expected else ""})
    with args.output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=output_rows[0].keys())
        writer.writeheader()
        writer.writerows(output_rows)


if __name__ == "__main__":
    main()
