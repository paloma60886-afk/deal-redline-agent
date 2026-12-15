"""OOXML paragraph traversal, character-stream indexing, and cross-run span splitting."""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass

from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_NS = "http://www.w3.org/XML/1998/namespace"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

W = f"{{{W_NS}}}"
XML_SPACE = f"{{{XML_NS}}}space"

CANON = str.maketrans(
    {
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "–": "-",
        "—": "-",
        "\u00a0": " ",
        "\u2009": " ",
        "\u3000": " ",
    }
)

_HEADING_RE = re.compile(
    r"^(?:第[一二三四五六七八九十百零]+[条章节款]"
    r"|\d+(?:\.\d+){0,3}\.?\s+\S"
    r"|(?:Section|Article|Clause)\s+\d+"
    r"|[A-Z]\.\s+\S)"
)


class AnchorError(Exception):
    """Base error for quote anchoring failures."""


class AnchorNotFoundError(AnchorError):
    """Raised when the target quote cannot be located."""


class AnchorAmbiguousError(AnchorError):
    """Raised when the target quote matches multiple times without disambiguation."""


@dataclass(frozen=True)
class CharRef:
    run_elem: etree._Element
    t_elem: etree._Element
    offset_in_t: int
    direct_child: bool


@dataclass(frozen=True)
class SpanMatch:
    start_idx: int
    end_idx: int
    matched_text: str


def _wtag(local: str) -> str:
    return f"{W}{local}"


def parse_bracket_quote(quote: str) -> tuple[str, int, int]:
    """Parse optional [[target]] or [[]] insertion markers in an anchor quote.

    Returns (full_text, target_rel_start, target_rel_end).
    """
    m = re.search(r"\[\[(.*?)\]\]", quote, flags=re.DOTALL)
    if not m:
        return quote, 0, len(quote)
    pre = quote[: m.start()]
    tgt = m.group(1)
    post = quote[m.end() :]
    full = pre + tgt + post
    return full, len(pre), len(pre) + len(tgt)


def _extract_paragraph_style(p_elem: etree._Element) -> str:
    ppr = p_elem.find(_wtag("pPr"))
    if ppr is None:
        return ""
    pstyle = ppr.find(_wtag("pStyle"))
    if pstyle is None:
        return ""
    return pstyle.get(_wtag("val"), "")


def _raw_visible_text(p_elem: etree._Element) -> str:
    text, _ = build_char_stream(p_elem)
    return text


def _looks_like_heading(text: str, style: str) -> bool:
    s = style.lower()
    if "heading" in s or "title" in s or "标题" in s:
        return bool(text.strip())
    stripped = text.strip()
    if not stripped or len(stripped) > 45:
        return False
    if stripped.endswith(("。", ".", "；", ";", "!", "？", "?")) or any(
        ch in stripped for ch in ("，", "；", ";", ",")
    ):
        return False
    return bool(_HEADING_RE.match(stripped))


def _walk_table(
    tbl_elem: etree._Element,
    t_idx: int,
    base_heading: str,
    out: list[tuple[str, etree._Element, dict]],
    nested_counter: list[int],
) -> None:
    row_idx = 0
    for tr in tbl_elem.findall(_wtag("tr")):
        row_idx += 1
        col_idx = 0
        row_label = ""
        cells = tr.findall(_wtag("tc"))
        if cells:
            first_cell_texts = [
                _raw_visible_text(p).strip() for p in cells[0].findall(_wtag("p"))
            ]
            candidate_label = " ".join(x for x in first_cell_texts if x)
            if candidate_label and len(candidate_label) <= 120:
                row_label = candidate_label

        for tc in cells:
            col_idx += 1
            p_idx = 0
            for child in tc:
                if child.tag == _wtag("p"):
                    p_idx += 1
                    pid = f"T{t_idx:02d}-R{row_idx:02d}-C{col_idx:02d}-P{p_idx:02d}"
                    ctx = base_heading
                    if col_idx > 1 and row_label:
                        ctx = f"{base_heading} | {row_label}" if base_heading else row_label
                    out.append(
                        (
                            pid,
                            child,
                            {
                                "location": "table",
                                "table_index": t_idx,
                                "row_index": row_idx,
                                "col_index": col_idx,
                                "style": _extract_paragraph_style(child),
                                "heading_context": ctx,
                            },
                        )
                    )
                elif child.tag == _wtag("tbl"):
                    nested_counter[0] += 1
                    _walk_table(child, nested_counter[0], base_heading, out, nested_counter)


