"""Tests for OOXML paragraph indexing, cross-run splitting, and quote anchoring."""

from __future__ import annotations

import zipfile
from pathlib import Path

import docx
from lxml import etree

from deal_redline.core.anchor import (
    W_NS,
    build_char_stream,
    find_matches_in_paragraph,
    iter_all_paragraphs,
    parse_bracket_quote,
    split_runs_for_span,
)
from deal_redline.docx_engine.reader import extract_document_structure


def _load_doc_root(path: Path) -> etree._Element:
    with zipfile.ZipFile(path, "r") as zf:
        return etree.fromstring(zf.read("word/document.xml"))


def test_cross_run_splitting_preserves_formatting(tmp_path: Path) -> None:
    p_file = tmp_path / "runs.docx"
    doc = docx.Document()
    para = doc.add_paragraph()
    r1 = para.add_run("The Investor shall ")
    r2 = para.add_run("terminate upon Listing")
    r2.bold = True
    r3 = para.add_run(" without exception.")
    r3.italic = True
    doc.save(str(p_file))

    root = _load_doc_root(p_file)
    all_p = iter_all_paragraphs(root)
    assert len(all_p) == 1
    _, p_elem, _ = all_p[0]

    # Span crosses end of r1 ("shall "), all of r2, and start of r3 (" without")
    matches = find_matches_in_paragraph(p_elem, "shall terminate upon Listing without")
    assert len(matches) == 1
    m = matches[0]
    matched_runs, insert_pos, _ = split_runs_for_span(p_elem, m.start_idx, m.end_idx)
    assert len(matched_runs) == 3
    # Middle matched run keeps <w:b/>, last matched run keeps <w:i/>
    assert matched_runs[1].find(f".//{{{W_NS}}}b") is not None
    assert matched_runs[2].find(f".//{{{W_NS}}}i") is not None
    assert insert_pos >= 0

    full_after, _ = build_char_stream(p_elem)
    assert full_after == "The Investor shall terminate upon Listing without exception."


def test_smart_quotes_bilingual_and_table_anchoring(tmp_path: Path) -> None:
    p_file = tmp_path / "table_bilingual.docx"
    doc = docx.Document()
    doc.add_heading("第一条 商业条款", level=1)
    doc.add_paragraph("“甲方”有权按—协议约定执行\u00a0条款。")
    tbl = doc.add_table(rows=2, cols=2)
    tbl.rows[0].cells[0].text = "Term"
    tbl.rows[0].cells[1].text = "Details"
    tbl.rows[1].cells[0].text = "Liquidation Preference"
    tbl.rows[1].cells[1].text = "Holders receive ‘2x’ participating preference."
    doc.save(str(p_file))

    ds = extract_document_structure(p_file)
    table_paras = [p for p in ds.paragraphs if p.location == "table"]
    assert len(table_paras) == 4
    last_cell = table_paras[-1]
    assert last_cell.para_id == "T01-R02-C02-P01"
    assert "Liquidation Preference" in last_cell.heading_context

    root = _load_doc_root(p_file)
    p_map = {pid: elem for pid, elem, _ in iter_all_paragraphs(root)}
    # ASCII quotes/dashes/spaces match smart quotes/em-dash/NBSP
    zh_hits = find_matches_in_paragraph(p_map["P002"], '"甲方"有权按-协议约定执行 条款。')
    assert len(zh_hits) == 1
    en_hits = find_matches_in_paragraph(p_map["T01-R02-C02-P01"], "'2x' participating")
    assert len(en_hits) == 1


def test_bracket_disambiguation_and_zero_width_insert(tmp_path: Path) -> None:
    full, s, e = parse_bracket_quote("with our [[leading]] partners")
    assert full == "with our leading partners"
    assert full[s:e] == "leading"

    full2, s2, e2 = parse_bracket_quote("the [[]]Company")
    assert full2 == "the Company"
    assert s2 == e2 == 4

    p_file = tmp_path / "ambig.docx"
    doc = docx.Document()
    doc.add_paragraph("Company fees and Company liability apply to Company.")
    doc.save(str(p_file))

    root = _load_doc_root(p_file)
    _, p_elem, _ = iter_all_paragraphs(root)[0]
    assert len(find_matches_in_paragraph(p_elem, "Company")) == 3
    disambig = find_matches_in_paragraph(p_elem, "and [[Company]] liability")
    assert len(disambig) == 1
    assert disambig[0].matched_text == "Company"

    ins_hits = find_matches_in_paragraph(p_elem, "Company [[]]liability")
    assert len(ins_hits) == 1
    assert ins_hits[0].start_idx == ins_hits[0].end_idx
    matched_runs, insert_pos, _ = split_runs_for_span(
        p_elem, ins_hits[0].start_idx, ins_hits[0].end_idx
    )
    assert matched_runs == []
    assert insert_pos > 0
