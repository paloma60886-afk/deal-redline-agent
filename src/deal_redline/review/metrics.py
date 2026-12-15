"""Surgical redlining metrics measuring quote coverage and minimal-invasive precision."""

from __future__ import annotations

from ..core.anchor import CANON, parse_bracket_quote
from ..core.models import DocumentStructure, ReviewPlan


def _resolve_para_length(
    para_id: str | None,
    quote: str,
    para_len: dict[str, int],
    para_texts: list[tuple[str, str]],
) -> int:
    if para_id and para_id in para_len:
        return para_len[para_id]
    full_quote, _, _ = parse_bracket_quote(quote)
    norm_q = full_quote.translate(CANON).strip()
    if norm_q:
        for pid, text in para_texts:
            if norm_q in text.translate(CANON):
                return para_len.get(pid, len(text.strip()))
    return max(1, len(norm_q))


def compute_surgical_metrics(doc_struct: DocumentStructure, plan: ReviewPlan) -> dict:
    """Measure how surgical (sub-clause minimal-invasive) a ReviewPlan's edits are."""
    para_len: dict[str, int] = {
        p.para_id: len(p.text.strip()) for p in doc_struct.paragraphs
    }
    para_texts: list[tuple[str, str]] = [
        (p.para_id, p.text) for p in doc_struct.paragraphs
    ]

    edit_count = 0
    surgical_count = 0
    comment_only_count = 0
    coverages: list[float] = []
    whole_para_overrides: list[str] = []
    per_finding: dict[str, dict] = {}

    for finding in plan.findings:
        if finding.action == "comment_only":
            comment_only_count += 1
            per_finding[finding.finding_id] = {
                "is_surgical": True,
                "coverage": 0.0,
                "mode": "comment_only",
            }
            continue

        edit_count += 1
        if finding.action == "insert":
            surgical_count += 1
            coverages.append(0.0)
            per_finding[finding.finding_id] = {
                "is_surgical": True,
                "coverage": 0.0,
                "mode": "surgical_insert",
            }
            continue

        full_quote, rel_start, rel_end = parse_bracket_quote(finding.quote)
        tgt_len = max(0, rel_end - rel_start) if full_quote else len(finding.quote.strip())
        p_len = _resolve_para_length(finding.para_id, finding.quote, para_len, para_texts)
        coverage = min(1.0, tgt_len / max(1, p_len))
        coverages.append(coverage)

        # For substantial clauses (>= 60 chars), replacing >= 75% of the paragraph
        # indicates whole-paragraph template override rather than surgical redlining.
        is_surgical = (p_len < 60) or (coverage < 0.75)
        if is_surgical:
            surgical_count += 1
        else:
            whole_para_overrides.append(finding.finding_id)

        per_finding[finding.finding_id] = {
            "is_surgical": is_surgical,
            "coverage": round(coverage, 4),
            "mode": "surgical_edit" if is_surgical else "whole_para_override",
        }

    surgical_rate = round(surgical_count / edit_count, 4) if edit_count > 0 else 1.0
    avg_cov = round(sum(coverages) / len(coverages), 4) if coverages else 0.0

    return {
        "edit_count": edit_count,
        "surgical_count": surgical_count,
        "comment_only_count": comment_only_count,
        "surgical_edit_rate": surgical_rate,
        "avg_quote_coverage": avg_cov,
        "whole_para_overrides": whole_para_overrides,
        "per_finding": per_finding,
    }
