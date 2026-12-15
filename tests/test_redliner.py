"""Tests for native Word OOXML Track Changes, Comments, backups, and read-back verification."""

from __future__ import annotations

import zipfile
from pathlib import Path

import docx
import pytest
from lxml import etree

from deal_redline.core.anchor import W_NS
from deal_redline.core.io_guard import WriteVerificationError, verify_redlined_docx
from deal_redline.core.models import RedlineFinding, ReviewPlan
from deal_redline.docx_engine.redliner import apply_review_plan


def _sample_contract(path: Path) -> None:
    doc = docx.Document()
    p1 = doc.add_paragraph()
    r1 = p1.add_run("Vendor cap is 1 month fee and Vendor may use Customer Data to train AI models.")
    r1.bold = True

    p2 = doc.add_paragraph("Notice shall be given within a reasonable time after any breach.")
    p3 = doc.add_paragraph("The Company shall redeem shares.")

    tbl = doc.add_table(rows=2, cols=2)
    tbl.rows[0].cells[0].text = "Clause"
    tbl.rows[0].cells[1].text = "Text"
    tbl.rows[1].cells[0].text = "HKEX"
    tbl.rows[1].cells[1].text = "Divestment rights terminate upon Listing."
    doc.save(str(path))


def _make_finding(
    fid: str,
    action: str,
    para_id: str | None,
    quote: str,
    replacement: str | None = None,
) -> RedlineFinding:
    return RedlineFinding(
        finding_id=fid,
        rule_id="TEST-01",
        rule_title="Test Rule",
        risk_level="HIGH",
        stance="customer",
        action=action,  # type: ignore[arg-type]
        para_id=para_id,
        quote=quote,
        replacement=replacement,
        comment_summary="Test comment explanation",
        legal_basis="PRC Law / HKEX Guide",
        fallback_clause="Fallback language",
    )


def test_dry_run_makes_no_disk_changes(tmp_path: Path) -> None:
    src = tmp_path / "contract.docx"
    _sample_contract(src)
    plan = ReviewPlan(
        contract_path=str(src),
        playbook_id="commercial_saas_dpa",
        stance="customer",
        generated_at="2026-12-06T00:00:00Z",
        findings=[
            _make_finding("F001", "replace", "P001", "1 month fee", "12 months fees"),
        ],
    )
    res = apply_review_plan(src, plan, dry_run=True)
    assert res.dry_run is True
    assert res.applied is False
    assert res.resolved_count == 1
    assert not (tmp_path / "contract - Redlined.docx").exists()


def test_all_four_actions_multi_edit_overlap_and_table(tmp_path: Path) -> None:
    src = tmp_path / "multi.docx"
    _sample_contract(src)

    plan = ReviewPlan(
        contract_path=str(src),
        playbook_id="commercial_saas_dpa",
        stance="customer",
        generated_at="2026-12-06T00:00:00Z",
        findings=[
            # Two non-overlapping edits inside the same bold paragraph P001
            _make_finding("F001", "replace", "P001", "1 month fee", "12 months fees"),
            _make_finding("F002", "delete", "P001", " and Vendor may use Customer Data to train AI models"),
            # Overlapping secondary finding on P001 -> degrades cleanly to comment_only
            _make_finding("F003", "replace", "P001", "Vendor cap is 1 month fee", "Other"),
            # Zero-width insertion in P003
            _make_finding("F004", "insert", "P003", "shall [[]]redeem", "promptly "),
            # Comment-only on P002
            _make_finding("F005", "comment_only", "P002", "reasonable time"),
            # Replace inside table cell T01-R02-C02-P01
            _make_finding(
                "F006",
                "replace",
                "T01-R02-C02-P01",
                "terminate upon Listing",
                "automatically terminate on or prior to A1 Filing",
            ),
        ],
    )
    out = tmp_path / "out_redlined.docx"
    res = apply_review_plan(src, plan, output_path=out, dry_run=False, write_risk_matrix=True)
    assert res.applied is True
    assert res.verification is not None
    assert res.verification.passed is True
    assert res.verification.invalid_del_text_nodes == 0
    assert res.verification.verified_deletions == 3  # F001, F002, F006
    assert res.verification.verified_insertions == 3  # F001, F004, F006
    assert res.verification.verified_comments == 6
    assert res.verification.content_types_ok is True
    assert res.verification.rels_ok is True
    assert Path(res.risk_matrix_path or "").is_file()

    # Check preserved bold formatting on <w:ins> run in P001
    with zipfile.ZipFile(out, "r") as zf:
        doc_root = etree.fromstring(zf.read("word/document.xml"))
        first_ins = doc_root.find(f".//{{{W_NS}}}ins")
        assert first_ins is not None
        assert first_ins.find(f".//{{{W_NS}}}b") is not None


