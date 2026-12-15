"""Native Word OOXML Track Changes (<w:del>/<w:ins>) & Comments (<w:comment>) writer."""

from __future__ import annotations

import copy
import datetime
import io
import re
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree

from ..core.anchor import (
    CT_NS,
    PKG_REL_NS,
    R_NS,
    W_NS,
    XML_SPACE,
    AnchorError,
    SpanMatch,
    build_char_stream,
    find_matches_in_paragraph,
    iter_all_paragraphs,
    split_runs_for_span,
)
from ..core.io_guard import (
    WriteVerificationError,
    atomic_write_bytes,
    create_backup,
    verify_redlined_docx,
)
from ..core.models import RedlineFinding, ReviewPlan, VerificationReport

_COMMENTS_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"
)
_COMMENTS_REL_TYPE = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
)


@dataclass
class PreviewItem:
    finding_id: str
    rule_id: str
    risk_level: str
    action: str
    para_id: str
    matched_text: str
    replacement: str | None
    status: str  # "resolved" | "degraded_comment_only" | "unresolved" | "ambiguous"
    note: str = ""


@dataclass
class RedlineApplyResult:
    source_path: str
    output_path: str | None
    risk_matrix_path: str | None
    backup_path: str | None
    dry_run: bool
    applied: bool
    resolved_count: int
    unresolved_count: int
    previews: list[PreviewItem] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    verification: VerificationReport | None = None


def _wtag(local: str) -> str:
    return f"{{{W_NS}}}{local}"


def _utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _max_existing_wid(*roots: etree._Element | None) -> int:
    max_id = 0
    w_id_attr = _wtag("id")
    for root in roots:
        if root is None:
            continue
        for elem in root.iter():
            val = elem.get(w_id_attr)
            if val and val.isdigit():
                max_id = max(max_id, int(val))
    return max_id


def _ensure_comments_root(zip_entries: dict[str, bytes]) -> etree._Element:
    if "word/comments.xml" in zip_entries:
        parser = etree.XMLParser(remove_blank_text=False)
        return etree.fromstring(zip_entries["word/comments.xml"], parser=parser)
    nsmap = {"w": W_NS, "r": R_NS}
    return etree.Element(_wtag("comments"), nsmap=nsmap)


def _ensure_content_types(ct_bytes: bytes) -> bytes:
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(ct_bytes, parser=parser)
    overrides = root.findall(f"{{{CT_NS}}}Override")
    if not any(ov.get("PartName") == "/word/comments.xml" for ov in overrides):
        ov = etree.SubElement(root, f"{{{CT_NS}}}Override")
        ov.set("PartName", "/word/comments.xml")
        ov.set("ContentType", _COMMENTS_CONTENT_TYPE)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def _ensure_document_rels(rels_bytes: bytes) -> bytes:
    parser = etree.XMLParser(remove_blank_text=False)
    root = etree.fromstring(rels_bytes, parser=parser)
    rels = root.findall(f"{{{PKG_REL_NS}}}Relationship")
    if not any(
        r.get("Type") == _COMMENTS_REL_TYPE and r.get("Target", "").endswith("comments.xml")
        for r in rels
    ):
        max_rid = 0
        for rel in rels:
            rid = rel.get("Id", "")
            m = re.match(r"^rId(\d+)$", rid)
            if m:
                max_rid = max(max_rid, int(m.group(1)))
        new_rel = etree.SubElement(root, f"{{{PKG_REL_NS}}}Relationship")
        new_rel.set("Id", f"rId{max_rid + 1}")
        new_rel.set("Type", _COMMENTS_REL_TYPE)
        new_rel.set("Target", "comments.xml")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def _convert_runs_to_del_runs(runs: list[etree._Element]) -> list[etree._Element]:
    del_runs: list[etree._Element] = []
    for run in runs:
        for node in list(run):
            if node.tag == _wtag("t"):
                node.tag = _wtag("delText")
                node.set(XML_SPACE, "preserve")
        del_runs.append(run)
    return del_runs


