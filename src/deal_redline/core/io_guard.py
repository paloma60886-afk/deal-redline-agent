"""I/O safety guards: automatic timestamped backups, atomic writes, and OOXML read-back verification."""

from __future__ import annotations

import datetime
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

from lxml import etree

from .anchor import CT_NS, PKG_REL_NS, W_NS, iter_all_paragraphs
from .models import VerificationReport


class WriteVerificationError(RuntimeError):
    """Raised when a written .docx fails post-write OOXML read-back verification."""


def create_backup(path: Path, backup_dir: Path | None = None) -> Path:
    """Copy an existing file into `<parent>/.backups/<stem>_<timestamp><suffix>`."""
    if not path.exists():
        raise FileNotFoundError(f"Cannot back up missing file: {path}")
    bdir = backup_dir or (path.parent / ".backups")
    bdir.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_path = bdir / f"{path.stem}_{ts}{path.suffix}"
    shutil.copy2(path, backup_path)
    return backup_path


def atomic_write_bytes(target: Path, data: bytes) -> None:
    """Write bytes atomically via a temporary file in the target directory."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.stem}_", suffix=".tmp", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def verify_redlined_docx(
    output_path: Path,
    original_para_count: int,
    expected_comment_ids: list[int],
    expected_del_count: int,
    expected_ins_count: int,
    backup_path: Path | None = None,
) -> VerificationReport:
    """Re-open output .docx from disk and verify OOXML structural invariants."""
    errors: list[str] = []
    if not output_path.is_file():
        return VerificationReport(
            output_path=str(output_path),
            backup_path=str(backup_path) if backup_path else None,
            passed=False,
            expected_revisions=expected_del_count + expected_ins_count,
            verified_deletions=0,
            verified_insertions=0,
            verified_comments=0,
            original_paragraph_count=original_para_count,
            output_paragraph_count=0,
            invalid_del_text_nodes=0,
            content_types_ok=False,
            rels_ok=False,
            errors=[f"Output file does not exist: {output_path}"],
        )

    w_t = f"{{{W_NS}}}t"
    w_del = f"{{{W_NS}}}del"
    w_ins = f"{{{W_NS}}}ins"
    w_comment = f"{{{W_NS}}}comment"
    w_crs = f"{{{W_NS}}}commentRangeStart"
    w_cre = f"{{{W_NS}}}commentRangeEnd"
    w_cref = f"{{{W_NS}}}commentReference"
    w_id = f"{{{W_NS}}}id"

    verified_del = 0
    verified_ins = 0
    verified_comments = 0
    out_para_count = 0
    invalid_del_t = 0
    content_types_ok = True
    rels_ok = True
    crs_ids: set[str] = set()
    cre_ids: set[str] = set()
    cref_ids: set[str] = set()

    try:
        with zipfile.ZipFile(output_path, "r") as zf:
            bad_member = zf.testzip()
            if bad_member is not None:
                errors.append(f"Corrupt zip member detected: {bad_member}")
            names = set(zf.namelist())
            if "word/document.xml" not in names:
                errors.append("Missing word/document.xml in zip archive")
            else:
                doc_root = etree.fromstring(zf.read("word/document.xml"))
                out_para_count = len(iter_all_paragraphs(doc_root))
                if out_para_count != original_para_count:
                    errors.append(
                        f"Paragraph count mismatch: expected {original_para_count}, got {out_para_count}"
                    )

                dels = doc_root.findall(f".//{w_del}")
                ins = doc_root.findall(f".//{w_ins}")
                verified_del = len(dels)
                verified_ins = len(ins)

                if verified_del < expected_del_count:
                    errors.append(
                        f"Expected at least {expected_del_count} <w:del>, found {verified_del}"
                    )
                if verified_ins < expected_ins_count:
                    errors.append(
                        f"Expected at least {expected_ins_count} <w:ins>, found {verified_ins}"
                    )

                # Critical OOXML rule: <w:t> is illegal inside <w:del>; must be <w:delText>
                for del_elem in dels:
                    bad_t = del_elem.findall(f".//{w_t}")
                    invalid_del_t += len(bad_t)
                if invalid_del_t > 0:
                    errors.append(
                        f"Found {invalid_del_t} illegal <w:t> node(s) inside <w:del> (must be <w:delText>)"
                    )

                rev_ids: list[str] = [
                    elem.get(w_id) for elem in dels + ins if elem.get(w_id) is not None
                ]  # type: ignore[misc]
                if len(rev_ids) != len(set(rev_ids)):
                    errors.append("Duplicate w:id found across <w:del>/<w:ins> revision elements")

                crs_ids = {elem.get(w_id) for elem in doc_root.findall(f".//{w_crs}")}
                cre_ids = {elem.get(w_id) for elem in doc_root.findall(f".//{w_cre}")}
                cref_ids = {elem.get(w_id) for elem in doc_root.findall(f".//{w_cref}")}

            if expected_comment_ids:
                if "word/comments.xml" not in names:
                    errors.append("Missing word/comments.xml despite expected comments")
                    comment_ids_in_xml: set[str] = set()
                else:
                    c_root = etree.fromstring(zf.read("word/comments.xml"))
                    raw_cids = [elem.get(w_id) for elem in c_root.findall(f".//{w_comment}")]
                    if len(raw_cids) != len(set(raw_cids)):
                        errors.append("Duplicate w:id found inside word/comments.xml")
                    comment_ids_in_xml = set(raw_cids)
                    verified_comments = len(comment_ids_in_xml)

                for cid in expected_comment_ids:
                    scid = str(cid)
                    if scid not in comment_ids_in_xml:
                        errors.append(f"Comment id={scid} missing from word/comments.xml")
                    if scid not in crs_ids or scid not in cre_ids or scid not in cref_ids:
                        errors.append(
                            f"Comment id={scid} missing range/reference marker in word/document.xml"
                        )

                # Check [Content_Types].xml
                if "[Content_Types].xml" not in names:
                    content_types_ok = False
                    errors.append("Missing [Content_Types].xml")
                else:
                    ct_root = etree.fromstring(zf.read("[Content_Types].xml"))
                    overrides = ct_root.findall(f"{{{CT_NS}}}Override")
                    content_types_ok = any(
                        ov.get("PartName") == "/word/comments.xml" for ov in overrides
                    )
                    if not content_types_ok:
                        errors.append("[Content_Types].xml missing Override for /word/comments.xml")

                # Check word/_rels/document.xml.rels
                if "word/_rels/document.xml.rels" not in names:
                    rels_ok = False
                    errors.append("Missing word/_rels/document.xml.rels")
                else:
                    rels_root = etree.fromstring(zf.read("word/_rels/document.xml.rels"))
                    rels = rels_root.findall(f"{{{PKG_REL_NS}}}Relationship")
                    comments_rel_type = (
                        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
                    )
                    rels_ok = any(
                        r.get("Type") == comments_rel_type and r.get("Target", "").endswith("comments.xml")
                        for r in rels
                    )
                    if not rels_ok:
                        errors.append(
                            "word/_rels/document.xml.rels missing comments relationship"
                        )
    except (zipfile.BadZipFile, etree.XMLSyntaxError) as exc:
        errors.append(f"Corrupt .docx or XML syntax error: {exc}")

    return VerificationReport(
        output_path=str(output_path),
        backup_path=str(backup_path) if backup_path else None,
        passed=len(errors) == 0,
        expected_revisions=expected_del_count + expected_ins_count,
        verified_deletions=verified_del,
        verified_insertions=verified_ins,
        verified_comments=verified_comments,
        original_paragraph_count=original_para_count,
        output_paragraph_count=out_para_count,
        invalid_del_text_nodes=invalid_del_t,
        content_types_ok=content_types_ok,
        rels_ok=rels_ok,
        errors=errors,
    )
