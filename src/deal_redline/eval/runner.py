"""Benchmark runner comparing RegexPreScreener, NaiveBaselineReviewer, and external LLM/Agent plans."""

from __future__ import annotations

import datetime
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from ..core.playbook import default_playbooks_dir, load_playbook
from ..docx_engine.reader import extract_document_structure
from ..docx_engine.redliner import apply_review_plan
from ..review.engine import ExternalPlanReviewer, NaiveBaselineReviewer, RegexPreScreener
from ..review.metrics import compute_surgical_metrics


def _safe_div(num: float, den: float) -> float:
    return round(num / den, 4) if den > 0 else 0.0


def _compute_metrics(case_results: list[dict]) -> dict:
    tp = sum(c["tp"] for c in case_results)
    fp = sum(c["fp"] for c in case_results)
    fn = sum(c["fn"] for c in case_results)
    prec = _safe_div(tp, tp + fp)
    rec = _safe_div(tp, tp + fn)
    f1 = _safe_div(2 * prec * rec, prec + rec)

    crit_exp = sum(c["critical_expected"] for c in case_results)
    crit_hit = sum(c["critical_hits"] for c in case_results)
    decoy_total = sum(c["decoy_total"] for c in case_results)
    decoy_fp = sum(c["decoy_fp"] for c in case_results)
    cit_total = sum(c["citation_total"] for c in case_results)
    cit_hits = sum(c["citation_hits"] for c in case_results)
    anc_total = sum(c["anchor_total"] for c in case_results)
    anc_hits = sum(c["anchor_resolved"] for c in case_results)
    edit_total = sum(c.get("edit_count", 0) for c in case_results)
    surg_total = sum(c.get("surgical_count", 0) for c in case_results)
    cov_list = [c.get("avg_quote_coverage", 0.0) for c in case_results if c.get("edit_count", 0) > 0]
    lat_sum = sum(c["latency_ms"] for c in case_results)

    return {
        "cases": len(case_results),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "critical_expected": crit_exp,
        "critical_hits": crit_hit,
        "critical_recall": _safe_div(crit_hit, crit_exp),
        "decoy_total": decoy_total,
        "decoy_fp": decoy_fp,
        "decoy_fp_rate": _safe_div(decoy_fp, decoy_total),
        "citation_accuracy": _safe_div(cit_hits, cit_total),
        "anchor_total": anc_total,
        "anchor_resolved": anc_hits,
        "anchor_resolution_rate": _safe_div(anc_hits, anc_total) if anc_total > 0 else 1.0,
        "edit_count": edit_total,
        "surgical_count": surg_total,
        "surgical_edit_rate": _safe_div(surg_total, edit_total) if edit_total > 0 else 1.0,
        "avg_quote_coverage": round(sum(cov_list) / len(cov_list), 4) if cov_list else 0.0,
        "avg_latency_ms": round(lat_sum / len(case_results), 2) if case_results else 0.0,
    }


def _evaluate_system_on_case(
    reviewer,
    case_meta: dict,
    doc_struct,
    playbook,
    docx_path: Path,
) -> tuple[dict, list[dict]]:
    if isinstance(reviewer, ExternalPlanReviewer):
        plan, ext_lat = reviewer.load_for_case(
            case_meta["case_id"], doc_struct, playbook, case_meta["stance"]
        )
        latency_ms = round(ext_lat, 2) if ext_lat is not None else 0.0
    else:
        t0 = time.perf_counter()
        plan = reviewer.review(doc_struct, playbook, case_meta["stance"])
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    dry_res = apply_review_plan(docx_path, plan, dry_run=True)
    anchor_total = len(plan.findings)
    anchor_resolved = dry_res.resolved_count
    surgical = compute_surgical_metrics(doc_struct, plan)

    expected_items = case_meta.get("expected_rules") or []
    decoy_items = case_meta.get("compliant_decoys") or []

    exp_counts = Counter(item["rule_id"] for item in expected_items)
    pred_counts = Counter(f.rule_id for f in plan.findings)

    all_rules = set(exp_counts) | set(pred_counts)
    tp = sum(min(pred_counts[r], exp_counts[r]) for r in all_rules)
    fp = sum(max(0, pred_counts[r] - exp_counts[r]) for r in all_rules)
    fn = sum(max(0, exp_counts[r] - pred_counts[r]) for r in all_rules)

    crit_exp_counts = Counter(
        item["rule_id"] for item in expected_items if item.get("severity") == "CRITICAL"
    )
    crit_expected = sum(crit_exp_counts.values())
    crit_hits = sum(min(pred_counts[r], crit_exp_counts[r]) for r in crit_exp_counts)

    decoy_counts = Counter(item["rule_id"] for item in decoy_items)
    decoy_total = sum(decoy_counts.values())
    decoy_fp = 0
    for r, d_cnt in decoy_counts.items():
        excess = max(0, pred_counts[r] - exp_counts[r])
        decoy_fp += min(d_cnt, excess)

    # Citation & legal basis accuracy on predicted true-positive rules
    cit_total = tp
    cit_hits = 0
    seen_for_rule: Counter[str] = Counter()
    for f in plan.findings:
        if seen_for_rule[f.rule_id] < exp_counts[f.rule_id]:
            seen_for_rule[f.rule_id] += 1
            if f.legal_basis.strip() and f.para_id:
                cit_hits += 1

    per_case = {
        "case_id": case_meta["case_id"],
        "title": case_meta.get("title", case_meta["case_id"]),
        "playbook_id": case_meta["playbook_id"],
        "stance": case_meta["stance"],
        "language": case_meta.get("language", "unknown"),
        "expected_count": len(expected_items),
        "predicted_count": len(plan.findings),
        "expected_rules": [x["rule_id"] for x in expected_items],
        "predicted_rules": [f.rule_id for f in plan.findings],
        "decoy_rules": [x["rule_id"] for x in decoy_items],
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "critical_expected": crit_expected,
        "critical_hits": crit_hits,
        "decoy_total": decoy_total,
        "decoy_fp": decoy_fp,
        "citation_total": cit_total,
        "citation_hits": cit_hits,
        "anchor_total": anchor_total,
        "anchor_resolved": anchor_resolved,
        "edit_count": surgical["edit_count"],
        "surgical_count": surgical["surgical_count"],
        "surgical_edit_rate": surgical["surgical_edit_rate"],
        "avg_quote_coverage": surgical["avg_quote_coverage"],
        "latency_ms": latency_ms,
        "passed": (fp == 0 and fn == 0),
    }

    findings_dump = [f.model_dump() for f in plan.findings]
    return per_case, findings_dump


