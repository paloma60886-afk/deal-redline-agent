"""Zero-extra-dependency local Web Demo server built on Python stdlib ThreadingHTTPServer."""

from __future__ import annotations

import base64
import json
import tempfile
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlparse

import yaml

from ..core.models import ReviewPlan
from ..core.playbook import default_playbooks_dir, list_playbooks, load_playbook
from ..docx_engine.reader import extract_document_structure
from ..docx_engine.redliner import apply_review_plan, render_risk_matrix_md
from ..review.engine import RegexPreScreener
from ..review.llm_reviewer import LLMPlaybookReviewer
from ..review.metrics import compute_surgical_metrics

_DEMO_IDS = (
    "real_01_nvca_series_b_sha_en",
    "real_02_hkex_pre_ipo_sha_zh",
    "real_03_enterprise_ai_saas_dpa_en",
    "real_04_cn_ma_spa_zh",
    "pe_01_series_b_ts_en",
    "pe_02_hkex_pre_ipo_sha",
    "com_01_zh_ai_saas_dpa",
    "ma_01_zh_spa_buyer",
)


def _content_disposition(filename: str) -> str:
    """Build RFC 5987 Content-Disposition header safe for non-ASCII filenames."""
    ascii_fallback = "".join(ch if 32 <= ord(ch) < 127 and ch not in '"\\' else "_" for ch in filename)
    if not ascii_fallback.strip("_."):
        ascii_fallback = "deliverable"
    utf8_encoded = quote(filename, safe="")
    return f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{utf8_encoded}"


def _default_dataset_dir() -> Path:
    return Path(__file__).resolve().parents[3] / "evals" / "dataset"


def _static_index_path() -> Path:
    return Path(__file__).resolve().parent / "static" / "index.html"


def _list_demo_contracts(dataset_dir: Path) -> list[dict]:
    search_dirs = []
    realistic_dir = dataset_dir.parent / "realistic_dataset"
    if realistic_dir.is_dir():
        search_dirs.append(realistic_dir)
    if dataset_dir.is_dir():
        search_dirs.append(dataset_dir)
    if not search_dirs:
        return []
    demos: list[dict] = []
    seen: set[str] = set()
    for cid in _DEMO_IDS:
        for sdir in search_dirs:
            gt = sdir / f"{cid}.ground_truth.yaml"
            if gt.is_file() and cid not in seen:
                meta = yaml.safe_load(gt.read_text(encoding="utf-8"))
                if (sdir / meta["docx_file"]).is_file():
                    seen.add(cid)
                    demos.append(
                        {
                            "demo_id": cid,
                            "title": meta.get("title", cid),
                            "playbook_id": meta["playbook_id"],
                            "stance": meta["stance"],
                            "language": meta.get("language", "en"),
                            "docx_file": meta["docx_file"],
                        }
                    )
                    break
    return demos


