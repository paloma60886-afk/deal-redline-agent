"""Unified CLI entrypoint for deal-redline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core.io_guard import WriteVerificationError
from .core.models import ReviewPlan
from .core.playbook import default_playbooks_dir, list_playbooks, load_playbook, validate_playbook_file
from .docx_engine.reader import extract_document_structure
from .docx_engine.redliner import apply_review_plan
from .eval.dashboard import render_eval_dashboard
from .eval.runner import run_eval_suite
from .review.engine import RegexPreScreener, build_agent_review_packet
from .review.llm_reviewer import LLMPlaybookReviewer
from .review.metrics import compute_surgical_metrics
from .web.server import create_server


def _cmd_inspect(args: argparse.Namespace) -> int:
    struct = extract_document_structure(Path(args.docx))
    payload = struct.model_dump()
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Inspected {struct.paragraph_count} paragraphs ({struct.table_count} tables) -> {out_p}")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _cmd_playbook_list(_args: argparse.Namespace) -> int:
    pbs = list_playbooks()
    if not pbs:
        print("No playbooks found.")
        return 0
    for pb in pbs:
        print(
            f"- {pb.playbook_id} (v{pb.version}): {pb.name} | stances={pb.supported_stances} | rules={len(pb.rules)}"
        )
    return 0


def _cmd_playbook_validate(args: argparse.Namespace) -> int:
    p = Path(args.path)
    ok, errs = validate_playbook_file(p)
    if ok:
        pb = load_playbook(p)
        print(f"VALID: {p} ({pb.playbook_id}, {len(pb.rules)} rules, stances={pb.supported_stances})")
        return 0
    print(f"INVALID: {p}", file=sys.stderr)
    for e in errs:
        print(f"  - {e}", file=sys.stderr)
    return 1


def _cmd_playbook_show(args: argparse.Namespace) -> int:
    pb = load_playbook(args.id)
    rules = pb.rules
    if args.stance:
        if args.stance not in pb.supported_stances:
            print(f"Unsupported stance '{args.stance}'. Supported: {pb.supported_stances}", file=sys.stderr)
            return 1
        rules = [r for r in pb.rules if args.stance in r.applies_to_stances]
    print(f"{pb.playbook_id} v{pb.version} — {pb.name} ({pb.name_en})")
    print(f"Jurisdiction: {pb.jurisdiction} | Stances: {pb.supported_stances}")
    for r in rules:
        risk = r.risk_level_by_stance.get(args.stance, r.risk_level_by_stance) if args.stance else r.risk_level_by_stance
        print(f"  [{r.rule_id}] {r.title} | risk={risk} | stances={r.applies_to_stances}")
    return 0


def _cmd_review(args: argparse.Namespace) -> int:
    struct = extract_document_structure(Path(args.docx))
    pb = load_playbook(args.playbook)

    if args.mode == "packet":
        payload = build_agent_review_packet(struct, pb, args.stance, include_prescreen=True)
        if args.out:
            out_p = Path(args.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            print(
                f"Prepared Agent review packet ({len(payload['active_rules'])} rules, "
                f"{len(payload['paragraphs'])} paras, {len(payload['prescreen_clues'])} regex clues) -> {out_p}"
            )
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if args.mode == "llm":
        reviewer = LLMPlaybookReviewer(
            provider=args.provider,
            model=args.model,
            api_key=args.api_key,
            base_url=args.base_url,
        )
        plan = reviewer.review(
            struct,
            pb,
            args.stance,
            author=args.author if args.author != "Playbook Agent" else None,
            initials=args.initials,
        )
    else:
        print(
            "[Notice] Running offline regex pre-screener (advisory clues only). "
            "For real contracts, use `--mode llm` or `--mode packet` with an Agent.",
            file=sys.stderr,
        )
        plan = RegexPreScreener().review(
            struct,
            pb,
            args.stance,
            author=args.author,
            initials=args.initials,
        )

    payload = plan.model_dump()
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Review complete ({args.mode}): {len(plan.findings)} findings -> {out_p}")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def _cmd_validate_plan(args: argparse.Namespace) -> int:
    docx_path = Path(args.docx)
    struct = extract_document_structure(docx_path)
    raw = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    plan_obj = raw["plan"] if isinstance(raw, dict) and isinstance(raw.get("plan"), dict) else raw
    plan = ReviewPlan.model_validate(plan_obj)

    dry_res = apply_review_plan(docx_path=docx_path, plan=plan, dry_run=True)
    surgical = compute_surgical_metrics(struct, plan)

    out = {
        "valid_schema": True,
        "finding_count": len(plan.findings),
        "anchor_resolved": dry_res.resolved_count,
        "anchor_unresolved": dry_res.unresolved_count,
        "surgical_edit_rate": surgical["surgical_edit_rate"],
        "avg_quote_coverage": surgical["avg_quote_coverage"],
        "whole_para_overrides": surgical["whole_para_overrides"],
        "errors": dry_res.errors,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if dry_res.unresolved_count == 0 else 1


def _cmd_apply(args: argparse.Namespace) -> int:
    plan_data = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    plan = ReviewPlan.model_validate(plan_data)
    dry_run = not args.apply
    res = apply_review_plan(
        docx_path=Path(args.docx),
        plan=plan,
        output_path=Path(args.out) if args.out else None,
        dry_run=dry_run,
        in_place=args.in_place,
        write_risk_matrix=not args.no_risk_matrix,
    )
    print(
        json.dumps(
            {
                "dry_run": res.dry_run,
                "applied": res.applied,
                "output_path": res.output_path,
                "risk_matrix_path": res.risk_matrix_path,
                "backup_path": res.backup_path,
                "resolved_count": res.resolved_count,
                "unresolved_count": res.unresolved_count,
                "errors": res.errors,
                "verification": res.verification.model_dump() if res.verification else None,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _parse_compare_specs(specs: list[str] | None) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for item in specs or []:
        if "=" not in item:
            raise ValueError(f"Invalid --compare format '{item}'; expected LABEL=DIR")
        label, raw_dir = item.split("=", 1)
        label = label.strip()
        if not label:
            raise ValueError(f"Empty label in --compare '{item}'")
        out[label] = Path(raw_dir.strip())
    return out


def _cmd_eval(args: argparse.Namespace) -> int:
    dataset_dir = Path(args.dataset)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    eval_json = out_dir / "latest_eval.json"
    eval_html = out_dir / "eval_dashboard.html"
    external_systems = _parse_compare_specs(args.compare)
    summary = run_eval_suite(
        dataset_dir,
        output_json=eval_json,
        external_systems=external_systems or None,
    )
    render_eval_dashboard(eval_json, eval_html)
    print(f"Evaluated {summary['dataset_count']} contracts:")
    for sys_key, sys_data in summary["systems"].items():
        ov = sys_data["overall"]
        print(
            f"  {sys_key:<20}: F1={ov['f1']:.4f}, Precision={ov['precision']:.4f}, "
            f"Recall={ov['recall']:.4f}, Decoy_FPR={ov['decoy_fp_rate']:.4f}, "
            f"Surgical_Rate={ov['surgical_edit_rate']:.4f}, Anchor_Rate={ov['anchor_resolution_rate']:.4f}"
        )
    print(f"  JSON Report     : {eval_json}")
    print(f"  HTML Dashboard  : {eval_html}")
    return 0


def _cmd_web(args: argparse.Namespace) -> int:
    srv = create_server(host=args.host, port=args.port, playbooks_dir=default_playbooks_dir())
    print(f"Deal Redline Demo UI running on http://{args.host}:{args.port} (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down web server.")
    finally:
        srv.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="deal-redline", description="Playbook-driven Legal Redline & Eval CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ins = sub.add_parser("inspect", help="Extract structured paragraphs and tables from .docx")
    p_ins.add_argument("docx", help="Path to source .docx")
    p_ins.add_argument("--out", help="Write JSON structure to path")
    p_ins.set_defaults(func=_cmd_inspect)

    p_pb = sub.add_parser("playbook", help="List, inspect, or validate Playbooks")
    pb_sub = p_pb.add_subparsers(dest="pb_cmd", required=True)
    pb_list = pb_sub.add_parser("list", help="List available playbooks")
    pb_list.set_defaults(func=_cmd_playbook_list)
    pb_val = pb_sub.add_parser("validate", help="Validate a YAML playbook file")
    pb_val.add_argument("path", help="Path to YAML playbook")
    pb_val.set_defaults(func=_cmd_playbook_validate)
    pb_show = pb_sub.add_parser("show", help="Show rules of a playbook")
    pb_show.add_argument("id", help="Playbook ID or YAML path")
    pb_show.add_argument("--stance", help="Filter rules by stance")
    pb_show.set_defaults(func=_cmd_playbook_show)

    p_rev = sub.add_parser("review", help="Run contract review (prescreen, LLM API, or Agent packet)")
    p_rev.add_argument("docx", help="Path to source .docx")
    p_rev.add_argument("-p", "--playbook", required=True, help="Playbook ID or path")
    p_rev.add_argument("-s", "--stance", required=True, help="Stance (e.g., company, customer, buyer)")
    p_rev.add_argument(
        "--mode",
        choices=["prescreen", "llm", "packet"],
        default="prescreen",
        help="prescreen=offline regex clues; llm=live LLM API; packet=export Agent JSON packet",
    )
    p_rev.add_argument("--provider", choices=["openai", "gemini"], default="openai", help="LLM provider for --mode llm")
    p_rev.add_argument("--model", default="gpt-4o-mini", help="Model name for --mode llm")
    p_rev.add_argument("--base-url", help="Custom OpenAI-compatible base URL")
    p_rev.add_argument("--api-key", help="API key override (defaults to env OPENAI_API_KEY / GEMINI_API_KEY)")
    p_rev.add_argument("--author", default="Playbook Agent", help="Word comment/track-changes author")
    p_rev.add_argument("--initials", default="PA", help="Word comment/track-changes author initials")
    p_rev.add_argument("--out", help="Write ReviewPlan / Packet JSON to file")
    p_rev.set_defaults(func=_cmd_review)

    p_valp = sub.add_parser("validate-plan", help="Validate ReviewPlan JSON schema, OOXML anchors, and surgical metrics")
    p_valp.add_argument("docx", help="Path to source .docx")
    p_valp.add_argument("--plan", required=True, help="Path to ReviewPlan JSON")
    p_valp.set_defaults(func=_cmd_validate_plan)

    p_app = sub.add_parser("apply", help="Apply ReviewPlan JSON to .docx with OOXML Track Changes & Comments")
    p_app.add_argument("docx", help="Path to source .docx")
    p_app.add_argument("--plan", required=True, help="Path to ReviewPlan JSON")
    p_app.add_argument("--out", help="Output .docx path (default: '<stem> - Redlined.docx')")
    mode_grp = p_app.add_mutually_exclusive_group()
    mode_grp.add_argument("--dry-run", action="store_true", help="Preview anchors without writing (default)")
    mode_grp.add_argument("--apply", action="store_true", help="Write redlined .docx and verify OOXML")
    p_app.add_argument("--in-place", action="store_true", help="Overwrite source .docx (auto-backups first)")
    p_app.add_argument("--no-risk-matrix", action="store_true", help="Skip generating Risk Matrix .md")
    p_app.set_defaults(func=_cmd_apply)

    p_ev = sub.add_parser("eval", help="Run benchmark evaluation suite and build HTML dashboard")
    p_ev.add_argument("--dataset", default="evals/dataset", help="Dataset directory")
    p_ev.add_argument("--out-dir", default="evals/reports", help="Output reports directory")
    p_ev.add_argument(
        "--compare",
        action="append",
        help="Compare external ReviewPlan dir in LABEL=DIR format (repeatable)",
    )
    p_ev.set_defaults(func=_cmd_eval)

    p_web = sub.add_parser("web", help="Launch local interactive web demo")
    p_web.add_argument("--host", default="127.0.0.1", help="Bind host")
    p_web.add_argument("--port", type=int, default=8765, help="Bind port")
    p_web.set_defaults(func=_cmd_web)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (FileNotFoundError, ValueError, WriteVerificationError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
