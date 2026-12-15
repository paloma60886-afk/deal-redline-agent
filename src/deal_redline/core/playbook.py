"""Playbook YAML loading, discovery, and schema/regex validation."""

from __future__ import annotations

import os
import re
from pathlib import Path

import yaml
from pydantic import ValidationError

from .models import Playbook


def default_playbooks_dir() -> Path:
    """Resolve the built-in playbooks directory cleanly across editable/installed modes."""
    env_dir = os.environ.get("DEAL_REDLINE_PLAYBOOKS_DIR")
    if env_dir:
        candidate = Path(env_dir)
        if candidate.is_dir():
            return candidate

    # <repo_root>/src/deal_redline/core/playbook.py -> <repo_root>/references/playbooks
    repo_candidate = Path(__file__).resolve().parents[3] / "references" / "playbooks"
    if repo_candidate.is_dir():
        return repo_candidate

    cwd_candidate = Path.cwd() / "references" / "playbooks"
    if cwd_candidate.is_dir():
        return cwd_candidate

    return repo_candidate


def _load_yaml_dict(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Playbook YAML must be a mapping at top level: {path}")
    return data


def load_playbook(path_or_id: str | Path, playbooks_dir: Path | None = None) -> Playbook:
    """Load a Playbook by file path or by playbook_id."""
    candidate = Path(path_or_id)
    if candidate.is_file():
        return Playbook.model_validate(_load_yaml_dict(candidate))

    pdir = playbooks_dir or default_playbooks_dir()
    if not pdir.is_dir():
        raise FileNotFoundError(f"Playbooks directory not found: {pdir}")

    key = str(path_or_id).strip()
    for ext in (".yaml", ".yml"):
        direct = pdir / f"{key}{ext}"
        if direct.is_file():
            pb = Playbook.model_validate(_load_yaml_dict(direct))
            if pb.playbook_id == key or direct.stem == key:
                return pb

    for yaml_path in sorted(list(pdir.glob("*.yaml")) + list(pdir.glob("*.yml"))):
        pb = Playbook.model_validate(_load_yaml_dict(yaml_path))
        if pb.playbook_id == key:
            return pb

    raise FileNotFoundError(f"Playbook '{path_or_id}' not found in {pdir}")


def list_playbooks(playbooks_dir: Path | None = None) -> list[Playbook]:
    """Load and return all valid playbooks in the playbooks directory."""
    pdir = playbooks_dir or default_playbooks_dir()
    if not pdir.is_dir():
        return []
    playbooks: list[Playbook] = []
    for yaml_path in sorted(list(pdir.glob("*.yaml")) + list(pdir.glob("*.yml"))):
        playbooks.append(Playbook.model_validate(_load_yaml_dict(yaml_path)))
    return playbooks


def validate_playbook_file(path: Path) -> tuple[bool, list[str]]:
    """Validate YAML structure, Pydantic schema, stance consistency, and regex compilation."""
    errors: list[str] = []
    if not path.is_file():
        return False, [f"File does not exist: {path}"]

    try:
        raw = _load_yaml_dict(path)
    except Exception as exc:
        return False, [f"YAML parse error: {exc}"]

    try:
        pb = Playbook.model_validate(raw)
    except ValidationError as exc:
        for err in exc.errors():
            loc = ".".join(str(x) for x in err["loc"])
            errors.append(f"Schema error at '{loc}': {err['msg']}")
        return False, errors

    seen_ids: set[str] = set()
    supported = set(pb.supported_stances)

    for rule in pb.rules:
        if rule.rule_id in seen_ids:
            errors.append(f"Duplicate rule_id: {rule.rule_id}")
        seen_ids.add(rule.rule_id)

        for stance in rule.applies_to_stances:
            if stance not in supported:
                errors.append(
                    f"Rule {rule.rule_id}: stance '{stance}' not in supported_stances {sorted(supported)}"
                )
            if stance not in rule.risk_level_by_stance:
                errors.append(
                    f"Rule {rule.rule_id}: missing risk_level_by_stance entry for '{stance}'"
                )

        for field_name, patterns in (
            ("trigger_patterns", rule.trigger_patterns),
            ("safe_patterns", rule.safe_patterns),
            ("requires_any_context", rule.requires_any_context),
        ):
            for idx, pat in enumerate(patterns):
                try:
                    re.compile(pat, re.IGNORECASE | re.DOTALL)
                except re.error as exc:
                    errors.append(
                        f"Rule {rule.rule_id} {field_name}[{idx}] invalid regex {pat!r}: {exc}"
                    )

    return len(errors) == 0, errors