def run_eval_suite(
    dataset_dir: Path,
    playbooks_dir: Path | None = None,
    output_json: Path | None = None,
    external_systems: dict[str, Path] | None = None,
) -> dict:
    """Execute the benchmark suite comparing Playbook Engine, Naive Baseline, and external LLM plans."""
    ddir = Path(dataset_dir)
    gt_files = sorted(ddir.glob("*.ground_truth.yaml"))
    if not gt_files:
        raise FileNotFoundError(f"No *.ground_truth.yaml files found in {ddir}")

    pdir = playbooks_dir or default_playbooks_dir()
    playbooks_cache = {}
    cases_data: list[tuple[dict, object, object, Path]] = []

    for gt_path in gt_files:
        meta = yaml.safe_load(gt_path.read_text(encoding="utf-8"))
        pb_id = meta["playbook_id"]
        if pb_id not in playbooks_cache:
            playbooks_cache[pb_id] = load_playbook(pb_id, playbooks_dir=pdir)
        docx_path = ddir / meta["docx_file"]
        doc_struct = extract_document_structure(docx_path)
        cases_data.append((meta, doc_struct, playbooks_cache[pb_id], docx_path))

    reviewers: dict[str, object] = {
        "regex_prescreener": RegexPreScreener(),
        "naive_baseline": NaiveBaselineReviewer(),
    }
    system_labels: dict[str, str] = {
        "regex_prescreener": "Regex Pre-Screener (Offline Baseline)",
        "naive_baseline": "Naive Keyword Baseline",
    }
    for label, ext_dir in (external_systems or {}).items():
        reviewers[label] = ExternalPlanReviewer(Path(ext_dir), author=label)
        system_labels[label] = label

    systems_report: dict[str, dict] = {}
    sample_previews_by_sys: dict[str, list[dict]] = defaultdict(list)

    for sys_key, reviewer in reviewers.items():
        case_results: list[dict] = []
        rule_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0, "expected": 0})
        by_pb_cases: dict[str, list[dict]] = defaultdict(list)

        for idx, (meta, doc_struct, pb, docx_path) in enumerate(cases_data):
            res, findings_dump = _evaluate_system_on_case(reviewer, meta, doc_struct, pb, docx_path)
            case_results.append(res)
            by_pb_cases[meta["playbook_id"]].append(res)

            exp_c = Counter(res["expected_rules"])
            pred_c = Counter(res["predicted_rules"])
            for r in set(exp_c) | set(pred_c):
                rule_stats[r]["expected"] += exp_c[r]
                rule_stats[r]["tp"] += min(exp_c[r], pred_c[r])
                rule_stats[r]["fp"] += max(0, pred_c[r] - exp_c[r])
                rule_stats[r]["fn"] += max(0, exp_c[r] - pred_c[r])

            if idx < 6:
                sample_previews_by_sys[sys_key].append(
                    {
                        "case_id": meta["case_id"],
                        "title": meta.get("title", meta["case_id"]),
                        "playbook_id": meta["playbook_id"],
                        "stance": meta["stance"],
                        "findings": findings_dump,
                    }
                )

        by_rule = {}
        for rid in sorted(rule_stats):
            st = rule_stats[rid]
            p = _safe_div(st["tp"], st["tp"] + st["fp"])
            r = _safe_div(st["tp"], st["tp"] + st["fn"])
            f1 = _safe_div(2 * p * r, p + r)
            by_rule[rid] = {**st, "precision": p, "recall": r, "f1": f1}

        systems_report[sys_key] = {
            "overall": _compute_metrics(case_results),
            "by_playbook": {
                pb_id: _compute_metrics(clist) for pb_id, clist in sorted(by_pb_cases.items())
            },
            "by_rule": by_rule,
            "per_case": case_results,
        }

    ext_keys = list((external_systems or {}).keys())
    preview_sys = ext_keys[-1] if ext_keys else "regex_prescreener"
    sample_previews = sample_previews_by_sys.get(preview_sys, [])

    summary = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_dir": str(ddir),
        "dataset_count": len(cases_data),
        "system_labels": system_labels,
        "systems": systems_report,
        "sample_previews": sample_previews,
    }

    if output_json is not None:
        out_p = Path(output_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    return summary