def _make_comment_ref_run(cid: int) -> etree._Element:
    run = etree.Element(_wtag("r"))
    rpr = etree.SubElement(run, _wtag("rPr"))
    rstyle = etree.SubElement(rpr, _wtag("rStyle"))
    rstyle.set(_wtag("val"), "CommentReference")
    cref = etree.SubElement(run, _wtag("commentReference"))
    cref.set(_wtag("id"), str(cid))
    return run


def _append_comment_xml(
    comments_root: etree._Element,
    cid: int,
    author: str,
    initials: str,
    date_iso: str,
    finding: RedlineFinding,
) -> None:
    c_elem = etree.SubElement(comments_root, _wtag("comment"))
    c_elem.set(_wtag("id"), str(cid))
    c_elem.set(_wtag("author"), author)
    c_elem.set(_wtag("date"), date_iso)
    c_elem.set(_wtag("initials"), initials)

    lines = [
        (f"[{finding.risk_level} | {finding.rule_id}] {finding.rule_title}", True),
        (f"Stance / 立场: {finding.stance}", False),
        (f"Legal Basis / 依据: {finding.legal_basis}", False),
        (f"Review Comment / 审阅意见: {finding.comment_summary}", False),
        (f"Fallback / 退让底线: {finding.fallback_clause}", False),
    ]
    for line_text, bold in lines:
        p = etree.SubElement(c_elem, _wtag("p"))
        r = etree.SubElement(p, _wtag("r"))
        if bold:
            rpr = etree.SubElement(r, _wtag("rPr"))
            etree.SubElement(rpr, _wtag("b"))
        t = etree.SubElement(r, _wtag("t"))
        t.set(XML_SPACE, "preserve")
        t.text = line_text


def render_risk_matrix_md(
    docx_path: Path,
    output_path: Path,
    plan: ReviewPlan,
    previews: list[PreviewItem],
) -> str:
    severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    counts = defaultdict(int)
    for f in plan.findings:
        counts[f.risk_level] += 1

    preview_by_id = {p.finding_id: p for p in previews}
    sorted_findings = sorted(
        plan.findings,
        key=lambda f: (severity_order.get(f.risk_level, 99), f.finding_id),
    )

    lines = [
        f"# Contract Review Risk Matrix / 合同审阅风险清单",
        "",
        f"- **Source Document / 源文档**: `{docx_path.name}`",
        f"- **Redlined Deliverable / 修订稿**: `{output_path.name}`",
        f"- **Playbook**: `{plan.playbook_id}` | **Stance / 立场**: `{plan.stance}`",
        f"- **Generated At**: `{plan.generated_at}`",
        f"- **Summary**: CRITICAL={counts['CRITICAL']} | HIGH={counts['HIGH']} | MEDIUM={counts['MEDIUM']} | LOW={counts['LOW']} (Total={len(plan.findings)})",
        "",
        "| ID | Severity | Rule | Para | Action | Anchor Status | Legal Basis |",
        "|---|---|---|---|---|---|---|",
    ]
    for f in sorted_findings:
        pv = preview_by_id.get(f.finding_id)
        status = pv.status if pv else "-"
        pid = pv.para_id if pv else (f.para_id or "-")
        lines.append(
            f"| {f.finding_id} | {f.risk_level} | {f.rule_id} {f.rule_title} | {pid} | {f.action} | {status} | {f.legal_basis} |"
        )

    lines.append("")
    lines.append("## Detailed Clause Revisions / 逐条修订与谈判策略")
    lines.append("")
    for f in sorted_findings:
        pv = preview_by_id.get(f.finding_id)
        pid = pv.para_id if pv else (f.para_id or "-")
        lines.extend(
            [
                f"### {f.finding_id} · [{f.risk_level}] {f.rule_id} {f.rule_title} (`{pid}`)",
                f"- **Legal Basis / 法律与监管依据**: {f.legal_basis}",
                f"- **Review Comment / 风险说明**: {f.comment_summary}",
                f"- **Verbatim Anchor / 原文摘录**: `{f.quote}`",
                f"- **Primary Revision / 建议修订**: {f.replacement or '(Comment only)'}",
                f"- **Fallback Position / 退让底线**: {f.fallback_clause}",
                "",
            ]
        )
    return "\n".join(lines)


