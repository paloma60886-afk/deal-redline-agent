"""Live LLM Playbook Reviewer with deterministic OOXML Anchor Guard & 1-round repair."""

from __future__ import annotations

import datetime
import json
import os
import re
import urllib.request
from typing import Literal

from ..core.anchor import CANON, parse_bracket_quote
from ..core.models import (
    ActionType,
    DocumentStructure,
    Playbook,
    PlaybookRule,
    RedlineFinding,
    ReviewPlan,
    RiskLevel,
)
from .engine import build_agent_review_packet

_VALID_ACTIONS: set[str] = {"replace", "delete", "insert", "comment_only"}
_VALID_RISKS: set[str] = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}


def _utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def extract_json_object(raw_text: str) -> dict:
    """Parse JSON from raw LLM output, stripping optional markdown code fences."""
    cleaned = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("LLM response JSON must be an object containing 'findings'")
    return data


def _quote_matches_text(quote: str, para_text: str) -> bool:
    full_q, _, _ = parse_bracket_quote(quote)
    norm_q = full_q.translate(CANON)
    if not norm_q:
        return False
    return norm_q in para_text.translate(CANON)


def normalize_and_guard_findings(
    raw_findings: list[dict],
    doc: DocumentStructure,
    playbook: Playbook,
    stance: str,
) -> tuple[list[RedlineFinding], list[dict]]:
    """Normalize raw LLM findings and enforce deterministic OOXML anchor verification.

    Returns (validated_findings, unresolved_items_for_repair).
    """
    rule_map: dict[str, PlaybookRule] = {r.rule_id: r for r in playbook.rules}
    para_map: dict[str, str] = {p.para_id: p.text for p in doc.paragraphs}

    normalized: list[RedlineFinding] = []
    unresolved: list[dict] = []

    for idx, item in enumerate(raw_findings, start=1):
        if not isinstance(item, dict):
            continue
        rule_id = str(item.get("rule_id") or "CUSTOM").strip()
        rule = rule_map.get(rule_id)

        raw_risk = str(item.get("risk_level") or "").upper().strip()
        if raw_risk in _VALID_RISKS:
            risk_level: RiskLevel = raw_risk  # type: ignore[assignment]
        elif rule is not None:
            risk_level = rule.risk_level_by_stance.get(stance, "MEDIUM")
        else:
            risk_level = "MEDIUM"

        raw_action = str(item.get("action") or "").lower().strip()
        replacement = item.get("replacement")
        if raw_action in _VALID_ACTIONS:
            action: ActionType = raw_action  # type: ignore[assignment]
        else:
            action = "replace" if replacement else "comment_only"
        if action in ("replace", "insert") and replacement is None:
            action = "comment_only"

        quote = str(item.get("quote") or "").strip()
        para_id = str(item.get("para_id") or "").strip() or None

        # Deterministic Anchor Guard: verify para_id + quote, or auto-locate unique match
        resolved_pid: str | None = None
        if quote:
            if para_id and para_id in para_map and _quote_matches_text(quote, para_map[para_id]):
                resolved_pid = para_id
            else:
                hits = [
                    pid for pid, ptxt in para_map.items() if _quote_matches_text(quote, ptxt)
                ]
                if len(hits) == 1:
                    resolved_pid = hits[0]
                elif para_id in para_map and len(hits) > 1 and para_id in hits:
                    resolved_pid = para_id

        if resolved_pid is None:
            unresolved.append(
                {
                    "index": idx,
                    "rule_id": rule_id,
                    "para_id": para_id,
                    "quote": quote,
                    "reason": "Quote not found verbatim in specified paragraph or unique across document",
                    "raw_item": item,
                }
            )
            continue

        rule_title = str(item.get("rule_title") or "").strip()
        if not rule_title:
            if rule is not None:
                has_cjk = bool(re.search(r"[\u4e00-\u9fff]", para_map[resolved_pid]))
                rule_title = rule.title if has_cjk else rule.title_en
            else:
                rule_title = rule_id

        legal_basis = str(item.get("legal_basis") or "").strip()
        if not legal_basis and rule is not None:
            legal_basis = rule.legal_basis

        fallback_clause = str(item.get("fallback_clause") or "").strip()
        if not fallback_clause and rule is not None:
            has_cjk = bool(re.search(r"[\u4e00-\u9fff]", para_map[resolved_pid]))
            fallback_clause = rule.fallback_redline_zh if has_cjk else rule.fallback_redline_en

        normalized.append(
            RedlineFinding(
                finding_id=f"F{len(normalized) + 1:03d}",
                rule_id=rule_id,
                rule_title=rule_title,
                risk_level=risk_level,
                stance=stance,
                action=action,
                para_id=resolved_pid,
                quote=quote,
                replacement=str(replacement) if replacement is not None else None,
                comment_summary=str(item.get("comment_summary") or "").strip(),
                legal_basis=legal_basis,
                fallback_clause=fallback_clause,
                confidence=float(item.get("confidence", 0.9)),
            )
        )

    return normalized, unresolved


