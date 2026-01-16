from __future__ import annotations
from typing import Any, Dict, List, Tuple, Optional

SEVERITY_ORDER = ["low", "medium", "high", "critical"]

def normalize_severity(s: Any) -> Optional[str]:
    if s is None:
        return None
    s = str(s).strip().lower()
    aliases = {
        "crit": "critical",
        "sev1": "critical",
        "sev2": "high",
        "sev3": "medium",
        "sev4": "low",
    }
    if s in aliases:
        return aliases[s]
    return s if s in SEVERITY_ORDER else None

def severity_score(pred: Optional[str], gold: str) -> float:
    pred_n = normalize_severity(pred)
    gold_n = normalize_severity(gold) or str(gold).strip().lower()
    if pred_n is None:
        return 0.0
    if pred_n == gold_n:
        return 1.0
    try:
        pi = SEVERITY_ORDER.index(pred_n)
        gi = SEVERITY_ORDER.index(gold_n)
    except ValueError:
        return 0.0
    return 0.5 if abs(pi - gi) == 1 else 0.0

def extract_predicted_issues(response: Dict[str, Any]) -> List[Dict[str, Any]]:
    issues = []
    llm_json = response.get("llm_json")
    if isinstance(llm_json, dict) and isinstance(llm_json.get("issues"), list):
        issues = llm_json.get("issues", [])
    elif isinstance(response.get("issues"), list):
        issues = response.get("issues", [])
    out = []
    for it in issues:
        if not isinstance(it, dict):
            continue
        t = it.get("type") or it.get("category") or it.get("title") or ""
        sev = it.get("severity")
        out.append({
            "type": str(t).strip().lower().replace(" ", "_"),
            "severity": normalize_severity(sev),
        })
    return out

def compute_f1(pred_types: List[str], gold_types: List[str]) -> Tuple[float, float, float, int, int, int]:
    pred_set = set(pred_types)
    gold_set = set(gold_types)
    tp = len(pred_set & gold_set)
    fp = len(pred_set - gold_set)
    fn = len(gold_set - pred_set)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) else 0.0
    return precision, recall, f1, tp, fp, fn

def score_case(response: Dict[str, Any], gold_case: Dict[str, Any]) -> Dict[str, Any]:
    pred_issues = extract_predicted_issues(response)
    pred_types = [i["type"] for i in pred_issues if i.get("type")]
    gold_issues = gold_case.get("expected_issues", [])
    gold_types = [str(i.get("type", "")).strip().lower() for i in gold_issues if i.get("type")]

    precision, recall, f1, tp, fp, fn = compute_f1(pred_types, gold_types)

    pred_by_type = {i["type"]: i for i in pred_issues if i.get("type")}
    sev_scores = []
    for g in gold_issues:
        gtype = str(g.get("type", "")).strip().lower()
        gsev = str(g.get("severity", "")).strip().lower()
        psev = pred_by_type.get(gtype, {}).get("severity")
        sev_scores.append(severity_score(psev, gsev))
    sev_acc = sum(sev_scores) / len(sev_scores) if sev_scores else 0.0

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "severity_accuracy": sev_acc,
    }
