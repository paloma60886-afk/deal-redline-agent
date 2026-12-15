"""Pydantic v2 data models for Playbooks, Document Structure, Redline Plans, and Verification."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
ActionType = Literal["replace", "delete", "insert", "comment_only"]


class PlaybookRule(BaseModel):
    rule_id: str
    title: str
    title_en: str
    category: str
    applies_to_stances: list[str]
    risk_level_by_stance: dict[str, RiskLevel]
    legal_basis: str
    description: str
    walk_away_redline: str
    primary_revision_guidance: str
    fallback_guidance: str
    suggested_redline_zh: str
    suggested_redline_en: str
    fallback_redline_zh: str
    fallback_redline_en: str
    trigger_patterns: list[str] = Field(min_length=1)
    safe_patterns: list[str] = Field(default_factory=list)
    requires_any_context: list[str] = Field(default_factory=list)
    default_action: ActionType = "replace"


class Playbook(BaseModel):
    playbook_id: str
    name: str
    name_en: str
    version: str
    jurisdiction: str
    languages: list[str]
    supported_stances: list[str]
    rules: list[PlaybookRule] = Field(min_length=1)


class RedlineFinding(BaseModel):
    finding_id: str
    rule_id: str
    rule_title: str
    risk_level: RiskLevel
    stance: str
    action: ActionType
    para_id: str | None = None
    quote: str
    replacement: str | None = None
    comment_summary: str
    legal_basis: str
    fallback_clause: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class ReviewPlan(BaseModel):
    contract_path: str
    playbook_id: str
    stance: str
    author: str = "Legal Review"
    initials: str = "LR"
    generated_at: str
    findings: list[RedlineFinding] = Field(default_factory=list)


class ParagraphInfo(BaseModel):
    para_id: str
    location: Literal["body", "table"]
    table_index: int | None = None
    row_index: int | None = None
    col_index: int | None = None
    style: str = ""
    text: str
    heading_context: str = ""


class DocumentStructure(BaseModel):
    source_path: str
    paragraph_count: int
    table_count: int
    paragraphs: list[ParagraphInfo]


class VerificationReport(BaseModel):
    output_path: str
    backup_path: str | None = None
    passed: bool
    expected_revisions: int
    verified_deletions: int
    verified_insertions: int
    verified_comments: int
    original_paragraph_count: int
    output_paragraph_count: int
    invalid_del_text_nodes: int
    content_types_ok: bool
    rels_ok: bool
    errors: list[str] = Field(default_factory=list)
