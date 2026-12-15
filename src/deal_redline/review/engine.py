"""Playbook-driven contract pre-screener, Agent packet builder, and baselines."""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

from ..core.anchor import CANON
from ..core.models import DocumentStructure, Playbook, PlaybookRule, RedlineFinding, ReviewPlan

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")

# Broad, unguarded keyword baseline simulating naive review without safe_patterns,
# HKEX A1-vs-Listing nuance, or stance isolation.
_BASELINE_RULES: list[tuple[str, str, str, list[str]]] = [
    ("TS-01", "pe_vc_ts_sha", "HIGH", [r"liquidation\s+preference", r"清算优先"]),
    ("TS-02", "pe_vc_ts_sha", "HIGH", [r"anti[- ]dilution", r"反稀释"]),
    ("TS-03", "pe_vc_ts_sha", "CRITICAL", [r"redemption", r"repurchase", r"回购"]),
    ("TS-04", "pe_vc_ts_sha", "CRITICAL", [r"special\s+rights?", r"divestment", r"特殊权利"]),
    ("TS-05", "pe_vc_ts_sha", "HIGH", [r"veto", r"protective\s+provision", r"一票否决", r"保护性条款"]),
    ("TS-06", "pe_vc_ts_sha", "HIGH", [r"drag[- ]along", r"领售权", r"拖售权"]),
    ("TS-07", "pe_vc_ts_sha", "HIGH", [r"vesting", r"non[- ]compete", r"竞业", r"成熟期"]),
    ("TS-08", "pe_vc_ts_sha", "MEDIUM", [r"right\s+of\s+first\s+refusal", r"ROFR", r"优先购买权"]),
    ("TS-09", "pe_vc_ts_sha", "MEDIUM", [r"most\s+favored\s+nation", r"\bMFN\b", r"最惠国"]),
    ("TS-10", "pe_vc_ts_sha", "MEDIUM", [r"exclusivity", r"no[- ]shop", r"排他期"]),
    ("COM-01", "commercial_saas_dpa", "CRITICAL", [r"aggregate\s+liability", r"limitation\s+of\s+liability", r"赔偿责任上限", r"累计赔偿"]),
    ("COM-02", "commercial_saas_dpa", "CRITICAL", [r"\bAI\b", r"model\s+training", r"人工智能", r"大模型"]),
    ("COM-03", "commercial_saas_dpa", "CRITICAL", [r"sub[- ]?process", r"cross[- ]border", r"转委托", r"跨境"]),
    ("COM-04", "commercial_saas_dpa", "HIGH", [r"security\s+incident", r"data\s+breach", r"安全事件", r"数据泄露"]),
    ("COM-05", "commercial_saas_dpa", "HIGH", [r"custom\s+deliverable", r"定制开发", r"知识产权归"]),
    ("COM-06", "commercial_saas_dpa", "MEDIUM", [r"auto[- ]renew", r"自动续"]),
    ("COM-07", "commercial_saas_dpa", "MEDIUM", [r"service\s+credit", r"\bSLA\b", r"可用性"]),
    ("COM-08", "commercial_saas_dpa", "MEDIUM", [r"termination\s+for\s+convenience", r"单方面?.{0,6}解[除约]", r"过渡期"]),
    ("MA-01", "cn_ma_spa", "CRITICAL", [r"sandbagging", r"anti[- ]sandbagging", r"反沙袋", r"实际知晓"]),
    ("MA-02", "cn_ma_spa", "CRITICAL", [r"indemnit", r"basket", r"赔偿上限", r"免赔额", r"基本陈述"]),
    ("MA-03", "cn_ma_spa", "HIGH", [r"condition(?:s)?\s+precedent", r"交割先决条件", r"经营者集中", r"反垄断"]),
    ("MA-04", "cn_ma_spa", "HIGH", [r"leakage", r"ordinary\s+course", r"过渡期", r"分红", r"日常经营"]),
    ("MA-05", "cn_ma_spa", "CRITICAL", [r"pre[- ]closing\s+tax", r"交割前税务", r"未披露负债", r"历史税"]),
    ("MA-06", "cn_ma_spa", "HIGH", [r"non[- ]compete", r"non[- ]solicitation", r"竞业禁止", r"不挖角"]),
    ("MA-07", "cn_ma_spa", "HIGH", [r"escrow", r"holdback", r"托管账户", r"工商变更", r"交易价款"]),
    ("MA-08", "cn_ma_spa", "MEDIUM", [r"exclusivity", r"specific\s+performance", r"排他期", r"实际履行"]),
    ("MA-09", "cn_ma_spa", "CRITICAL", [r"uncapped", r"indefinite", r"无限连带", r"永久有效", r"生存期"]),
    ("MA-10", "cn_ma_spa", "HIGH", [r"material\s+adverse", r"financing\s+out", r"重大不利影响", r"融资先决"]),
]