def iter_all_paragraphs(doc_root: etree._Element) -> list[tuple[str, etree._Element, dict]]:
    """Traverse all body paragraphs and table cell paragraphs in document order."""
    body = doc_root.find(_wtag("body"))
    if body is None:
        return []

    results: list[tuple[str, etree._Element, dict]] = []
    body_p_idx = 0
    table_counter = [0]
    current_heading = ""

    for child in body:
        if child.tag == _wtag("p"):
            body_p_idx += 1
            pid = f"P{body_p_idx:03d}"
            style = _extract_paragraph_style(child)
            txt = _raw_visible_text(child)
            if _looks_like_heading(txt, style):
                current_heading = txt.strip()
            results.append(
                (
                    pid,
                    child,
                    {
                        "location": "body",
                        "table_index": None,
                        "row_index": None,
                        "col_index": None,
                        "style": style,
                        "heading_context": current_heading,
                    },
                )
            )
        elif child.tag == _wtag("tbl"):
            table_counter[0] += 1
            _walk_table(child, table_counter[0], current_heading, results, table_counter)

    return results


def build_char_stream(
    p_elem: etree._Element,
    ignore_elems: set[etree._Element] | None = None,
) -> tuple[str, list[CharRef]]:
    """Build visible text string and per-character run/t mapping for a paragraph.

    Skips <w:del> elements and any element in `ignore_elems`; reads direct <w:r>
    children and <w:r> inside <w:hyperlink> / <w:ins>.
    """
    chars: list[str] = []
    refs: list[CharRef] = []
    ignored = ignore_elems or set()

    def _collect_run(r_elem: etree._Element, direct: bool) -> None:
        if r_elem in ignored:
            return
        for node in r_elem:
            if node.tag == _wtag("t"):
                txt = node.text or ""
                for idx, ch in enumerate(txt):
                    chars.append(ch)
                    refs.append(CharRef(run_elem=r_elem, t_elem=node, offset_in_t=idx, direct_child=direct))

    for child in p_elem:
        if child in ignored:
            continue
        if child.tag == _wtag("r"):
            _collect_run(child, True)
        elif child.tag in (_wtag("hyperlink"), _wtag("ins"), _wtag("smartTag")):
            for sub in child:
                if sub.tag == _wtag("r"):
                    _collect_run(sub, False)
        elif child.tag == _wtag("del"):
            continue

    return "".join(chars), refs


def find_matches_in_paragraph(p_elem: etree._Element, quote: str) -> list[SpanMatch]:
    """Locate all matches of `quote` (supporting [[target]] / [[]]) in `p_elem`."""
    raw_text, _ = build_char_stream(p_elem)
    norm_text = raw_text.translate(CANON)
    full_quote, rel_start, rel_end = parse_bracket_quote(quote)
    norm_full = full_quote.translate(CANON)

    if not norm_full:
        return []

    matches: list[SpanMatch] = []
    pos = 0
    while True:
        hit = norm_text.find(norm_full, pos)
        if hit == -1:
            break
        t_start = hit + rel_start
        t_end = hit + rel_end
        matches.append(
            SpanMatch(
                start_idx=t_start,
                end_idx=t_end,
                matched_text=raw_text[t_start:t_end],
            )
        )
        pos = hit + max(1, len(norm_full))
    return matches


def _make_run_with_text(rpr: etree._Element | None, text: str) -> etree._Element:
    run = etree.Element(_wtag("r"))
    if rpr is not None:
        run.append(copy.deepcopy(rpr))
    t_elem = etree.SubElement(run, _wtag("t"))
    t_elem.set(XML_SPACE, "preserve")
    t_elem.text = text
    return run