class DealRedlineHandler(BaseHTTPRequestHandler):
    def __init__(
        self,
        *args,
        dataset_dir: Path,
        playbooks_dir: Path,
        **kwargs,
    ) -> None:
        self.dataset_dir = dataset_dir
        self.playbooks_dir = playbooks_dir
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def _send_json(self, status: int, payload: object) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 25 * 1024 * 1024:
            raise ValueError("Invalid or oversized request body")
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Request JSON must be an object")
        return data

    def _resolve_input_docx(self, payload: dict, tmp_dir: Path) -> tuple[Path, str]:
        if payload.get("demo_id"):
            cid = str(payload["demo_id"]).strip()
            for sdir in (self.dataset_dir.parent / "realistic_dataset", self.dataset_dir):
                gt = sdir / f"{cid}.ground_truth.yaml"
                if gt.is_file():
                    meta = yaml.safe_load(gt.read_text(encoding="utf-8"))
                    docx_path = sdir / meta["docx_file"]
                    if not docx_path.is_file():
                        raise FileNotFoundError(f"Demo file '{docx_path}' missing")
                    return docx_path, docx_path.name
            raise FileNotFoundError(f"Demo '{cid}' not found")

        if payload.get("docx_b64"):
            raw_bytes = base64.b64decode(payload["docx_b64"])
            fname = Path(str(payload.get("filename") or "uploaded.docx")).name
            if not fname.lower().endswith(".docx"):
                fname += ".docx"
            dst = tmp_dir / fname
            dst.write_bytes(raw_bytes)
            return dst, fname

        raise ValueError("Provide either 'demo_id' or 'docx_b64'")

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/":
            idx = _static_index_path()
            if not idx.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "index.html not found"})
                return
            html_bytes = idx.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)
            return

        if parsed.path == "/api/playbooks":
            pbs = list_playbooks(self.playbooks_dir)
            out = [
                {
                    "playbook_id": pb.playbook_id,
                    "name": pb.name,
                    "name_en": pb.name_en,
                    "version": pb.version,
                    "jurisdiction": pb.jurisdiction,
                    "supported_stances": pb.supported_stances,
                    "rule_count": len(pb.rules),
                    "rules": [
                        {
                            "rule_id": r.rule_id,
                            "title": r.title,
                            "title_en": r.title_en,
                            "category": r.category,
                            "applies_to_stances": r.applies_to_stances,
                            "risk_level_by_stance": r.risk_level_by_stance,
                            "legal_basis": r.legal_basis,
                        }
                        for r in pb.rules
                    ],
                }
                for pb in pbs
            ]
            self._send_json(HTTPStatus.OK, {"playbooks": out})
            return

        if parsed.path == "/api/demos":
            self._send_json(HTTPStatus.OK, {"demos": _list_demo_contracts(self.dataset_dir)})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            payload = self._read_json_body()
            with tempfile.TemporaryDirectory() as td:
                tmp_dir = Path(td)
                docx_path, orig_name = self._resolve_input_docx(payload, tmp_dir)
                playbook_id = str(payload.get("playbook_id") or "").strip()
                stance = str(payload.get("stance") or "").strip()
                pb = load_playbook(playbook_id, playbooks_dir=self.playbooks_dir)
                if stance not in pb.supported_stances:
                    raise ValueError(
                        f"Unsupported stance '{stance}' for playbook '{pb.playbook_id}'"
                    )

                structure = extract_document_structure(docx_path)

                if parsed.path == "/api/validate-plan":
                    raw_plan = payload.get("plan")
                    if not isinstance(raw_plan, dict):
                        raise ValueError("Provide 'plan' object for /api/validate-plan")
                    inner_plan = raw_plan["plan"] if isinstance(raw_plan.get("plan"), dict) else raw_plan
                    plan = ReviewPlan.model_validate(inner_plan)
                    dry_res = apply_review_plan(docx_path, plan, dry_run=True)
                    surgical = compute_surgical_metrics(structure, plan)
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "filename": orig_name,
                            "structure": structure.model_dump(),
                            "plan": plan.model_dump(),
                            "surgical_metrics": surgical,
                            "resolved_count": dry_res.resolved_count,
                            "unresolved_count": dry_res.unresolved_count,
                            "errors": dry_res.errors,
                        },
                    )
                    return

                mode = str(payload.get("mode") or "prescreen").strip().lower()
                if mode == "llm":
                    llm_cfg = payload.get("llm") if isinstance(payload.get("llm"), dict) else {}
                    reviewer = LLMPlaybookReviewer(
                        provider=str(llm_cfg.get("provider") or "openai"),  # type: ignore[arg-type]
                        model=str(llm_cfg.get("model") or "gpt-4o-mini"),
                        api_key=(str(llm_cfg["api_key"]).strip() if llm_cfg.get("api_key") else None),
                        base_url=(str(llm_cfg["base_url"]).strip() if llm_cfg.get("base_url") else None),
                    )
                    plan = reviewer.review(structure, pb, stance)
                else:
                    plan = RegexPreScreener().review(structure, pb, stance)

                if parsed.path == "/api/review":
                    surgical = compute_surgical_metrics(structure, plan)
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "filename": orig_name,
                            "mode": mode,
                            "structure": structure.model_dump(),
                            "plan": plan.model_dump(),
                            "surgical_metrics": surgical,
                        },
                    )
                    return

                if parsed.path == "/api/redline-docx":
                    if payload.get("plan"):
                        plan = ReviewPlan.model_validate(payload["plan"])
                    out_docx = tmp_dir / f"{Path(orig_name).stem} - Redlined.docx"
                    res = apply_review_plan(
                        docx_path,
                        plan,
                        output_path=out_docx,
                        dry_run=False,
                        in_place=False,
                        write_risk_matrix=False,
                    )
                    out_bytes = out_docx.read_bytes()
                    ver = res.verification
                    self.send_response(HTTPStatus.OK)
                    self.send_header(
                        "Content-Type",
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                    self.send_header(
                        "Content-Disposition",
                        _content_disposition(f"{Path(orig_name).stem}-Redlined.docx"),
                    )
                    self.send_header("Content-Length", str(len(out_bytes)))
                    if ver is not None:
                        self.send_header("X-Verification-Passed", str(ver.passed).lower())
                        self.send_header("X-Verified-Deletions", str(ver.verified_deletions))
                        self.send_header("X-Verified-Insertions", str(ver.verified_insertions))
                        self.send_header("X-Verified-Comments", str(ver.verified_comments))
                    self.end_headers()
                    self.wfile.write(out_bytes)
                    return

                if parsed.path == "/api/risk-matrix":
                    if payload.get("plan"):
                        plan = ReviewPlan.model_validate(payload["plan"])
                    out_docx = tmp_dir / f"{Path(orig_name).stem} - Redlined.docx"
                    res = apply_review_plan(
                        docx_path,
                        plan,
                        output_path=out_docx,
                        dry_run=True,
                        in_place=False,
                        write_risk_matrix=False,
                    )
                    md_bytes = render_risk_matrix_md(
                        docx_path, out_docx, plan, res.previews
                    ).encode("utf-8")
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "text/markdown; charset=utf-8")
                    self.send_header(
                        "Content-Disposition",
                        _content_disposition(f"{Path(orig_name).stem}-Risk-Matrix.md"),
                    )
                    self.send_header("Content-Length", str(len(md_bytes)))
                    self.end_headers()
                    self.wfile.write(md_bytes)
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown API endpoint"})
        except FileNotFoundError as exc:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    dataset_dir: Path | None = None,
    playbooks_dir: Path | None = None,
) -> ReusableThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer instance."""
    ddir = dataset_dir or _default_dataset_dir()
    pdir = playbooks_dir or default_playbooks_dir()
    handler = partial(DealRedlineHandler, dataset_dir=ddir, playbooks_dir=pdir)
    return ReusableThreadingHTTPServer((host, port), handler)
