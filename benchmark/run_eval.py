from __future__ import annotations
import argparse
import json
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

from scoring import score_case

def http_post_json(url: str, payload: Dict[str, Any], timeout: int = 120) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body)

def load_dataset(path: Path) -> List[Dict[str, Any]]:
    out = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            out.append(json.loads(line))
    return out

def main():
    ap = argparse.ArgumentParser(description="Run benchmark evaluation against the backend /analyze endpoint.")
    ap.add_argument("--backend_url", default="http://localhost:8000/analyze")
    ap.add_argument("--dataset", default=str(Path(__file__).parent / "dataset.jsonl"))
    ap.add_argument("--ground_truth", default=str(Path(__file__).parent / "ground_truth.json"))
    ap.add_argument("--strategy", action="append", required=True, help="Repeatable: --strategy tool_based --strategy zero_shot")
    ap.add_argument("--rag", default="true", choices=["true", "false"])
    ap.add_argument("--sleep", type=float, default=0.0)
    ap.add_argument("--out_dir", default=str(Path(__file__).parent / "results"))
    args = ap.parse_args()

    rag = args.rag.lower() == "true"
    dataset = load_dataset(Path(args.dataset))
    gt_all = json.loads(Path(args.ground_truth).read_text(encoding="utf-8"))

    out_root = Path(args.out_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    summary_rows = []

    for strat in args.strategy:
        strat_dir = out_root / strat
        strat_dir.mkdir(parents=True, exist_ok=True)

        case_scores = []
        for item in dataset:
            cid = item["case_id"]
            payload = {
                "strategy": strat,
                "objective": item.get("objective"),
                "plaintext": item.get("plaintext"),
                "config_text": item["config_text"],
                "rag": rag,
            }

            try:
                resp = http_post_json(args.backend_url, payload)
            except Exception as e:
                resp = {"error": str(e), "case_id": cid, "strategy": strat}

            (strat_dir / f"{cid}.json").write_text(json.dumps(resp, indent=2), encoding="utf-8")

            gold_case = gt_all.get(cid, {})
            if "error" not in resp and gold_case:
                s = score_case(resp, gold_case)
                s["case_id"] = cid
                case_scores.append(s)

            if args.sleep:
                time.sleep(args.sleep)

        if case_scores:
            avg_f1 = sum(s["f1"] for s in case_scores) / len(case_scores)
            avg_prec = sum(s["precision"] for s in case_scores) / len(case_scores)
            avg_rec = sum(s["recall"] for s in case_scores) / len(case_scores)
            avg_sev = sum(s["severity_accuracy"] for s in case_scores) / len(case_scores)
        else:
            avg_f1 = avg_prec = avg_rec = avg_sev = 0.0

        summary = {
            "strategy": strat,
            "cases_scored": len(case_scores),
            "avg_precision": avg_prec,
            "avg_recall": avg_rec,
            "avg_f1": avg_f1,
            "avg_severity_accuracy": avg_sev,
        }
        summary_rows.append(summary)
        (strat_dir / "_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    (out_root / "summary.json").write_text(json.dumps(summary_rows, indent=2), encoding="utf-8")
    print(json.dumps(summary_rows, indent=2))

if __name__ == "__main__":
    main()