def split_runs_for_span(
    p_elem: etree._Element,
    start_idx: int,
    end_idx: int,
    ignore_elems: set[etree._Element] | None = None,
) -> tuple[list[etree._Element], int, etree._Element | None]:
    """Split boundary <w:r> elements cleanly at [start_idx, end_idx).

    Returns (matched_runs, insertion_child_index_in_p, rPr_template).
    For zero-length insertion (start_idx == end_idx), matched_runs is [].
    """
    raw_text, refs = build_char_stream(p_elem, ignore_elems=ignore_elems)
    total_len = len(raw_text)

    if start_idx < 0 or end_idx < start_idx or end_idx > total_len:
        raise AnchorError(
            f"Span [{start_idx}, {end_idx}) out of bounds for paragraph length {total_len}"
        )

    # Insertion-only path
    if start_idx == end_idx:
        if total_len == 0:
            insert_pos = 1 if len(p_elem) > 0 and p_elem[0].tag == _wtag("pPr") else 0
            return [], insert_pos, None

        if start_idx == 0:
            first_run = refs[0].run_elem
            if first_run.getparent() is not p_elem:
                raise AnchorError("Cannot split inside nested non-direct run element (e.g., hyperlink)")
            return [], list(p_elem).index(first_run), first_run.find(_wtag("rPr"))

        if start_idx == total_len:
            last_run = refs[-1].run_elem
            if last_run.getparent() is not p_elem:
                raise AnchorError("Cannot split inside nested non-direct run element (e.g., hyperlink)")
            return [], list(p_elem).index(last_run) + 1, last_run.find(_wtag("rPr"))

        ref = refs[start_idx]
        prev_ref = refs[start_idx - 1]
        if ref.run_elem is not prev_ref.run_elem:
            if ref.run_elem.getparent() is not p_elem:
                raise AnchorError("Cannot insert inside nested non-direct run element")
            return [], list(p_elem).index(ref.run_elem), ref.run_elem.find(_wtag("rPr"))

        # Split ref.run_elem at start_idx
        target_run = ref.run_elem
        if target_run.getparent() is not p_elem:
            raise AnchorError("Cannot split inside nested non-direct run element")
        run_chars = [i for i, r in enumerate(refs) if r.run_elem is target_run]
        r_start = run_chars[0]
        split_at = start_idx - r_start
        run_str = raw_text[r_start : run_chars[-1] + 1]
        rpr = target_run.find(_wtag("rPr"))
        before_run = _make_run_with_text(rpr, run_str[:split_at])
        after_run = _make_run_with_text(rpr, run_str[split_at:])
        idx_in_p = list(p_elem).index(target_run)
        p_elem.remove(target_run)
        p_elem.insert(idx_in_p, before_run)
        p_elem.insert(idx_in_p + 1, after_run)
        return [], idx_in_p + 1, rpr

    # Non-empty span [start_idx, end_idx): group char indices per unique run_elem in order
    run_spans: list[tuple[etree._Element, int, int]] = []
    idx = 0
    while idx < len(refs):
        cur_run = refs[idx].run_elem
        j = idx
        while j < len(refs) and refs[j].run_elem is cur_run:
            j += 1
        run_spans.append((cur_run, idx, j))
        idx = j

    matched_runs: list[etree._Element] = []
    first_rpr: etree._Element | None = None

    for run_elem, r_start, r_end in run_spans:
        ov_start = max(r_start, start_idx)
        ov_end = min(r_end, end_idx)
        if ov_start >= ov_end:
            continue

        if run_elem.getparent() is not p_elem:
            raise AnchorError("Matched span intersects a non-direct run (such as a hyperlink)")

        rpr = run_elem.find(_wtag("rPr"))
        if first_rpr is None:
            first_rpr = rpr

        if ov_start == r_start and ov_end == r_end:
            matched_runs.append(run_elem)
            continue

        run_str = raw_text[r_start:r_end]
        prefix_str = run_str[: ov_start - r_start]
        mid_str = run_str[ov_start - r_start : ov_end - r_start]
        suffix_str = run_str[ov_end - r_start :]

        new_nodes: list[etree._Element] = []
        if prefix_str:
            new_nodes.append(_make_run_with_text(rpr, prefix_str))
        mid_run = _make_run_with_text(rpr, mid_str)
        new_nodes.append(mid_run)
        if suffix_str:
            new_nodes.append(_make_run_with_text(rpr, suffix_str))

        pos_in_p = list(p_elem).index(run_elem)
        p_elem.remove(run_elem)
        for offset, node in enumerate(new_nodes):
            p_elem.insert(pos_in_p + offset, node)
        matched_runs.append(mid_run)

    if not matched_runs:
        raise AnchorError("No runs matched after splitting")

    insert_pos = list(p_elem).index(matched_runs[0])
    return matched_runs, insert_pos, first_rpr
