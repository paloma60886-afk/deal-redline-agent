"""End-to-end HTTP API tests for the zero-dependency local Web Demo server."""

from __future__ import annotations

import base64
import json
import threading
import urllib.request
from pathlib import Path

import docx

from deal_redline.core.io_guard import verify_redlined_docx
from deal_redline.docx_engine.reader import extract_document_structure
from deal_redline.web.server import create_server


def test_web_server_review_and_download_redlined_docx(tmp_path: Path) -> None:
    # Prepare an uploaded .docx contract
    sample_docx = tmp_path / "upload_test.docx"
    doc = docx.Document()
    doc.add_heading("3. Data & AI Governance", level=2)
    doc.add_paragraph(
        "3.1 Customer grants Vendor a perpetual license to use Customer Data to train AI models."
    )
    doc.add_paragraph(
        "3.2 Vendor aggregate liability shall not exceed 1 month fee without exception."
    )
    doc.save(str(sample_docx))
    orig_struct = extract_document_structure(sample_docx)

    srv = create_server(host="127.0.0.1", port=0)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()

    try:
        base = f"http://127.0.0.1:{port}"

        with urllib.request.urlopen(f"{base}/") as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "Deal Redline Agent" in html

        with urllib.request.urlopen(f"{base}/api/playbooks") as resp:
            assert resp.status == 200
            pbs = json.loads(resp.read().decode("utf-8"))["playbooks"]
            assert any(p["playbook_id"] == "commercial_saas_dpa" for p in pbs)

        with urllib.request.urlopen(f"{base}/api/demos") as resp:
            assert resp.status == 200
            assert "demos" in json.loads(resp.read().decode("utf-8"))

        b64_doc = base64.b64encode(sample_docx.read_bytes()).decode("ascii")
        review_req = urllib.request.Request(
            f"{base}/api/review",
            data=json.dumps(
                {
                    "filename": "upload_test.docx",
                    "docx_b64": b64_doc,
                    "playbook_id": "commercial_saas_dpa",
                    "stance": "customer",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(review_req) as resp:
            assert resp.status == 200
            rev = json.loads(resp.read().decode("utf-8"))
            assert len(rev["plan"]["findings"]) == 2

        dl_req = urllib.request.Request(
            f"{base}/api/redline-docx",
            data=json.dumps(
                {
                    "filename": "upload_test.docx",
                    "docx_b64": b64_doc,
                    "playbook_id": "commercial_saas_dpa",
                    "stance": "customer",
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(dl_req) as resp:
            assert resp.status == 200
            assert resp.headers.get("X-Verification-Passed") == "true"
            dl_bytes = resp.read()

        import zipfile
        from lxml import etree
        from deal_redline.core.anchor import W_NS

        out_path = tmp_path / "downloaded_redlined.docx"
        out_path.write_bytes(dl_bytes)
        with zipfile.ZipFile(out_path, "r") as zf:
            c_root = etree.fromstring(zf.read("word/comments.xml"))
            cids = [int(el.get(f"{{{W_NS}}}id")) for el in c_root.findall(f".//{{{W_NS}}}comment")]
        assert len(cids) == 2

        ver = verify_redlined_docx(
            out_path,
            original_para_count=orig_struct.paragraph_count,
            expected_comment_ids=cids,
            expected_del_count=2,
            expected_ins_count=2,
        )
        assert ver.passed is True
        assert ver.invalid_del_text_nodes == 0

        # Test Chinese filename upload, customized plan (fallback), and /api/risk-matrix
        zh_payload = {
            "filename": "股权转让协议_测试.docx",
            "docx_b64": b64_doc,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "plan": rev["plan"],
        }
        zh_dl_req = urllib.request.Request(
            f"{base}/api/redline-docx",
            data=json.dumps(zh_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(zh_dl_req) as resp:
            assert resp.status == 200
            assert "filename*=UTF-8''" in (resp.headers.get("Content-Disposition") or "")
            assert resp.headers.get("X-Verification-Passed") == "true"

        rm_req = urllib.request.Request(
            f"{base}/api/risk-matrix",
            data=json.dumps(zh_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(rm_req) as resp:
            assert resp.status == 200
            md_text = resp.read().decode("utf-8")
            assert "Contract Review Risk Matrix" in md_text
            assert "股权转让协议_测试.docx" in md_text

        val_req = urllib.request.Request(
            f"{base}/api/validate-plan",
            data=json.dumps(zh_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(val_req) as resp:
            assert resp.status == 200
            val_data = json.loads(resp.read().decode("utf-8"))
            assert val_data["resolved_count"] == 2
            assert val_data["unresolved_count"] == 0
            assert "surgical_metrics" in val_data
    finally:
        srv.shutdown()
        srv.server_close()
