"""Tests for synthetic benchmark generation, evaluation metrics, and HTML dashboard rendering."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from deal_redline.eval.dashboard import render_eval_dashboard
from deal_redline.eval.runner import run_eval_suite


def _load_generator():
    gen_path = Path(__file__).resolve().parents[1] / "evals" / "generate_dataset.py"
    spec = importlib.util.spec_from_file_location("generate_dataset", gen_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_eval_suite_and_dashboard_end_to_end(tmp_path: Path) -> None:
    gen = _load_generator()
    dataset_dir = tmp_path / "dataset"
    files = gen.generate_all(dataset_dir)
    assert len(files) == 24

    eval_json = tmp_path / "reports" / "latest_eval.json"
    eval_html = tmp_path / "reports" / "eval_dashboard.html"

    # Also test external system comparison (--compare / external_systems)
    ext_dir = tmp_path / "ext_plans"
    ext_dir.mkdir(parents=True, exist_ok=True)
    summary = run_eval_suite(
        dataset_dir,
        output_json=eval_json,
        external_systems={"mock_llm": ext_dir},
    )
    assert eval_json.is_file()
    assert summary["dataset_count"] == 24
    assert "mock_llm" in summary["systems"]

    pb_ov = summary["systems"]["regex_prescreener"]["overall"]
    bs_ov = summary["systems"]["naive_baseline"]["overall"]

    assert pb_ov["f1"] >= 0.98
    assert pb_ov["critical_recall"] >= 0.98
    assert pb_ov["decoy_fp_rate"] <= 0.05
    assert pb_ov["anchor_resolution_rate"] == 1.0
    assert pb_ov["f1"] > bs_ov["f1"]
    assert pb_ov["decoy_fp_rate"] < bs_ov["decoy_fp_rate"]

    out_html = render_eval_dashboard(eval_json, eval_html)
    assert out_html.is_file()
    html_text = out_html.read_text(encoding="utf-8")
    assert "Deal Redline Agent" in html_text
    assert "regex_prescreener" in html_text
    assert "naive_baseline" in html_text
    assert "mock_llm" in html_text


def test_realistic_dataset_generation_and_eval(tmp_path: Path) -> None:
    gen_path = Path(__file__).resolve().parents[1] / "evals" / "generate_realistic_dataset.py"
    spec = importlib.util.spec_from_file_location("generate_realistic_dataset", gen_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    r_dir = tmp_path / "realistic_dataset"
    files = mod.generate_all(r_dir)
    assert len(files) == 4

    summary = run_eval_suite(r_dir)
    assert summary["dataset_count"] == 4
    rx_ov = summary["systems"]["regex_prescreener"]["overall"]
    assert "surgical_edit_rate" in rx_ov
    assert rx_ov["recall"] < 0.5  # Honest check: indirect traps defeat naive regex