def _utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_cjk_dominant(text: str) -> bool:
    cjk = len(_CJK_RE.findall(text))
    return cjk >= 6 or (len(text) > 0 and (cjk / len(text)) > 0.12)


_ZH_SUBSTANTIVE_HINT_RE = re.compile(
    r"(?:权|义务|责任|赔偿|违约|终止|回购|竞业|优先|保密|税务|交割|排他|解锁|知晓)"
)


def _is_heading_or_label(style: str, text: str, heading_ctx: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    s_low = style.lower()
    if s_low.startswith("heading") or s_low.startswith("title") or "标题" in s_low:
        return True
    if stripped == heading_ctx and len(stripped) < 90:
        return True
    if _is_cjk_dominant(stripped):
        if len(stripped) < 8:
            return True
        if len(stripped) < 16 and not any(ch in stripped for ch in ("。", "；", "，", "：")):
            return not _ZH_SUBSTANTIVE_HINT_RE.search(stripped)
        return False
    if len(stripped) < 18:
        return True
    return False


def _select_quote_substring(text: str) -> str:
    """Return a clean verbatim quote substring from `text`."""
    if len(text) <= 480:
        return text
    return text


class RegexPreScreener:
    """Offline regex pre-screener emitting advisory clues under Playbook stance & safe-harbor guards."""

    def review(
        self,
        doc: DocumentStructure,
        playbook: Playbook,
        stance: str,
        author: str = "Regex Pre-Screener",
        initials: str = "RP",
    ) -> ReviewPlan:
        if stance not in playbook.supported_stances:
            raise ValueError(
                f"Unsupported stance '{stance}' for playbook '{playbook.playbook_id}'. "
                f"Supported: {playbook.supported_stances}"
            )

        active_rules = [r for r in playbook.rules if stance in r.applies_to_stances]
        findings: list[RedlineFinding] = []
        seq = 0

        for para in doc.paragraphs:
            if _is_heading_or_label(para.style, para.text, para.heading_context):
                continue

            norm_text = para.text.translate(CANON)
            norm_ctx = f"{para.heading_context}\n{para.text}".translate(CANON)

            for rule in active_rules:
                if rule.requires_any_context:
                    if not any(
                        re.search(pat, norm_ctx, flags=re.IGNORECASE | re.DOTALL)
                        for pat in rule.requires_any_context
                    ):
                        continue

                if not any(
                    re.search(pat, norm_text, flags=re.IGNORECASE | re.DOTALL)
                    for pat in rule.trigger_patterns
                ):
                    continue

                if rule.safe_patterns and any(
                    re.search(pat, norm_text, flags=re.IGNORECASE | re.DOTALL)
                    for pat in rule.safe_patterns
                ):
                    continue

                seq += 1
                is_zh = _is_cjk_dominant(para.text)
                replacement = (
                    rule.suggested_redline_zh if is_zh else rule.suggested_redline_en
                )
                fallback = (
                    rule.fallback_redline_zh if is_zh else rule.fallback_redline_en
                )
                risk_level = rule.risk_level_by_stance.get(stance, "MEDIUM")

                findings.append(
                    RedlineFinding(
                        finding_id=f"F{seq:03d}",
                        rule_id=rule.rule_id,
                        rule_title=rule.title if is_zh else rule.title_en,
                        risk_level=risk_level,
                        stance=stance,
                        action=rule.default_action,
                        para_id=para.para_id,
                        quote=_select_quote_substring(para.text),
                        replacement=replacement,
                        comment_summary=f"[Regex Pre-Screen Clue] {rule.description} | 建议：{rule.primary_revision_guidance}",
                        legal_basis=rule.legal_basis,
                        fallback_clause=fallback,
                        confidence=0.65,
                    )
                )

        return ReviewPlan(
            contract_path=doc.source_path,
            playbook_id=playbook.playbook_id,
            stance=stance,
            author=author,
            initials=initials,
            generated_at=_utc_now_iso(),
            findings=findings,
        )


DeterministicPlaybookReviewer = RegexPreScreener


def build_agent_review_packet(
    doc: DocumentStructure,
    playbook: Playbook,
    stance: str,
    include_prescreen: bool = True,
) -> dict:
    """Build a structured packet for LLM/Agent semantic review and surgical redlining."""
    if stance not in playbook.supported_stances:
        raise ValueError(
            f"Unsupported stance '{stance}' for playbook '{playbook.playbook_id}'. "
            f"Supported: {playbook.supported_stances}"
        )

    active_rules = [r for r in playbook.rules if stance in r.applies_to_stances]
    rules_payload = [
        {
            "rule_id": r.rule_id,
            "title": r.title,
            "title_en": r.title_en,
            "category": r.category,
            "risk_level": r.risk_level_by_stance.get(stance, "MEDIUM"),
            "legal_basis": r.legal_basis,
            "description": r.description,
            "walk_away_redline": r.walk_away_redline,
            "primary_revision_guidance": r.primary_revision_guidance,
            "fallback_guidance": r.fallback_guidance,
            "suggested_redline_zh": r.suggested_redline_zh,
            "suggested_redline_en": r.suggested_redline_en,
            "fallback_redline_zh": r.fallback_redline_zh,
            "fallback_redline_en": r.fallback_redline_en,
        }
        for r in active_rules
    ]

    prescreen_clues: list[dict] = []
    if include_prescreen:
        pre_plan = RegexPreScreener().review(doc, playbook, stance)
        prescreen_clues = [
            {
                "rule_id": f.rule_id,
                "para_id": f.para_id,
                "matched_excerpt": f.quote[:120],
            }
            for f in pre_plan.findings
        ]

    paragraphs = [
        {
            "para_id": p.para_id,
            "location": p.location,
            "heading_context": p.heading_context,
            "text": p.text,
        }
        for p in doc.paragraphs
        if p.text.strip()
    ]

    return {
        "protocol": {
            "mode": "surgical_semantic_review",
            "instructions": [
                "Read ALL paragraphs carefully, including Article I Definitions, cross-references, and Tables/Schedules.",
                "Apply ONLY rules in active_rules for the locked stance; do NOT flag compliant safe-harbor clauses.",
                "SURGICAL REDLINING MANDATE: NEVER replace an entire long paragraph with a generic template. "
                "Narrow `quote` to the exact defective phrase/sub-clause (or use `anchor [[defective slice]] context` "
                "or `anchor [[]] context` for insertion-only edits) and draft `replacement` matching the contract's "
                "language, defined terms, party names, and numbering.",
                "Every `quote` MUST be an exact character-for-character substring of the target paragraph's `text`.",
            ],
            "prescreen_disclaimer": (
                "Advisory regex clues only — may miss indirect/cross-clause traps or fire on edge cases; "
                "verify semantically against full text and Definitions."
            ),
        },
        "contract_path": doc.source_path,
        "playbook_id": playbook.playbook_id,
        "playbook_name": playbook.name,
        "jurisdiction": playbook.jurisdiction,
        "stance": stance,
        "active_rules": rules_payload,
        "prescreen_clues": prescreen_clues,
        "paragraphs": paragraphs,
    }


class NaiveBaselineReviewer:
    """Unguarded keyword-based baseline (no safe-harbor guards, stance check, or HKEX A1 nuance)."""

    def review(
        self,
        doc: DocumentStructure,
        playbook: Playbook,
        stance: str,
        author: str = "Naive Baseline",
        initials: str = "NB",
    ) -> ReviewPlan:
        rule_lookup: dict[str, PlaybookRule] = {r.rule_id: r for r in playbook.rules}
        findings: list[RedlineFinding] = []
        seq = 0

        for para in doc.paragraphs:
            if _is_heading_or_label(para.style, para.text, para.heading_context):
                continue

            norm_text = para.text.translate(CANON)
            # Notice baseline ignores stance filtering and safe_patterns,
            # and misses subtle traps like HKEX A1-vs-Listing timing when "A1" isn't flagged specifically.
            for rule_id, pb_id, default_risk, patterns in _BASELINE_RULES:
                if pb_id != playbook.playbook_id:
                    continue
                if any(
                    re.search(pat, norm_text, flags=re.IGNORECASE | re.DOTALL)
                    for pat in patterns
                ):
                    rule = rule_lookup.get(rule_id)
                    seq += 1
                    is_zh = _is_cjk_dominant(para.text)
                    findings.append(
                        RedlineFinding(
                            finding_id=f"B{seq:03d}",
                            rule_id=rule_id,
                            rule_title=(rule.title if is_zh else rule.title_en) if rule else rule_id,
                            risk_level=default_risk,  # type: ignore[arg-type]
                            stance=stance,
                            action="comment_only",
                            para_id=para.para_id,
                            quote=_select_quote_substring(para.text),
                            replacement=None,
                            comment_summary="Unguarded keyword alert without safe-harbor check.",
                            legal_basis="",
                            fallback_clause="",
                            confidence=0.55,
                        )
                    )

        return ReviewPlan(
            contract_path=doc.source_path,
            playbook_id=playbook.playbook_id,
            stance=stance,
            author=author,
            initials=initials,
            generated_at=_utc_now_iso(),
            findings=findings,
        )


DeterministicPlaybookReviewer = RegexPreScreener


def build_agent_review_packet(
    doc: DocumentStructure,
    playbook: Playbook,
    stance: str,
    include_prescreen: bool = True,
) -> dict:
    """Build a structured packet for LLM/Agent semantic review and surgical redlining."""
    if stance not in playbook.supported_stances:
        raise ValueError(
            f"Unsupported stance '{stance}' for playbook '{playbook.playbook_id}'. "
            f"Supported: {playbook.supported_stances}"
        )

    active_rules = [r for r in playbook.rules if stance in r.applies_to_stances]
    rules_payload = [
        {
            "rule_id": r.rule_id,
            "title": r.title,
            "title_en": r.title_en,
            "category": r.category,
            "risk_level": r.risk_level_by_stance.get(stance, "MEDIUM"),
            "legal_basis": r.legal_basis,
            "description": r.description,
            "walk_away_redline": r.walk_away_redline,
            "primary_revision_guidance": r.primary_revision_guidance,
            "fallback_guidance": r.fallback_guidance,
            "suggested_redline_zh": r.suggested_redline_zh,
            "suggested_redline_en": r.suggested_redline_en,
            "fallback_redline_zh": r.fallback_redline_zh,
            "fallback_redline_en": r.fallback_redline_en,
        }
        for r in active_rules
    ]

    prescreen_clues: list[dict] = []
    if include_prescreen:
        pre_plan = RegexPreScreener().review(doc, playbook, stance)
        prescreen_clues = [
            {
                "rule_id": f.rule_id,
                "para_id": f.para_id,
                "matched_excerpt": f.quote[:120],
            }
            for f in pre_plan.findings
        ]

    paragraphs = [
        {
            "para_id": p.para_id,
            "location": p.location,
            "heading_context": p.heading_context,
            "text": p.text,
        }
        for p in doc.paragraphs
        if p.text.strip()
    ]

    return {
        "protocol": {
            "mode": "surgical_semantic_review",
            "instructions": [
                "Read ALL paragraphs carefully, including Article I Definitions, cross-references, and Tables/Schedules.",
                "Apply ONLY rules in active_rules for the locked stance; do NOT flag compliant safe-harbor clauses.",
                "SURGICAL REDLINING MANDATE: NEVER replace an entire long paragraph with a generic template. "
                "Narrow `quote` to the exact defective phrase/sub-clause (or use `anchor [[defective slice]] context` "
                "or `anchor [[]] context` for insertion-only edits) and draft `replacement` matching the contract's "
                "language, defined terms, party names, and numbering.",
                "Every `quote` MUST be an exact character-for-character substring of the target paragraph's `text`.",
            ],
            "prescreen_disclaimer": (
                "Advisory regex clues only — may miss indirect/cross-clause traps or fire on edge cases; "
                "verify semantically against full text and Definitions."
            ),
        },
        "contract_path": doc.source_path,
        "playbook_id": playbook.playbook_id,
        "playbook_name": playbook.name,
        "jurisdiction": playbook.jurisdiction,
        "stance": stance,
        "active_rules": rules_payload,
        "prescreen_clues": prescreen_clues,
        "paragraphs": paragraphs,
    }


def load_external_review_plan(json_path: Path) -> ReviewPlan:
    """Load and schema-validate an external (e.g., live LLM) ReviewPlan JSON file."""
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "plan" in data and isinstance(data["plan"], dict):
        data = data["plan"]
    return ReviewPlan.model_validate(data)


class ExternalPlanReviewer:
    """Reviewer adapter loading pre-generated external ReviewPlans (e.g. bare-prompt LLMs)."""

    def __init__(self, plans_dir: Path, author: str = "External LLM", initials: str = "LLM") -> None:
        self.plans_dir = Path(plans_dir)
        self.author = author
        self.initials = initials

    def load_for_case(
        self,
        case_id: str,
        doc: DocumentStructure,
        playbook: Playbook,
        stance: str,
    ) -> tuple[ReviewPlan, float | None]:
        plan_path = self.plans_dir / f"{case_id}.json"
        if not plan_path.is_file():
            return (
                ReviewPlan(
                    contract_path=doc.source_path,
                    playbook_id=playbook.playbook_id,
                    stance=stance,
                    author=self.author,
                    initials=self.initials,
                    generated_at=_utc_now_iso(),
                    findings=[],
                ),
                None,
            )
        raw = json.loads(plan_path.read_text(encoding="utf-8"))
        latency_ms: float | None = None
        if isinstance(raw, dict):
            meta = raw.get("_benchmark_meta") or raw.get("meta")
            if isinstance(meta, dict) and isinstance(meta.get("latency_ms"), (int, float)):
                latency_ms = float(meta["latency_ms"])
            plan_obj = raw["plan"] if isinstance(raw.get("plan"), dict) else raw
        else:
            plan_obj = raw
        return ReviewPlan.model_validate(plan_obj), latency_ms

    def review(
        self,
        doc: DocumentStructure,
        playbook: Playbook,
        stance: str,
        case_id: str | None = None,
    ) -> ReviewPlan:
        cid = case_id or Path(doc.source_path).stem
        plan, _ = self.load_for_case(cid, doc, playbook, stance)
        return plan