def test_in_place_creates_backup_and_io_guard_catches_illegal_wt(tmp_path: Path) -> None:
    src = tmp_path / "inplace.docx"
    _sample_contract(src)
    plan = ReviewPlan(
        contract_path=str(src),
        playbook_id="commercial_saas_dpa",
        stance="customer",
        generated_at="2026-12-06T00:00:00Z",
        findings=[_make_finding("F001", "replace", "P002", "reasonable time", "24 hours")],
    )
    res = apply_review_plan(src, plan, dry_run=False, in_place=True)
    assert res.backup_path is not None
    assert Path(res.backup_path).is_file()
    assert res.verification is not None and res.verification.passed is True

    # Now intentionally corrupt <w:delText> back to illegal <w:t> inside <w:del>
    corrupted = tmp_path / "corrupted.docx"
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(corrupted, "w") as zout:
        for name in zin.namelist():
            data = zin.read(name)
            if name == "word/document.xml":
                root = etree.fromstring(data)
                for dt in root.findall(f".//{{{W_NS}}}delText"):
                    dt.tag = f"{{{W_NS}}}t"
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8")
            zout.writestr(name, data)

    rep = verify_redlined_docx(
        corrupted,
        original_para_count=res.verification.original_paragraph_count,
        expected_comment_ids=[1],
        expected_del_count=1,
        expected_ins_count=1,
    )
    assert rep.passed is False
    assert rep.invalid_del_text_nodes >= 1
    assert any("illegal <w:t>" in e for e in rep.errors)

    # Confirm WriteVerificationError semantics when invalid
    with pytest.raises(WriteVerificationError):
        if not rep.passed:
            raise WriteVerificationError("; ".join(rep.errors))


def test_hyperlink_anchor_error_falls_back_to_comment_and_short_zh_clause(tmp_path: Path) -> None:
    from deal_redline.core.anchor import W_NS
    from deal_redline.core.playbook import load_playbook
    from deal_redline.docx_engine.reader import extract_document_structure
    from deal_redline.review.engine import DeterministicPlaybookReviewer

    # 1. Hyperlink non-direct run triggers AnchorError during split_runs_for_span,
    #    which must gracefully degrade to paragraph-level comment_only instead of dropping.
    hl_doc = tmp_path / "hyperlink.docx"
    doc = docx.Document()
    p = doc.add_paragraph("Vendor ")
    hl = etree.SubElement(p._p, f"{{{W_NS}}}hyperlink")
    r = etree.SubElement(hl, f"{{{W_NS}}}r")
    t = etree.SubElement(r, f"{{{W_NS}}}t")
    t.text = "cap is 1 month fee"
    doc.save(str(hl_doc))

    plan = ReviewPlan(
        contract_path=str(hl_doc),
        playbook_id="commercial_saas_dpa",
        stance="customer",
        generated_at="2026-12-07T00:00:00Z",
        findings=[_make_finding("F001", "replace", "P001", "cap is 1 month fee", "12 months fees")],
    )
    out = tmp_path / "hl_redlined.docx"
    res = apply_review_plan(hl_doc, plan, output_path=out, dry_run=False)
    assert res.applied is True
    assert res.verification is not None and res.verification.passed is True
    assert res.verification.verified_comments == 1
    assert res.previews[0].status == "degraded_comment_only"

    # 2. Short Chinese substantive clause (>= 8 chars) is NOT skipped by _is_heading_or_label
    zh_doc = tmp_path / "short_zh.docx"
    doc2 = docx.Document()
    doc2.add_paragraph("卖方陈述永久有效且承担无限连带赔偿。")
    doc2.save(str(zh_doc))
    struct = extract_document_structure(zh_doc)
    pb = load_playbook("cn_ma_spa")
    zh_plan = DeterministicPlaybookReviewer().review(struct, pb, "seller")
    assert any(f.rule_id == "MA-09" for f in zh_plan.findings)


def test_shipped_samples_ooxml_integrity() -> None:
    samples_dir = Path(__file__).resolve().parents[1] / "evals" / "samples"
    expected = [
        "demo_series_b_ts_redlined.docx",
        "demo_saas_dpa_redlined.docx",
        "demo_cn_ma_spa_redlined.docx",
    ]
    for name in expected:
        p = samples_dir / name
        assert p.is_file(), f"Missing sample {p}"
        with zipfile.ZipFile(p, "r") as zf:
            assert zf.testzip() is None
            doc_root = etree.fromstring(zf.read("word/document.xml"))
            for del_el in doc_root.findall(f".//{{{W_NS}}}del"):
                assert del_el.findall(f".//{{{W_NS}}}t") == []
        loaded = docx.Document(str(p))
        assert len(loaded.paragraphs) > 0
