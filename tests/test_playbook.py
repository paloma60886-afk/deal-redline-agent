"""Tests for Playbook schema loading, stance coverage, and validation error reporting."""

from __future__ import annotations

from pathlib import Path

import pytest

from deal_redline.core.playbook import (
    default_playbooks_dir,
    list_playbooks,
    load_playbook,
    validate_playbook_file,
)


def test_shipped_playbooks_validate_cleanly() -> None:
    pdir = default_playbooks_dir()
    yamls = sorted(pdir.glob("*.yaml"))
    assert len(yamls) >= 2
    for yp in yamls:
        ok, errs = validate_playbook_file(yp)
        assert ok, f"{yp.name} failed validation: {errs}"
        assert errs == []


def test_load_and_stance_coverage() -> None:
    pbs = list_playbooks()
    ids = {pb.playbook_id for pb in pbs}
    assert {"pe_vc_ts_sha", "commercial_saas_dpa", "cn_ma_spa"} <= ids

    for pb in pbs:
        loaded = load_playbook(pb.playbook_id)
        assert loaded.playbook_id == pb.playbook_id
        for stance in pb.supported_stances:
            applicable = [r for r in pb.rules if stance in r.applies_to_stances]
            assert len(applicable) >= 1, f"{pb.playbook_id} stance '{stance}' has no rules"


def test_invalid_playbook_detected(tmp_path: Path) -> None:
    bad_yaml = tmp_path / "bad.yaml"
    bad_yaml.write_text(
        """
playbook_id: broken
name: Broken
name_en: Broken
version: "0.1"
jurisdiction: PRC
languages: [zh]
supported_stances: [company]
rules:
  - rule_id: R1
    title: R1
    title_en: R1
    category: Test
    applies_to_stances: [unknown_stance]
    risk_level_by_stance: {}
    legal_basis: Test
    description: Test
    walk_away_redline: Test
    primary_revision_guidance: Test
    fallback_guidance: Test
    suggested_redline_zh: Test
    suggested_redline_en: Test
    fallback_redline_zh: Test
    fallback_redline_en: Test
    trigger_patterns:
      - "[unclosed("
  - rule_id: R1
    title: Dup
    title_en: Dup
    category: Test
    applies_to_stances: [company]
    risk_level_by_stance:
      company: HIGH
    legal_basis: Test
    description: Test
    walk_away_redline: Test
    primary_revision_guidance: Test
    fallback_guidance: Test
    suggested_redline_zh: Test
    suggested_redline_en: Test
    fallback_redline_zh: Test
    fallback_redline_en: Test
    trigger_patterns:
      - "ok"
""",
        encoding="utf-8",
    )
    ok, errs = validate_playbook_file(bad_yaml)
    assert not ok
    joined = "\n".join(errs)
    assert "unknown_stance" in joined
    assert "Duplicate rule_id" in joined
    assert "invalid regex" in joined


def test_missing_playbook_raises() -> None:
    with pytest.raises(FileNotFoundError):
        load_playbook("does_not_exist_xyz")
