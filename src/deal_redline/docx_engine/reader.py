"""Extract structured body and table paragraphs from a .docx file via OOXML."""

from __future__ import annotations

import zipfile
from pathlib import Path

from lxml import etree

from ..core.anchor import W_NS, build_char_stream, iter_all_paragraphs
from ..core.models import DocumentStructure, ParagraphInfo


def extract_document_structure(docx_path: Path) -> DocumentStructure:
    """Parse `word/document.xml` from `docx_path` and extract indexed paragraphs."""
    path = Path(docx_path)
    if not path.is_file():
        raise FileNotFoundError(f"DOCX file not found: {path}")

    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            raise ValueError(f"Invalid .docx (missing word/document.xml): {path}")
        doc_xml = zf.read("word/document.xml")

    parser = etree.XMLParser(remove_blank_text=False)
    doc_root = etree.fromstring(doc_xml, parser=parser)

    paragraphs: list[ParagraphInfo] = []
    table_indices: set[int] = set()

    for pid, p_elem, meta in iter_all_paragraphs(doc_root):
        text, _ = build_char_stream(p_elem)
        t_idx = meta["table_index"]
        if t_idx is not None:
            table_indices.add(t_idx)
        paragraphs.append(
            ParagraphInfo(
                para_id=pid,
                location=meta["location"],
                table_index=t_idx,
                row_index=meta["row_index"],
                col_index=meta["col_index"],
                style=meta["style"],
                text=text,
                heading_context=meta["heading_context"],
            )
        )

    # Also count top-level tables even if empty
    body = doc_root.find(f"{{{W_NS}}}body")
    top_tables = len(body.findall(f"{{{W_NS}}}tbl")) if body is not None else 0
    table_count = max(top_tables, len(table_indices))

    return DocumentStructure(
        source_path=str(path),
        paragraph_count=len(paragraphs),
        table_count=table_count,
        paragraphs=paragraphs,
    )
