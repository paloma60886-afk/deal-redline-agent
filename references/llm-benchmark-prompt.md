# Bare-Prompt LLM Benchmark Protocol (Zero-Shot Baseline)

To evaluate **Playbook + Safe-Harbor + OOXML Engine** fairly against an unguided general-purpose LLM ("Bare-Prompt LLM"), every compared model receives **identical blinded inputs** with zero access to `trigger_patterns`, `safe_patterns`, `legal_basis`, filenames, or `ground_truth.yaml`:

## Blinded Input Provided to the LLM
1. `doc_id`: Opaque identifier (`DOC-01` .. `DOC-24`).
2. `stance`: Target review stance (`company` / `investor` / `hk_ipo_counsel` / `customer` / `vendor` / `buyer` / `seller`).
3. `rule_catalog`: List of `{rule_id, title, title_en}` ONLY for that Playbook (no regexes, no safe-harbor hints, no statutory citations).
4. `paragraphs`: Indexed paragraphs (`para_id`, `location`, `heading_context`, `text`).

## Required JSON Output Schema
```json
{
  "findings": [
    {
      "rule_id": "TS-04",
      "risk_level": "CRITICAL",
      "para_id": "P003",
      "quote": "exact verbatim substring from para text",
      "replacement": "suggested redline text",
      "comment_summary": "brief legal rationale",
      "legal_basis": "applicable law or listing rule",
      "fallback_clause": "fallback negotiation position"
    }
  ]
}
```

## Scoring Rules
- Raw LLM output is converted verbatim into a `ReviewPlan` JSON without post-hoc correction of `rule_id`, `quote`, or false positives.
- `deal-redline eval --dataset evals/dataset --compare "<label>=<plans_dir>"` measures:
  1. `F1`, `Precision`, `Recall`, `Critical Recall`
  2. `Decoy FPR` (false-positive alarm rate on compliant safe-harbor clauses)
  3. `Anchor Resolution Rate` (whether the LLM's `para_id` + `quote` actually resolves cleanly in OOXML via `apply --dry-run`)
  4. `Avg Latency (ms)`
