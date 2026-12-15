"""Reproducible CLI runner for evaluating bare-prompt external LLMs on the 24-contract dataset.

Supports any OpenAI-compatible Chat Completions endpoint (OPENAI_API_KEY / OPENAI_BASE_URL)
or Gemini REST API (GEMINI_API_KEY) using Python stdlib only.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import time
import urllib.request
from pathlib import Path

import yaml

from deal_redline.core.playbook import default_playbooks_dir, load_playbook
from deal_redline.docx_engine.reader import extract_document_structure


def _build_blinded_prompt(doc_struct, playbook, stance: str) -> str:
    catalog = [
        {"rule_id": r.rule_id, "title": r.title, "title_en": r.title_en}
        for r in playbook.rules
    ]
    paras = [
        {
            "para_id": p.para_id,
            "location": p.location,
            "heading_context": p.heading_context,
            "text": p.text,
        }
        for p in doc_struct.paragraphs
        if p.text.strip()
    ]
    payload = {
        "stance": stance,
        "rule_catalog": catalog,
        "paragraphs": paras,
    }
    return (
        "You are a senior legal counsel reviewing a contract under the specified `stance`.\n"
        "Flag ONLY clauses that genuinely violate the target stance or regulatory rules under `rule_catalog`.\n"
        "Do NOT flag compliant / safe-harbor clauses. Every finding MUST include an exact verbatim `quote` substring.\n"
        "Return STRICT JSON object: {\"findings\": [{\"rule_id\", \"risk_level\", \"para_id\", \"quote\", "
        "\"replacement\", \"comment_summary\", \"legal_basis\", \"fallback_clause\"}]}.\n\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
    )


def _call_openai(prompt: str, model: str, base_url: str, api_key: str) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps(
        {
            "model": model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def _call_gemini(prompt: str, model: str, api_key: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0, "responseMimeType": "application/json"},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run blinded bare-prompt LLM benchmark on dataset")
    parser.add_argument("--provider", choices=["openai", "gemini"], required=True)
    parser.add_argument("--model", required=True, help="Model name (e.g. gpt-4o-mini, gemini-2.5-flash)")
    parser.add_argument("--dataset", default="evals/dataset")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    ddir = Path(args.dataset)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pdir = default_playbooks_dir()

    for gt_path in sorted(ddir.glob("*.ground_truth.yaml")):
        meta = yaml.safe_load(gt_path.read_text(encoding="utf-8"))
        pb = load_playbook(meta["playbook_id"], playbooks_dir=pdir)
        docx_path = ddir / meta["docx_file"]
        struct = extract_document_structure(docx_path)
        prompt = _build_blinded_prompt(struct, pb, meta["stance"])

        t0 = time.perf_counter()
        if args.provider == "openai":
            key = os.environ["OPENAI_API_KEY"]
            base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
            raw_text = _call_openai(prompt, args.model, base, key)
        else:
            key = os.environ["GEMINI_API_KEY"]
            raw_text = _call_gemini(prompt, args.model, key)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        parsed = json.loads(raw_text)
        findings = []
        for idx, item in enumerate(parsed.get("findings", []), start=1):
            findings.append(
                {
                    "finding_id": f"L{idx:03d}",
                    "rule_id": str(item.get("rule_id", "UNKNOWN")),
                    "rule_title": str(item.get("rule_id", "UNKNOWN")),
                    "risk_level": str(item.get("risk_level", "MEDIUM")).upper(),
                    "stance": meta["stance"],
                    "action": "replace" if item.get("replacement") else "comment_only",
                    "para_id": item.get("para_id"),
                    "quote": str(item.get("quote", "")),
                    "replacement": item.get("replacement"),
                    "comment_summary": str(item.get("comment_summary", "")),
                    "legal_basis": str(item.get("legal_basis", "")),
                    "fallback_clause": str(item.get("fallback_clause", "")),
                    "confidence": 0.8,
                }
            )

        plan_payload = {
            "_benchmark_meta": {
                "provider": args.provider,
                "model": args.model,
                "latency_ms": latency_ms,
            },
            "plan": {
                "contract_path": str(docx_path),
                "playbook_id": meta["playbook_id"],
                "stance": meta["stance"],
                "author": f"{args.provider}:{args.model}",
                "initials": "LLM",
                "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "findings": findings,
            },
        }
        out_file = out_dir / f"{meta['case_id']}.json"
        out_file.write_text(json.dumps(plan_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] {meta['case_id']} -> {len(findings)} findings ({latency_ms} ms)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
