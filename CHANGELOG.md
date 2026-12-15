# Changelog

## [0.3.0] - 2026-12-08
### Changed (Architectural Overhaul)
- **Honest Hybrid Architecture**: Demoted regex engine (`DeterministicPlaybookReviewer`) to `RegexPreScreener` (`--mode prescreen`, advisory clues only) with backwards-compatible alias; added real `LLMPlaybookReviewer` (`src/deal_redline/review/llm_reviewer.py`, OpenAI-compatible & Gemini REST) with deterministic OOXML Anchor Guard and 1-round quote repair.
- **Agent Packet & Plan Validation**: Added `build_agent_review_packet` (`--mode packet`) and `deal-redline validate-plan` CLI subcommand measuring schema validity, OOXML anchor resolution, and `compute_surgical_metrics` (`surgical_edit_rate`, `avg_quote_coverage`).
- **Realistic Long-Contract Adversarial Benchmark**: Added `evals/generate_realistic_dataset.py` generating 4 multi-section contracts (`evals/realistic_dataset/`) with Article I definitions, cross-references, tables, and euphemistic traps; completed apples-to-apples Gemini Flash blinded comparison (`bare_llm_flash` vs `playbook_llm_agent` vs `regex_prescreener`), demonstrating 100% surgical edit rate vs 35.3% for bare LLM and 18.8% recall for regex.
- **Native Antigravity Plugin**: Added `plugin.json` and `skills/deal-redline/SKILL.md` (mirrored to root `SKILL.md`).
- **Web Workbench Upgrade**: Added `POST /api/validate-plan`, `ReviewPlan JSON` import UI, live LLM API mode, inline replacement `<textarea>` editing, and surgical-vs-override badges.
- **Tests**: Expanded suite to 19 automated `pytest` cases (`tests/test_llm_and_surgical.py`, `tests/test_eval.py`, `tests/test_web_api.py`).

## [0.2.0] - 2026-12-07
- Added `cn_ma_spa.yaml` playbook, `io_guard` unique `w:id` and `zipfile.testzip()` checks, hyperlink fallback to paragraph comment, Web UI fallback toggles, and 24-contract synthetic suite.

## [0.1.0] - 2026-12-06
- Initial release with `pe_vc_ts_sha.yaml`, `commercial_saas_dpa.yaml`, OOXML redliner, and CLI.