class LLMPlaybookReviewer:
    """Real LLM semantic reviewer using Playbook rules, surgical redlining, and Anchor Guard."""

    def __init__(
        self,
        provider: Literal["openai", "gemini"] = "openai",
        model: str = "gpt-4o-mini",
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: int = 120,
        max_repair_rounds: int = 1,
    ) -> None:
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout
        self.max_repair_rounds = max_repair_rounds

    def _resolve_credentials(self) -> tuple[str, str]:
        if self.provider == "openai":
            key = self.api_key or os.environ.get("OPENAI_API_KEY", "")
            if not key:
                raise ValueError("Missing OPENAI_API_KEY (pass --api-key or set env OPENAI_API_KEY)")
            base = (
                self.base_url
                or os.environ.get("OPENAI_BASE_URL")
                or "https://api.openai.com/v1"
            )
            return key, base
        key = self.api_key or os.environ.get("GEMINI_API_KEY", "")
        if not key:
            raise ValueError("Missing GEMINI_API_KEY (pass --api-key or set env GEMINI_API_KEY)")
        return key, ""

    def _call_model(self, prompt: str) -> str:
        key, base = self._resolve_credentials()
        if self.provider == "openai":
            url = base.rstrip("/") + "/chat/completions"
            body = json.dumps(
                {
                    "model": self.model,
                    "temperature": 0.0,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are a senior transaction counsel. Return ONLY strict JSON matching "
                                "{\"findings\": [...]}. Never fabricate quotes or legal citations."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={key}"
        )
        body = json.dumps(
            {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.0,
                    "responseMimeType": "application/json",
                },
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"]

    def _build_prompt(self, packet: dict) -> str:
        schema_hint = {
            "findings": [
                {
                    "rule_id": "TS-04",
                    "risk_level": "CRITICAL",
                    "action": "replace",
                    "para_id": "P012",
                    "quote": "exact verbatim substring (or `context [[target slice]] context`)",
                    "replacement": "surgical replacement preserving defined terms and section numbers",
                    "comment_summary": "concise legal rationale in contract language",
                    "legal_basis": "applicable statute or HKEX rule",
                    "fallback_clause": "fallback negotiation position",
                }
            ]
        }
        return (
            "Review the following contract packet strictly under `stance` and `active_rules`.\n"
            "Rules:\n"
            "1. Read ALL paragraphs including Definitions, cross-references, and Tables before deciding.\n"
            "2. Do NOT flag compliant safe-harbor clauses.\n"
            "3. SURGICAL REDLINES ONLY: `quote` must target the specific defective phrase/sub-clause "
            "(NOT the entire paragraph unless the whole short clause is defective). Use `[[target]]` for "
            "disambiguation or `[[]]` for insertion-only edits.\n"
            "4. `quote` MUST be an exact character-for-character substring of the target paragraph's `text`.\n"
            "5. Output STRICT JSON matching:\n"
            + json.dumps(schema_hint, ensure_ascii=False, indent=2)
            + "\n\nCONTRACT REVIEW PACKET:\n"
            + json.dumps(packet, ensure_ascii=False, indent=2)
        )

    def _build_repair_prompt(
        self, unresolved: list[dict], doc: DocumentStructure
    ) -> str:
        para_lookup = {p.para_id: p.text for p in doc.paragraphs}
        items = []
        for u in unresolved:
            pid = u.get("para_id")
            items.append(
                {
                    "rule_id": u["rule_id"],
                    "attempted_para_id": pid,
                    "attempted_quote": u["quote"],
                    "candidate_paragraph_text": para_lookup.get(pid, "") if pid else "",
                    "reason": u["reason"],
                }
            )
        return (
            "Some quotes in your previous JSON did not match verbatim in the OOXML document.\n"
            "Fix ONLY those items by returning STRICT JSON {\"findings\": [...]} with exact verbatim "
            "`quote` substrings and valid `para_id`s from the document.\n\n"
            + json.dumps(items, ensure_ascii=False, indent=2)
        )

    def review(
        self,
        doc: DocumentStructure,
        playbook: Playbook,
        stance: str,
        author: str | None = None,
        initials: str = "AI",
    ) -> ReviewPlan:
        packet = build_agent_review_packet(doc, playbook, stance, include_prescreen=True)
        raw_reply = self._call_model(self._build_prompt(packet))
        parsed = extract_json_object(raw_reply)
        raw_findings = parsed.get("findings") or []

        valid_findings, unresolved = normalize_and_guard_findings(
            raw_findings, doc, playbook, stance
        )

        if unresolved and self.max_repair_rounds > 0:
            repair_reply = self._call_model(self._build_repair_prompt(unresolved, doc))
            repair_parsed = extract_json_object(repair_reply)
            repaired_list = repair_parsed.get("findings") or []
            fixed, _ = normalize_and_guard_findings(repaired_list, doc, playbook, stance)
            for idx, item in enumerate(fixed, start=len(valid_findings) + 1):
                item.finding_id = f"F{idx:03d}"
                valid_findings.append(item)

        return ReviewPlan(
            contract_path=doc.source_path,
            playbook_id=playbook.playbook_id,
            stance=stance,
            author=author or f"{self.provider}:{self.model}",
            initials=initials,
            generated_at=_utc_now_iso(),
            findings=valid_findings,
        )
