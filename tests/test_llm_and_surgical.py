"""Tests for LLMPlaybookReviewer, surgical edit metrics, same-paragraph multi-edits, and CLI."""

from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch

import docx

from deal_redline.cli import main as cli_main
from deal_redline.core.models import RedlineFinding, ReviewPlan
from deal_redline.core.playbook import default_playbooks_dir, load_playbook
from deal_redline.docx_engine.reader import extract_document_structure
from deal_redline.docx_engine.redliner import apply_review_plan
from deal_redline.review.engine import build_agent_review_packet
from deal_redline.review.llm_reviewer import LLMPlaybookReviewer, extract_json_object
from deal_redline.review.metrics import compute_surgical_metrics


class _FakeHTTPResponse:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def _make_sample_docx(path: Path) -> Path:
    doc = docx.Document()
    doc.add_heading("3. Exit & Governance", level=2)
    doc.add_paragraph(
        "3.1 If a Qualified IPO has not closed within 36 months, Investors may require redemption at "
        "twelve percent (12%) per annum compounded semi-annually, and each Key Holder guarantees "
        "any deficiency out of all personal and household assets."
    )
    doc.save(str(path))
    return path


def test_extract_json_object_with_code_fence() -> None:
    raw = 'Here is the plan:\n```json\n{"findings": [{"rule_id": "TS-03"}]}\n```'
    parsed = extract_json_object(raw)
    assert parsed["findings"][0]["rule_id"] == "TS-03"


def test_llm_reviewer_mocked_openai_and_anchor_autocorrect(tmp_path: Path) -> None:
    docx_path = _make_sample_docx(tmp_path / "sample.docx")
    struct = extract_document_structure(docx_path)
    pb = load_playbook("pe_vc_ts_sha", playbooks_dir=default_playbooks_dir())

    # Deliberately give wrong para_id ("P999") to verify deterministic Anchor Guard auto-corrects it to P002
    fake_llm_reply = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "findings": [
                                {
                                    "rule_id": "TS-03",
                                    "risk_level": "CRITICAL",
                                    "action": "replace",
                                    "para_id": "P999",
                                    "quote": "twelve percent (12%) per annum compounded semi-annually",
                                    "replacement": "eight percent (8%) simple interest per annum",
                                    "comment_summary": "Reduce compounding 12% rate to 8% simple interest.",
                                }
                            ]
                        }
                    )
                }
            }
        ]
    }

    with patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(fake_llm_reply)):
        reviewer = LLMPlaybookReviewer(provider="openai", model="gpt-4o-mini", api_key="test-key")
        plan = reviewer.review(struct, pb, "company")

    assert len(plan.findings) == 1
    assert plan.findings[0].para_id == "P002"
    assert plan.findings[0].legal_basis != ""  # auto-populated from playbook


def test_surgical_metrics_and_same_paragraph_two_edits(tmp_path: Path) -> None:
    docx_path = _make_sample_docx(tmp_path / "two_edits.docx")
    struct = extract_document_structure(docx_path)

    surgical_plan = ReviewPlan(
        contract_path=str(docx_path),
        playbook_id="pe_vc_ts_sha",
        stance="company",
        generated_at="2026-12-07T00:00:00Z",
        findings=[
            RedlineFinding(
                finding_id="F001",
                rule_id="TS-03",
                rule_title="Redemption Rate",
                risk_level="CRITICAL",
                stance="company",
                action="replace",
                para_id="P002",
                quote="twelve percent (12%) per annum compounded semi-annually",
                replacement="eight percent (8%) simple interest per annum",
                comment_summary="Cap interest at 8% simple.",
                legal_basis="Market practice",
                fallback_clause="8% simple",
            ),
            RedlineFinding(
                finding_id="F002",
                rule_id="TS-03",
                rule_title="Founder Liability",
                risk_level="CRITICAL",
                stance="company",
                action="replace",
                para_id="P002",
                quote="out of all personal and household assets.",
                replacement="strictly capped at equity holdings.",
                comment_summary="Limit to equity holdings.",
                legal_basis="Nine Minutes",
                fallback_clause="Equity cap",
            ),
        ],
    )

    metrics = compute_surgical_metrics(struct, surgical_plan)
    assert metrics["surgical_edit_rate"] == 1.0
    assert metrics["whole_para_overrides"] == []

    out_docx = tmp_path / "two_edits_redlined.docx"
    res = apply_review_plan(docx_path, surgical_plan, output_path=out_docx, dry_run=False)
    assert res.verification is not None
    assert res.verification.passed is True
    assert res.verification.verified_deletions == 2
    assert res.verification.verified_insertions == 2
    assert res.verification.verified_comments == 2
    assert res.verification.invalid_del_text_nodes == 0


def test_cli_packet_and_validate_plan(tmp_path: Path, capsys) -> None:
    docx_path = _make_sample_docx(tmp_path / "cli_test.docx")
    packet_path = tmp_path / "packet.json"
    rc = cli_main(
        [
            "review",
            str(docx_path),
            "-p",
            "pe_vc_ts_sha",
            "-s",
            "company",
            "--mode",
            "packet",
            "--out",
            str(packet_path),
        ]
    )
    assert rc == 0
    pkt = json.loads(packet_path.read_text(encoding="utf-8"))
    assert pkt["protocol"]["mode"] == "surgical_semantic_review"
    assert len(pkt["active_rules"]) > 0
    capsys.readouterr()  # clear stdout from previous CLI call

    plan_path = tmp_path / "plan.json"
    plan_path.write_text(
        json.dumps(
            {
                "contract_path": str(docx_path),
                "playbook_id": "pe_vc_ts_sha",
                "stance": "company",
                "generated_at": "2026-12-07T00:00:00Z",
                "findings": [
                    {
                        "finding_id": "F001",
                        "rule_id": "TS-03",
                        "rule_title": "Redemption Rate",
                        "risk_level": "CRITICAL",
                        "stance": "company",
                        "action": "replace",
                        "para_id": "P002",
                        "quote": "twelve percent (12%) per annum compounded semi-annually",
                        "replacement": "eight percent (8%) simple interest per annum",
                        "comment_summary": "Cap interest.",
                        "legal_basis": "Market",
                        "fallback_clause": "8% simple",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    rc2 = cli_main(["validate-plan", str(docx_path), "--plan", str(plan_path)])
    assert rc2 == 0
    out_json = json.loads(capsys.readouterr().out)
    assert out_json["anchor_resolved"] == 1
    assert out_json["anchor_unresolved"] == 0
    assert out_json["surgical_edit_rate"] == 1.0