_render_risk_matrix_md = render_risk_matrix_md


def _resolve_finding(
    finding: RedlineFinding,
    para_map: dict[str, etree._Element],
    para_order: list[tuple[str, etree._Element]],
) -> tuple[str | None, etree._Element | None, SpanMatch | None, str, str]:
    """Resolve a finding to a unique (para_id, p_elem, SpanMatch)."""
    if finding.para_id:
        p_elem = para_map.get(finding.para_id)
        if p_elem is None:
            return None, None, None, "unresolved", f"para_id '{finding.para_id}' not found"
        matches = find_matches_in_paragraph(p_elem, finding.quote)
        if not matches:
            return finding.para_id, p_elem, None, "unresolved", f"quote not found in {finding.para_id}"
        if len(matches) > 1:
            return (
                finding.para_id,
                p_elem,
                None,
                "ambiguous",
                f"quote matched {len(matches)} times in {finding.para_id}; use [[...]] to disambiguate",
            )
        return finding.para_id, p_elem, matches[0], "resolved", ""

    hits: list[tuple[str, etree._Element, SpanMatch]] = []
    for pid, p_elem in para_order:
        for m in find_matches_in_paragraph(p_elem, finding.quote):
            hits.append((pid, p_elem, m))

    if not hits:
        return None, None, None, "unresolved", "quote not found anywhere in document"
    if len(hits) > 1:
        hit_pids = ", ".join(h[0] for h in hits[:5])
        return (
            None,
            None,
            None,
            "ambiguous",
            f"quote matched {len(hits)} times across document ({hit_pids}); specify para_id or more context",
        )
    pid, p_elem, match = hits[0]
    return pid, p_elem, match, "resolved", ""


