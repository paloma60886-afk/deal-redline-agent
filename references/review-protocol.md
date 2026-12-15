# Contract Review & OOXML Redlining Protocol

Follow this SOP strictly whenever reviewing a `.docx` contract or generating a `ReviewPlan` for `deal-redline`:

1. **Inspect First — Never Guess Paragraph IDs**
   - Run `deal-redline inspect <contract.docx> --out <scratch/structure.json>` first.
   - Read every paragraph (including Word table rows `T01-R01-C01-P01` used in Term Sheets) and note `heading_context`.

2. **Load Playbook & Lock Stance**
   - Read the target YAML in `references/playbooks/` (`pe_vc_ts_sha`, `commercial_saas_dpa`, or `cn_ma_spa`) via `deal-redline playbook show <id> --stance <stance>`.
   - Apply **only** rules matching the requested stance. Never fabricate regulatory citations or internal firm memos.

3. **False-Positive Guard (Safe-Harbor Check)**
   - Before flagging a clause, check whether compliant safe-harbor language is already present (e.g., `1x non-participating`, `broad-based weighted average`, `divestment rights terminate on or prior to A1 Filing`, `founder liability capped at equity value`, `strictly prohibited from training AI models`).
   - Do not flag properly drafted clauses just because a sensitive keyword (such as "liquidation", "redemption", or "AI training") appears in a prohibition or protective clause.

4. **HKEX Pre-IPO Special Rights Bright-Line Rule (`TS-04`)**
   - Under HKEX Guide for New Listing Applicants Chapter 4.2 (formerly HKEX-GL43-12):
     - Divestment / redemption rights MUST terminate **on or prior to the first formal A1 Filing** (may restore only if withdrawn/rejected/lapsed).
     - All other special rights MUST terminate **upon Listing**.
   - Any clause delaying redemption termination until Listing, or keeping special rights alive post-Listing, MUST be rated `CRITICAL`.

5. **Verbatim Anchoring & Disambiguation**
   - `quote` MUST be an exact character-for-character substring of the paragraph (table or body).
   - If a phrase appears multiple times inside one paragraph, wrap the target slice with `[[...]]` plus surrounding context words (e.g., `and [[shall terminate upon Listing]] without exception`), or use `[[]]` for insertion-only edits.

6. **Dry-Run Before Write & Mandatory Read-Back Check**
   - Always preview with `deal-redline apply <docx> --plan <plan.json> --dry-run` before writing.
   - When `--apply` runs, `io_guard.verify_redlined_docx` automatically verifies:
     - Zero `<w:t>` elements left inside `<w:del>` (must be `<w:delText>`),
     - Exact paragraph count preservation,
     - Balanced `<w:commentRangeStart>`, `<w:commentRangeEnd>`, `<w:commentReference>`, and `word/comments.xml` / `[Content_Types].xml` / `.rels` registration,
     - Automatic backup restoration if any check fails.

7. **Deliverables**
   - Output defaults to `<stem> - Redlined.docx` plus `<stem> - Redlined - Risk Matrix.md` (sorted CRITICAL → HIGH → MEDIUM → LOW).