def apply_review_plan(
    docx_path: Path,
    plan: ReviewPlan,
    output_path: Path | None = None,
    dry_run: bool = True,
    in_place: bool = False,
    write_risk_matrix: bool = True,
) -> RedlineApplyResult:
    """Resolve and optionally write native Word Track Changes + Comments to a .docx file."""
    src_path = Path(docx_path)
    if not src_path.is_file():
        raise FileNotFoundError(f"DOCX file not found: {src_path}")

    with zipfile.ZipFile(src_path, "r") as zf:
        zip_entries = {name: zf.read(name) for name in zf.namelist()}

    if "word/document.xml" not in zip_entries:
        raise ValueError(f"Invalid .docx (missing word/document.xml): {src_path}")

    parser = etree.XMLParser(remove_blank_text=False)
    doc_root = etree.fromstring(zip_entries["word/document.xml"], parser=parser)
    comments_root = _ensure_comments_root(zip_entries)

    all_paras = iter_all_paragraphs(doc_root)
    original_para_count = len(all_paras)
    para_map = {pid: elem for pid, elem, _ in all_paras}
    para_order = [(pid, elem) for pid, elem, _ in all_paras]

    resolved_items: list[tuple[RedlineFinding, str, etree._Element, SpanMatch]] = []
    previews: list[PreviewItem] = []
    errors: list[str] = []

    for finding in plan.findings:
        pid, p_elem, match, status, note = _resolve_finding(finding, para_map, para_order)
        if status == "resolved" and pid is not None and p_elem is not None and match is not None:
            resolved_items.append((finding, pid, p_elem, match))
            previews.append(
                PreviewItem(
                    finding_id=finding.finding_id,
                    rule_id=finding.rule_id,
                    risk_level=finding.risk_level,
                    action=finding.action,
                    para_id=pid,
                    matched_text=match.matched_text,
                    replacement=finding.replacement,
                    status="resolved",
                    note=note,
                )
            )
        else:
            errors.append(f"{finding.finding_id} ({finding.rule_id}): {note}")
            previews.append(
                PreviewItem(
                    finding_id=finding.finding_id,
                    rule_id=finding.rule_id,
                    risk_level=finding.risk_level,
                    action=finding.action,
                    para_id=pid or (finding.para_id or "-"),
                    matched_text=finding.quote,
                    replacement=finding.replacement,
                    status=status,
                    note=note,
                )
            )

    if in_place:
        target_path = src_path
    elif output_path is not None:
        target_path = Path(output_path)
    else:
        target_path = src_path.parent / f"{src_path.stem} - Redlined.docx"

    if dry_run:
        return RedlineApplyResult(
            source_path=str(src_path),
            output_path=str(target_path),
            risk_matrix_path=None,
            backup_path=None,
            dry_run=True,
            applied=False,
            resolved_count=len(resolved_items),
            unresolved_count=len(plan.findings) - len(resolved_items),
            previews=previews,
            errors=errors,
            verification=None,
        )

    next_id = _max_existing_wid(doc_root, comments_root) + 1
    date_iso = _utc_now_iso()

    # Group resolved edits by paragraph and sort descending by start_idx
    by_para: dict[str, list[tuple[RedlineFinding, etree._Element, SpanMatch]]] = defaultdict(list)
    for finding, pid, p_elem, match in resolved_items:
        by_para[pid].append((finding, p_elem, match))

    expected_comment_ids: list[int] = []
    expected_del_count = 0
    expected_ins_count = 0
    preview_by_fid = {pv.finding_id: pv for pv in previews}

    for pid, items in by_para.items():
        items.sort(key=lambda x: (x[2].start_idx, x[2].end_idx), reverse=True)
        occupied_spans: list[tuple[int, int]] = []
        created_nodes: set[etree._Element] = set()

        for finding, p_elem, match in items:
            overlaps = any(
                not (match.end_idx <= o_start or match.start_idx >= o_end)
                for o_start, o_end in occupied_spans
            )
            effective_action = finding.action
            if overlaps and effective_action != "comment_only":
                effective_action = "comment_only"
                pv = preview_by_fid.get(finding.finding_id)
                if pv:
                    pv.status = "degraded_comment_only"
                    pv.note = "Overlapped another edit in same paragraph; attached as comment"

            if effective_action in ("replace", "insert") and finding.replacement is None:
                effective_action = "comment_only"

            if effective_action == "replace":
                try:
                    matched_runs, insert_pos, rpr_tmpl = split_runs_for_span(
                        p_elem, match.start_idx, match.end_idx, ignore_elems=created_nodes
                    )
                except AnchorError as exc:
                    pv = preview_by_fid.get(finding.finding_id)
                    if pv:
                        pv.status = "degraded_comment_only"
                        pv.note = f"Fallback to comment ({exc})"
                    effective_action = "comment_only"

            if effective_action == "replace":

                del_id = next_id
                ins_id = next_id + 1
                cid = next_id + 2
                next_id += 3

                del_elem = etree.Element(_wtag("del"))
                del_elem.set(_wtag("id"), str(del_id))
                del_elem.set(_wtag("author"), plan.author)
                del_elem.set(_wtag("date"), date_iso)

                for r in matched_runs:
                    p_elem.remove(r)
                for r in _convert_runs_to_del_runs(matched_runs):
                    del_elem.append(r)

                ins_elem = etree.Element(_wtag("ins"))
                ins_elem.set(_wtag("id"), str(ins_id))
                ins_elem.set(_wtag("author"), plan.author)
                ins_elem.set(_wtag("date"), date_iso)
                ins_run = etree.SubElement(ins_elem, _wtag("r"))
                if rpr_tmpl is not None:
                    ins_run.append(copy.deepcopy(rpr_tmpl))
                ins_t = etree.SubElement(ins_run, _wtag("t"))
                ins_t.set(XML_SPACE, "preserve")
                ins_t.text = finding.replacement or ""

                crs = etree.Element(_wtag("commentRangeStart"))
                crs.set(_wtag("id"), str(cid))
                cre = etree.Element(_wtag("commentRangeEnd"))
                cre.set(_wtag("id"), str(cid))
                cref_run = _make_comment_ref_run(cid)

                for offset, node in enumerate((crs, del_elem, ins_elem, cre, cref_run)):
                    p_elem.insert(insert_pos + offset, node)
                    created_nodes.add(node)

                _append_comment_xml(comments_root, cid, plan.author, plan.initials, date_iso, finding)
                expected_comment_ids.append(cid)
                expected_del_count += 1
                expected_ins_count += 1
                occupied_spans.append((match.start_idx, match.end_idx))

            elif effective_action == "delete":
                try:
                    matched_runs, insert_pos, _ = split_runs_for_span(
                        p_elem, match.start_idx, match.end_idx, ignore_elems=created_nodes
                    )
                except AnchorError as exc:
                    pv = preview_by_fid.get(finding.finding_id)
                    if pv:
                        pv.status = "degraded_comment_only"
                        pv.note = f"Fallback to comment ({exc})"
                    effective_action = "comment_only"

            if effective_action == "delete":

                del_id = next_id
                cid = next_id + 1
                next_id += 2

                del_elem = etree.Element(_wtag("del"))
                del_elem.set(_wtag("id"), str(del_id))
                del_elem.set(_wtag("author"), plan.author)
                del_elem.set(_wtag("date"), date_iso)

                for r in matched_runs:
                    p_elem.remove(r)
                for r in _convert_runs_to_del_runs(matched_runs):
                    del_elem.append(r)

                crs = etree.Element(_wtag("commentRangeStart"))
                crs.set(_wtag("id"), str(cid))
                cre = etree.Element(_wtag("commentRangeEnd"))
                cre.set(_wtag("id"), str(cid))
                cref_run = _make_comment_ref_run(cid)

                for offset, node in enumerate((crs, del_elem, cre, cref_run)):
                    p_elem.insert(insert_pos + offset, node)
                    created_nodes.add(node)

                _append_comment_xml(comments_root, cid, plan.author, plan.initials, date_iso, finding)
                expected_comment_ids.append(cid)
                expected_del_count += 1
                occupied_spans.append((match.start_idx, match.end_idx))

            elif effective_action == "insert":
                try:
                    _, insert_pos, rpr_tmpl = split_runs_for_span(
                        p_elem, match.start_idx, match.end_idx, ignore_elems=created_nodes
                    )
                except AnchorError as exc:
                    pv = preview_by_fid.get(finding.finding_id)
                    if pv:
                        pv.status = "degraded_comment_only"
                        pv.note = f"Fallback to comment ({exc})"
                    effective_action = "comment_only"

            if effective_action == "insert":

                ins_id = next_id
                cid = next_id + 1
                next_id += 2

                ins_elem = etree.Element(_wtag("ins"))
                ins_elem.set(_wtag("id"), str(ins_id))
                ins_elem.set(_wtag("author"), plan.author)
                ins_elem.set(_wtag("date"), date_iso)
                ins_run = etree.SubElement(ins_elem, _wtag("r"))
                if rpr_tmpl is not None:
                    ins_run.append(copy.deepcopy(rpr_tmpl))
                ins_t = etree.SubElement(ins_run, _wtag("t"))
                ins_t.set(XML_SPACE, "preserve")
                ins_t.text = finding.replacement or ""

                crs = etree.Element(_wtag("commentRangeStart"))
                crs.set(_wtag("id"), str(cid))
                cre = etree.Element(_wtag("commentRangeEnd"))
                cre.set(_wtag("id"), str(cid))
                cref_run = _make_comment_ref_run(cid)

                for offset, node in enumerate((crs, ins_elem, cre, cref_run)):
                    p_elem.insert(insert_pos + offset, node)
                    created_nodes.add(node)

                _append_comment_xml(comments_root, cid, plan.author, plan.initials, date_iso, finding)
                expected_comment_ids.append(cid)
                expected_ins_count += 1
                occupied_spans.append((match.start_idx, match.end_idx))

            if effective_action == "comment_only":
                cid = next_id
                next_id += 1
                crs = etree.Element(_wtag("commentRangeStart"))
                crs.set(_wtag("id"), str(cid))
                cre = etree.Element(_wtag("commentRangeEnd"))
                cre.set(_wtag("id"), str(cid))
                cref_run = _make_comment_ref_run(cid)

                if not overlaps and match.end_idx > match.start_idx:
                    try:
                        matched_runs, insert_pos, _ = split_runs_for_span(
                            p_elem, match.start_idx, match.end_idx, ignore_elems=created_nodes
                        )
                        p_elem.insert(insert_pos, crs)
                        last_idx = list(p_elem).index(matched_runs[-1])
                        p_elem.insert(last_idx + 1, cre)
                        p_elem.insert(last_idx + 2, cref_run)
                        created_nodes.update((crs, cre, cref_run))
                        occupied_spans.append((match.start_idx, match.end_idx))
                    except AnchorError:
                        start_idx_p = 1 if len(p_elem) > 0 and p_elem[0].tag == _wtag("pPr") else 0
                        p_elem.insert(start_idx_p, crs)
                        p_elem.append(cre)
                        p_elem.append(cref_run)
                        created_nodes.update((crs, cre, cref_run))
                else:
                    start_idx_p = 1 if len(p_elem) > 0 and p_elem[0].tag == _wtag("pPr") else 0
                    p_elem.insert(start_idx_p, crs)
                    p_elem.append(cre)
                    p_elem.append(cref_run)
                    created_nodes.update((crs, cre, cref_run))

                _append_comment_xml(comments_root, cid, plan.author, plan.initials, date_iso, finding)
                expected_comment_ids.append(cid)

    # Serialize modified OOXML parts
    zip_entries["word/document.xml"] = etree.tostring(
        doc_root, xml_declaration=True, encoding="UTF-8", standalone="yes"
    )
    if expected_comment_ids:
        zip_entries["word/comments.xml"] = etree.tostring(
            comments_root, xml_declaration=True, encoding="UTF-8", standalone="yes"
        )
        if "[Content_Types].xml" in zip_entries:
            zip_entries["[Content_Types].xml"] = _ensure_content_types(
                zip_entries["[Content_Types].xml"]
            )
        if "word/_rels/document.xml.rels" in zip_entries:
            zip_entries["word/_rels/document.xml.rels"] = _ensure_document_rels(
                zip_entries["word/_rels/document.xml.rels"]
            )

    out_buf = io.BytesIO()
    with zipfile.ZipFile(out_buf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, content in zip_entries.items():
            zout.writestr(name, content)
    out_bytes = out_buf.getvalue()

    backup_path: Path | None = None
    target_existed = target_path.exists()
    if target_existed:
        backup_path = create_backup(target_path)

    atomic_write_bytes(target_path, out_bytes)

    report = verify_redlined_docx(
        output_path=target_path,
        original_para_count=original_para_count,
        expected_comment_ids=expected_comment_ids,
        expected_del_count=expected_del_count,
        expected_ins_count=expected_ins_count,
        backup_path=backup_path,
    )
    if not report.passed:
        if backup_path is not None and backup_path.exists():
            atomic_write_bytes(target_path, backup_path.read_bytes())
        elif not target_existed and target_path.exists():
            target_path.unlink(missing_ok=True)
        raise WriteVerificationError(
            "Redlined .docx failed post-write OOXML verification: " + "; ".join(report.errors)
        )

    risk_matrix_path: Path | None = None
    if write_risk_matrix:
        rm_path = target_path.parent / f"{target_path.stem} - Risk Matrix.md"
        rm_content = render_risk_matrix_md(src_path, target_path, plan, previews)
        atomic_write_bytes(rm_path, rm_content.encode("utf-8"))
        risk_matrix_path = rm_path

    return RedlineApplyResult(
        source_path=str(src_path),
        output_path=str(target_path),
        risk_matrix_path=str(risk_matrix_path) if risk_matrix_path else None,
        backup_path=str(backup_path) if backup_path else None,
        dry_run=False,
        applied=True,
        resolved_count=len(resolved_items),
        unresolved_count=len(plan.findings) - len(resolved_items),
        previews=previews,
        errors=errors,
        verification=report,
    )
