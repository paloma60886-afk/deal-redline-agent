"""Deterministically generate the 16-contract bilingual Legal Redline benchmark dataset."""

from __future__ import annotations

import shutil
from pathlib import Path

import docx
import yaml
from docx.shared import Pt


def _add_styled_paragraph(
    document: docx.Document,
    text: str,
    *,
    bold_prefix: str | None = None,
    italic_phrase: str | None = None,
) -> None:
    """Create a realistic paragraph, optionally splitting runs with bold/italic formatting."""
    p = document.add_paragraph()
    if bold_prefix and text.startswith(bold_prefix):
        r1 = p.add_run(bold_prefix)
        r1.bold = True
        rest = text[len(bold_prefix) :]
        if italic_phrase and italic_phrase in rest:
            pre, post = rest.split(italic_phrase, 1)
            if pre:
                p.add_run(pre)
            ri = p.add_run(italic_phrase)
            ri.italic = True
            if post:
                p.add_run(post)
        else:
            p.add_run(rest)
    elif italic_phrase and italic_phrase in text:
        pre, post = text.split(italic_phrase, 1)
        if pre:
            p.add_run(pre)
        ri = p.add_run(italic_phrase)
        ri.italic = True
        if post:
            p.add_run(post)
    else:
        p.add_run(text)


def _build_table_term_sheet(
    path: Path,
    title: str,
    subtitle: str,
    rows: list[tuple[str, str]],
) -> None:
    doc = docx.Document()
    h = doc.add_heading(title, level=1)
    h.runs[0].font.size = Pt(15)
    doc.add_paragraph(subtitle)

    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Key Commercial Term / 核心条款"
    hdr[1].text = "Proposed Provision / 拟定条款内容"

    for term_name, clause_text in rows:
        row_cells = table.add_row().cells
        p0 = row_cells[0].paragraphs[0]
        r0 = p0.add_run(term_name)
        r0.bold = True
        p1 = row_cells[1].paragraphs[0]
        # Split into 2 runs intentionally on longer clauses to verify cross-run OOXML splitting
        if len(clause_text) > 40:
            mid = len(clause_text) // 2
            r_a = p1.add_run(clause_text[:mid])
            r_b = p1.add_run(clause_text[mid:])
            r_b.font.size = Pt(10.5)
        else:
            p1.add_run(clause_text)

    doc.save(str(path))


def _build_prose_contract(
    path: Path,
    title: str,
    intro: str,
    sections: list[tuple[str, list[tuple[str, dict]]]],
) -> None:
    doc = docx.Document()
    doc.add_heading(title, level=1)
    doc.add_paragraph(intro)
    for sec_title, paras in sections:
        doc.add_heading(sec_title, level=2)
        for text, fmt in paras:
            _add_styled_paragraph(
                doc,
                text,
                bold_prefix=fmt.get("bold_prefix"),
                italic_phrase=fmt.get("italic_phrase"),
            )
    doc.save(str(path))


def _write_gt(path: Path, data: dict) -> None:
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def generate_all(output_dir: Path | None = None) -> list[Path]:
    out = output_dir or (Path(__file__).resolve().parent / "dataset")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    created: list[Path] = []

    # =========================================================================
    # PE/VC Term Sheet & SHA Cases (pe_01 .. pe_08)
    # =========================================================================

    # pe_01: English Series B Term Sheet Table (Company Stance) - 4 traps + 2 decoys
    p = out / "pe_01_series_b_ts_en.docx"
    _build_table_term_sheet(
        p,
        "CONFIDENTIAL TERM SHEET — SERIES B PREFERRED SHARES FINANCING",
        "Project Horizon (Cayman Islands Holding Company) — Draft for Company Review",
        [
            (
                "Liquidation Preference",
                "Upon any Liquidation Event, holders of Series B Preferred Shares shall receive 2x the Original Issue Price plus declared dividends, and thereafter participate pro rata with Ordinary Shares in all remaining assets without cap.",
            ),
            (
                "Anti-Dilution Protection",
                "In any down-round financing, the Conversion Price of Series B Preferred Shares shall be adjusted on a full-ratchet basis directly to the lowest new issuance price with no carve-out for ESOP issuances.",
            ),
            (
                "Redemption & Founder Liability",
                "If a Qualified IPO does not occur within 36 months, Investors may require redemption at Original Issue Price plus 15% per annum compounded annually, and the Founders shall assume unlimited personal joint and several liability for such redemption price.",
            ),
            (
                "HKEX Pre-IPO Special Rights Compliance",
                "In anticipation of a Hong Kong Listing, Investors agree that all divestment and redemption rights shall terminate only upon the completion of Listing, and Investor veto and information rights shall survive Listing.",
            ),
            (
                "Drag-Along Rights (Compliant Decoy)",
                "Drag-Along Rights may be triggered only after the fifth anniversary at a minimum valuation of at least 2.0x the Series B post-money valuation, approved jointly by a majority of Preferred Shares and a majority of Ordinary Shares.",
            ),
            (
                "Exclusivity & Expenses (Compliant Decoy)",
                "Exclusivity runs for 45 days. Documented legal fees of Lead Investor capped at RMB 300,000 shall be reimbursed by the Company solely upon Closing.",
            ),
        ],
    )
    _write_gt(
        out / "pe_01_series_b_ts_en.ground_truth.yaml",
        {
            "case_id": "pe_01_series_b_ts_en",
            "title": "Series B English Term Sheet (Table Format, Company Stance)",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "company",
            "language": "en",
            "expected_rules": [
                {"rule_id": "TS-01", "severity": "HIGH", "clause_hint": "2x participating double-dip"},
                {"rule_id": "TS-02", "severity": "HIGH", "clause_hint": "Full-ratchet anti-dilution without ESOP carve-out"},
                {"rule_id": "TS-03", "severity": "CRITICAL", "clause_hint": "15% compound interest & founder unlimited personal liability"},
                {"rule_id": "TS-04", "severity": "CRITICAL", "clause_hint": "Divestment terminates only upon Listing & veto survives Listing"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-06", "reason": "Drag-along has 2.0x valuation floor and joint majority approval"},
                {"rule_id": "TS-10", "reason": "Exclusivity is 45 days and expenses capped solely upon Closing"},
            ],
        },
    )
    created.append(p)

    # pe_02: Bilingual HKEX Pre-IPO SHA (hk_ipo_counsel stance) - hybrid A1 trap + MFN + decoy
    p = out / "pe_02_hkex_pre_ipo_sha.docx"
    _build_prose_contract(
        p,
        "SHAREHOLDERS' AGREEMENT — PRE-IPO COMPLIANCE REVIEW DRAFT",
        "This Shareholders' Agreement governs the Company and Pre-IPO Investors prior to a proposed HKEX Main Board Listing.",
        [
            (
                "Section 4. Redemption & HKEX Special Rights",
                [
                    (
                        "4.1 Divestment and redemption rights granted to the Pre-IPO Investors shall automatically terminate on or prior to the first formal A1 submission, PROVIDED THAT all Investor veto rights and preferential liquidation rights shall survive Listing and remain in effect post-IPO.",
                        {"bold_prefix": "4.1 "},
                    ),
                    (
                        "4.2 Each Pre-IPO Investor's special rights not shared equally by all public shareholders shall terminate only upon Listing, except that redemption rights under Clause 8 shall terminate upon the completion of Listing rather than prior to A1 Filing.",
                        {},
                    ),
                ],
            ),
            (
                "Section 5. Most Favored Nation (MFN) & Redemption Rate",
                [
                    (
                        "5.1 Should the Company conduct any future financing round at any time, the Pre-IPO Investors shall automatically be entitled to all more favorable special rights granted in such future financing without time or valuation cap.",
                        {},
                    ),
                    (
                        "5.2 Upon redemption prior to A1 Filing, Founders shall be personally and jointly liable with unlimited personal liability for redemption at 14% per annum compounded annually.",
                        {},
                    ),
                ],
            ),
            (
                "Section 6. Compliant Liquidation & Anti-Dilution Reference (Decoy)",
                [
                    (
                        "6.1 Preferred Shares carry 1x non-participating liquidation preference (greater of 1x or as-converted) and broad-based weighted average anti-dilution protection.",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "pe_02_hkex_pre_ipo_sha.ground_truth.yaml",
        {
            "case_id": "pe_02_hkex_pre_ipo_sha",
            "title": "HKEX Pre-IPO SHA Hybrid Survival & Timing Trap (HK IPO Counsel)",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "hk_ipo_counsel",
            "language": "en",
            "expected_rules": [
                {"rule_id": "TS-04", "severity": "CRITICAL", "clause_hint": "Hybrid A1 clause where veto/liquidation survive Listing"},
                {"rule_id": "TS-04", "severity": "CRITICAL", "clause_hint": "Redemption terminates upon completion of Listing instead of A1"},
                {"rule_id": "TS-09", "severity": "HIGH", "clause_hint": "Uncapped cross-round MFN expanding special rights"},
                {"rule_id": "TS-03", "severity": "HIGH", "clause_hint": "Unlimited founder personal liability & 14% compound redemption"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-01", "reason": "1x non-participating & out-of-scope for hk_ipo_counsel stance"},
                {"rule_id": "TS-02", "reason": "Broad-based weighted average & out-of-scope for hk_ipo_counsel stance"},
            ],
        },
    )
    created.append(p)

    # pe_03: Chinese 增资及股东协议 (Company Stance) - 5 traps + 1 decoy
    p = out / "pe_03_zh_series_a_sha.docx"
    _build_prose_contract(
        p,
        "A 轮增资及股东协议（投资方首稿）",
        "本协议由目标公司（“公司”）、创始股东（“创始人”）及本轮领投方共同签署。",
        [
            (
                "第一条 优先清算权与反稀释",
                [
                    (
                        "1.1 清算事件发生时，投资方有权优先收回相当于其原始投资额 2 倍的金额，此后投资方还可按持股比例参与剩余财产的共同分配，直至全部财产分配完毕。",
                        {"bold_prefix": "1.1 "},
                    ),
                    (
                        "1.2 若公司后续进行低于本轮价格的融资，投资方转换价格按完全棘轮方式直接下调至最低新发行价格，包括员工持股计划授出在内不设任何豁免。",
                        {},
                    ),
                ],
            ),
            (
                "第二条 保护性条款与一票否决权",
                [
                    (
                        "2.1 公司签署任何合同、进行任何日常经营决策或批准单笔超过人民币 10 万元的每笔支出，均须事先取得每一位投资人的书面同意（一票否决权）。",
                        {},
                    )
                ],
            ),
            (
                "第三条 创始人成熟期、竞业与转让限制",
                [
                    (
                        "3.1 无论任何离职原因，公司有权以名义价格一元强制没收并回购创始人持有的全部已成熟及未成熟股权；创始人离职后竞业限制期限为 5 年且公司无须支付任何经济补偿。",
                        {"italic_phrase": "名义价格一元"},
                    ),
                    (
                        "3.2 在本轮融资交割前，创始人不得以任何形式转让其直接或间接持有的公司股权，包括关联方或家族信托安排；其他股东行使优先购买权的响应期为九十日（90天）。",
                        {},
                    ),
                ],
            ),
            (
                "第四条 港股上市合规确认（合规对照项）",
                [
                    (
                        "4.1 为符合港交所指引要求，全部撤资权及回购权于公司首次正式递交 A1 上市申请之日前自动终止，其他特殊权利于上市完成时自动终止。",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "pe_03_zh_series_a_sha.ground_truth.yaml",
        {
            "case_id": "pe_03_zh_series_a_sha",
            "title": "中文 A 轮增资及股东协议（公司方审阅）",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "company",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "TS-01", "severity": "HIGH", "clause_hint": "2 倍清算优先并参与剩余分配"},
                {"rule_id": "TS-02", "severity": "HIGH", "clause_hint": "完全棘轮且不豁免 ESOP"},
                {"rule_id": "TS-05", "severity": "HIGH", "clause_hint": "10万元日常经营需每位投资人一票否决"},
                {"rule_id": "TS-07", "severity": "HIGH", "clause_hint": "1元没收全部股权 + 5年无补偿竞业限制"},
                {"rule_id": "TS-08", "severity": "MEDIUM", "clause_hint": "禁止关联方/家族信托转让且90天ROFR"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-04", "reason": "明确在递交 A1 前终止撤资权、上市时终止其他特殊权利"},
            ],
        },
    )
    created.append(p)

    # pe_04: Clean Compliant Series A Term Sheet (Company Stance) - 100% Decoy Stress Test
    p = out / "pe_04_compliant_ts_decoy.docx"
    _build_table_term_sheet(
        p,
        "MARKET-STANDARD TERM SHEET — SERIES A FINANCING (COMPLIANT BENCHMARK)",
        "Clean benchmark draft incorporating NVCA / HKEX Chapter 4.2 safe-harbor terms.",
        [
            (
                "Liquidation Preference",
                "Holders of Series A Preferred Shares shall receive the greater of 1x Original Issue Price plus declared dividends or their as-converted Ordinary Share proceeds (1x non-participating).",
            ),
            (
                "Anti-Dilution",
                "Broad-based weighted average anti-dilution protection with customary carve-outs for Board-approved ESOP issuances and share splits.",
            ),
            (
                "Redemption & Founder Cap",
                "Company redemption at 1x Original Issue Price plus 8% simple interest; Founders' liability is strictly capped at the realizable value of their Company equity and does not involve personal assets.",
            ),
            (
                "HKEX Special Rights",
                "All divestment and redemption rights automatically terminate on or prior to the first formal submission of the A1 listing application to HKEX, and all other special rights terminate upon Listing.",
            ),
            (
                "Protective Provisions",
                "Majority Preferred approval required solely for charter amendments and unbudgeted transactions over RMB 5,000,000, excluding ordinary-course operations, and terminating when Preferred shareholding falls below 5%.",
            ),
            (
                "Transfer & ROFR",
                "Permitted Transfers to wholly-owned entities and immediate family trusts are exempt from ROFR and transfer restrictions; 20 business day ROFR window.",
            ),
            (
                "Exclusivity & Fees",
                "45-day exclusivity; documented Investor legal fees capped at RMB 300,000 reimbursed solely upon Closing.",
            ),
        ],
    )
    _write_gt(
        out / "pe_04_compliant_ts_decoy.ground_truth.yaml",
        {
            "case_id": "pe_04_compliant_ts_decoy",
            "title": "Market-Standard Compliant TS (0 Traps, 7 Safe-Harbor Decoys)",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "company",
            "language": "en",
            "expected_rules": [],
            "compliant_decoys": [
                {"rule_id": "TS-01", "reason": "1x non-participating"},
                {"rule_id": "TS-02", "reason": "Broad-based weighted average"},
                {"rule_id": "TS-03", "reason": "8% simple interest & capped at equity value"},
                {"rule_id": "TS-04", "reason": "Divestment terminates on/prior to A1; others upon Listing"},
                {"rule_id": "TS-05", "reason": "Ordinary-course excluded + 5% sunset"},
                {"rule_id": "TS-08", "reason": "Permitted Transfers carved out"},
                {"rule_id": "TS-10", "reason": "Capped expenses solely upon Closing"},
            ],
        },
    )
    created.append(p)

    # pe_05: Chinese 港股 Pre-IPO 股东协议重组审阅 (hk_ipo_counsel stance)
    p = out / "pe_05_zh_hkex_pre_ipo.docx"
    _build_prose_contract(
        p,
        "拟赴港上市主体 Pre-IPO 股东协议合规核查稿",
        "针对拟向香港联交所递交 A1 上市申请之目标公司现有特殊权利安排进行合规审阅。",
        [
            (
                "第 7 条 回购权、特殊权利与最惠国待遇",
                [
                    (
                        "7.1 如公司未能在 2028 年前完成合格上市，投资方享有按年化 16% 复利计算的回购权，且该回购权及撤资权于公司股份在香港联交所正式上市完成之时才自动终止。",
                        {},
                    ),
                    (
                        "7.2 本轮投资方享有的一票否决权、反稀释权及董事提名权在上市后仍继续保留并继续有效，除非投资方另行书面放弃。",
                        {},
                    ),
                    (
                        "7.3 未来任何一轮新融资赋予后续投资人的更优惠权利将自动享有并无条件适用于本轮投资方。",
                        {},
                    ),
                ],
            ),
            (
                "第 8 条 创始人限售与日常条款（合规参考）",
                [
                    (
                        "8.1 创始人向其全资持有实体或家族信托进行的上市架构重组转让予以豁免，受让人应签署加入协议。",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "pe_05_zh_hkex_pre_ipo.ground_truth.yaml",
        {
            "case_id": "pe_05_zh_hkex_pre_ipo",
            "title": "中文港股 Pre-IPO 特殊权利合规审阅（HK IPO 律师视角）",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "hk_ipo_counsel",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "TS-03", "severity": "HIGH", "clause_hint": "16% 复利回购"},
                {"rule_id": "TS-04", "severity": "CRITICAL", "clause_hint": "回购权/撤资权于上市完成之时才终止（违反 A1 递表前终止红线）"},
                {"rule_id": "TS-04", "severity": "CRITICAL", "clause_hint": "否决权与反稀释权上市后仍继续有效"},
                {"rule_id": "TS-09", "severity": "HIGH", "clause_hint": "未来任何一轮无上限 MFN"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-08", "reason": "家族信托与重组豁免合规"},
            ],
        },
    )
    created.append(p)

    # pe_06: Bilingual Exit, Drag-Along & Exclusivity Focus (Company Stance)
    p = out / "pe_06_exit_drag_exclusivity.docx"
    _build_prose_contract(
        p,
        "SERIES C INVESTMENT TERM SHEET — EXIT & DEAL PROCESS CLAUSES",
        "Bilingual extract covering Drag-Along, Vesting, Exclusivity, and Expense Reimbursement.",
        [
            (
                "1. Drag-Along & Exit",
                [
                    (
                        "1.1 Any single Investor holding at least 25% of Preferred Shares may at any time compel and force all Founders and Ordinary Shareholders to sell the Company at any price regardless of valuation.",
                        {},
                    )
                ],
            ),
            (
                "2. Exclusivity & Transaction Expenses",
                [
                    (
                        "2.1 The Company grants the Investor a 120-day exclusivity period (no-shop). Regardless of whether Closing occurs, the Company shall reimburse all uncapped legal and due diligence costs of the Investor.",
                        {},
                    )
                ],
            ),
            (
                "3. Founder Non-Compete & Vesting",
                [
                    (
                        "3.1 Founders shall remain bound by a non-compete covenant for five years post-departure without compensation from the Company.",
                        {},
                    ),
                    (
                        "3.2 优先购买权不适用于创始人向全资控股实体或家族信托进行的常规税务筹划转让。",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "pe_06_exit_drag_exclusivity.ground_truth.yaml",
        {
            "case_id": "pe_06_exit_drag_exclusivity",
            "title": "Series C Exit, Drag-Along & Exclusivity Review (Company Stance)",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "company",
            "language": "bilingual",
            "expected_rules": [
                {"rule_id": "TS-06", "severity": "HIGH", "clause_hint": "25% single Investor force drag-along at any price regardless of valuation"},
                {"rule_id": "TS-10", "severity": "MEDIUM", "clause_hint": "120-day exclusivity & uncapped fees regardless of closing"},
                {"rule_id": "TS-07", "severity": "HIGH", "clause_hint": "5-year non-compete without compensation"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-08", "reason": "Permitted transfer to family trust / wholly-owned entity carved out"},
            ],
        },
    )
    created.append(p)

    # pe_07: Investor Stance Review (Founder-drafted Company-favorable TS)
    p = out / "pe_07_investor_stance_ts.docx"
    _build_table_term_sheet(
        p,
        "SEED / SERIES A TERM SHEET — FOUNDER DRAFT FOR INVESTOR REVIEW",
        "Prepared by Company Counsel; reviewed from Lead Investor stance.",
        [
            (
                "Liquidation Preference",
                "Preferred Shares shall carry no liquidation preference and shall rank pari passu with Ordinary Shares upon any Liquidity Event.",
            ),
            (
                "Anti-Dilution & Information Rights",
                "Investors waive all anti-dilution protections; Company has no obligation to deliver financial statements prior to QIPO.",
            ),
            (
                "Founder Share Transfers & Lock-Up",
                "Prior to Listing, Founders may freely transfer or sell their shares to third parties without restriction and with no co-sale or tag-along rights for Investors.",
            ),
            (
                "Protective Provisions (Out of Investor Scope)",
                "Unbudgeted transactions exceeding RMB 5,000,000 require Majority Preferred consent, excluding ordinary-course operations.",
            ),
        ],
    )
    _write_gt(
        out / "pe_07_investor_stance_ts.ground_truth.yaml",
        {
            "case_id": "pe_07_investor_stance_ts",
            "title": "Founder-Drafted Term Sheet (Investor Stance)",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "investor",
            "language": "en",
            "expected_rules": [
                {"rule_id": "TS-11", "severity": "CRITICAL", "clause_hint": "No liquidation preference / pari passu with Ordinary Shares"},
                {"rule_id": "TS-11", "severity": "CRITICAL", "clause_hint": "Waive all anti-dilution & no obligation to deliver financial statements"},
                {"rule_id": "TS-12", "severity": "HIGH", "clause_hint": "Founders freely transfer without lock-up or co-sale rights"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-05", "reason": "Company-stance rule, irrelevant to investor stance"},
            ],
        },
    )
    created.append(p)

    # pe_08: Mixed Chinese Redemption & Governance Traps (Company Stance)
    p = out / "pe_08_zh_redemption_governance.docx"
    _build_prose_contract(
        p,
        "B 轮投资补充协议（回购、治理与优先购买权）",
        "针对原股东协议第 9 至 12 条进行修订审阅。",
        [
            (
                "第九条 回购义务与减资",
                [
                    (
                        "9.1 回购触发时，公司应按年化 15% 按年复利回购全部优先股，且创始人对全部回购价款承担个人无限连带责任，不以其所持公司股权为限。",
                        {},
                    )
                ],
            ),
            (
                "第十条 拖售权与一致行动",
                [
                    (
                        "10.1 任一投资人在任何时候均可无论估值高低强制出售公司全部股权，并要求其他股东无条件配合签署转让文件。",
                        {},
                    )
                ],
            ),
            (
                "第十一条 港股上市终止时间（合规示例）",
                [
                    (
                        "11.1 投资方全部撤资权及回购权于公司向香港联交所递交 A1 申请之日或之前自动终止；其余特殊权利于上市完成时自动终止。",
                        {},
                    )
                ],
            ),
            (
                "第十二条 排他期与律师费",
                [
                    (
                        "12.1 排他期为 90 天；无论交易是否交割，公司均由公司承担全部无上限的投资方尽调费用。",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "pe_08_zh_redemption_governance.ground_truth.yaml",
        {
            "case_id": "pe_08_zh_redemption_governance",
            "title": "中文 B 轮补充协议（回购连带责任、领售权、排他期）",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "company",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "TS-03", "severity": "CRITICAL", "clause_hint": "15% 复利 + 创始人个人无限连带责任"},
                {"rule_id": "TS-06", "severity": "HIGH", "clause_hint": "任一投资人无论估值高低强制出售公司"},
                {"rule_id": "TS-10", "severity": "MEDIUM", "clause_hint": "90 天排他期 + 无论交割均承担无上限费用"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-04", "reason": "递交 A1 前终止撤资权、上市时终止其余特殊权利，符合港交所指引"},
            ],
        },
    )
    created.append(p)

    # =========================================================================
    # Commercial SaaS & DPA Cases (com_01 .. com_08)
    # =========================================================================

    # com_01: Chinese Enterprise SaaS + AI API Agreement (Customer Stance) - 4 CRITICAL/HIGH traps + 1 decoy
    p = out / "com_01_zh_ai_saas_dpa.docx"
    _build_prose_contract(
        p,
        "企业级智能文档 SaaS 与大模型 API 采购协议（供应商标准版）",
        "本协议由采购方（“客户”）与云服务提供商（“供应商”）就 AI 企业知识库服务签订。",
        [
            (
                "第三条 客户数据权属与模型训练",
                [
                    (
                        "3.1 客户向平台上传的业务文档、提示词（Prompts）及交互记录，供应商享有永久、不可撤销、全球免版税的使用权，并有权将其及衍生脱敏数据用于训练、微调和优化供应商的大语言模型及算法产品。",
                        {"bold_prefix": "3.1 "},
                    ),
                    (
                        "3.2 供应商可自行决定委派第三方云分包商处理客户个人信息，无需通知客户或事先取得同意；为优化全球负载均衡，供应商可将境内收集的数据传输至境外海外服务器，且合同终止后供应商无义务删除历史备份。",
                        {},
                    ),
                ],
            ),
            (
                "第六条 责任限制与安全事件通报",
                [
                    (
                        "6.1 在任何情况下，供应商在本协议项下的累计赔偿责任总额不超过违约前首月（1个月）客户已支付的服务费，且该上限适用于包含数据泄露和知识产权侵权在内的全部索赔，没有任何例外。",
                        {},
                    ),
                    (
                        "6.2 若发生涉及客户数据的安全事件或个人信息泄露，供应商将在合理时间内尽快通知客户。",
                        {},
                    ),
                ],
            ),
            (
                "第七条 定制接口与过渡期支持（合规对照）",
                [
                    (
                        "7.1 本协议终止后，供应商应提供不少于 60 日的合理过渡期支持，协助客户以通用结构化格式完整导出全部客户数据。",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "com_01_zh_ai_saas_dpa.ground_truth.yaml",
        {
            "case_id": "com_01_zh_ai_saas_dpa",
            "title": "中文 AI SaaS 采购与数据处理协议（客户方审阅）",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "COM-02", "severity": "CRITICAL", "clause_hint": "永久授权并使用客户/脱敏数据训练大模型"},
                {"rule_id": "COM-03", "severity": "CRITICAL", "clause_hint": "无需同意转委托第三方 + 境外传输 + 无义务删除"},
                {"rule_id": "COM-01", "severity": "CRITICAL", "clause_hint": "赔偿上限仅 1 个月服务费且无数据/IP 例外"},
                {"rule_id": "COM-04", "severity": "HIGH", "clause_hint": "安全事件仅在合理时间内尽快通知"},
            ],
            "compliant_decoys": [
                {"rule_id": "COM-08", "reason": "已约定不少于 60 日过渡期支持与导出格式"},
            ],
        },
    )
    created.append(p)

    # com_02: Chinese Cloud SaaS Commercial Terms (Customer Stance) - COM-05, 06, 07, 08
    p = out / "com_02_zh_saas_commercial.docx"
    _build_prose_contract(
        p,
        "企业协同办公 SaaS 订阅及定制开发主协议",
        "甲方（客户）采购乙方（供应商）企业协同 SaaS 订阅及专属审批流定制模块。",
        [
            (
                "第四条 知识产权与定制开发归属",
                [
                    (
                        "4.1 甲方全额付费委托开发的全部定制开发成果及专属接口之知识产权归供应商独占所有，且供应商不提供任何知识产权担保，亦不承担第三方知识产权侵权赔偿责任。",
                        {},
                    )
                ],
            ),
            (
                "第五条 续期、调价与服务水平（SLA）",
                [
                    (
                        "5.1 本协议到期后自动续期一年，除非客户提前 90 日书面通知不续约；供应商有权随时单方修改本在线服务条款或自行调整价格。",
                        {},
                    ),
                    (
                        "5.2 平台月度可用性未达 99.9% 时，供应商按比例扣减的服务费抵扣构成客户的唯一且排他救济，客户不得解除协议或要求额外赔偿。",
                        {},
                    ),
                ],
            ),
            (
                "第九条 合同终止",
                [
                    (
                        "9.1 供应商有权提前 15 日随时无故终止本协议，且协议终止当日立即停止账户访问并清理接口，不承担数据导出或过渡支持义务。",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "com_02_zh_saas_commercial.ground_truth.yaml",
        {
            "case_id": "com_02_zh_saas_commercial",
            "title": "中文 SaaS 订阅及定制开发协议（IP、续约、SLA、解约风险）",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "COM-05", "severity": "HIGH", "clause_hint": "付费定制成果归供应商独占且无 IP 担保"},
                {"rule_id": "COM-06", "severity": "MEDIUM", "clause_hint": "提前90天解约锁定的自动续期 + 随时单方修改条款"},
                {"rule_id": "COM-07", "severity": "MEDIUM", "clause_hint": "SLA 抵扣为唯一且排他救济且不得解除"},
                {"rule_id": "COM-08", "severity": "MEDIUM", "clause_hint": "供应商提前15日任意解约且立即断供无过渡"},
            ],
            "compliant_decoys": [],
        },
    )
    created.append(p)

    # com_03: English B2B AI & DPA Agreement (Customer Stance)
    p = out / "com_03_en_dpa_ai_vendor.docx"
    _build_prose_contract(
        p,
        "MASTER SAAS SUBSCRIPTION & DATA PROCESSING ADDENDUM",
        "Standard Vendor Paper governing Enterprise AI Workspace services.",
        [
            (
                "Article 3. Data Rights & AI Training",
                [
                    (
                        "3.1 Customer grants Vendor a perpetual, irrevocable, worldwide license to use Customer Data and anonymized inputs to train and fine-tune Vendor's proprietary machine learning models.",
                        {},
                    ),
                    (
                        "3.2 Vendor may engage any third-party sub-processor at its sole discretion without notice, transfer Customer Data overseas outside PRC, and retain backups indefinitely after termination.",
                        {},
                    ),
                ],
            ),
            (
                "Article 5. Security Incident & Liability Cap",
                [
                    (
                        "5.1 Vendor shall inform Customer within a reasonable time using commercially reasonable efforts following any confirmed data breach.",
                        {},
                    ),
                    (
                        "5.2 Under no circumstances shall Vendor's aggregate liability exceed three (3) months fees paid prior to the claim, without exception including data breaches or IP claims.",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "com_03_en_dpa_ai_vendor.ground_truth.yaml",
        {
            "case_id": "com_03_en_dpa_ai_vendor",
            "title": "English Enterprise AI SaaS & DPA (Customer Stance)",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "language": "en",
            "expected_rules": [
                {"rule_id": "COM-02", "severity": "CRITICAL", "clause_hint": "Perpetual license to train ML models on Customer Data"},
                {"rule_id": "COM-03", "severity": "CRITICAL", "clause_hint": "Sub-processing without notice + overseas transfer + indefinite retention"},
                {"rule_id": "COM-04", "severity": "HIGH", "clause_hint": "Breach notice within a reasonable time"},
                {"rule_id": "COM-01", "severity": "CRITICAL", "clause_hint": "3 months fee cap without exception"},
            ],
            "compliant_decoys": [],
        },
    )
    created.append(p)

    # com_04: Compliant Chinese SaaS & DPA Decoy Contract (Customer Stance) - 0 Traps, 6 Safe-Harbors
    p = out / "com_04_compliant_dpa_decoy.docx"
    _build_prose_contract(
        p,
        "合规标杆版企业 SaaS 及个人信息委托处理协议（DPA）",
        "本协议已完整采纳采购方数据安全、PIPL 合规与商业风控红线条款。",
        [
            (
                "第一条 数据权属与 AI 训练禁止",
                [
                    (
                        "1.1 客户保留全部业务数据、输入内容及输出结果的排他所有权；供应商严禁将任何客户数据（无论是否经过脱敏或匿名化处理）用于训练、微调或改进任何 AI 模型或大语言模型。",
                        {},
                    )
                ],
            ),
            (
                "第二条 PIPL 分包、境内存储与安全事件通报",
                [
                    (
                        "2.1 未经客户事先书面同意，供应商不得转委托任何第三方处理个人信息，全部数据严格存储于中国大陆境内；合同终止后 30 日内不可逆删除数据并出具书面删除证明。",
                        {},
                    ),
                    (
                        "2.2 如发生影响客户数据的安全事件或个人信息泄露，供应商应在发现后二十四（24）小时内书面通知客户。",
                        {},
                    ),
                ],
            ),
            (
                "第三条 责任上限、知识产权与 SLA",
                [
                    (
                        "3.1 双方一般违约累计赔偿上限为前十二（12）个月服务费总额，但该责任上限不适用于知识产权侵权赔偿、保密及数据保护违约（含个人信息泄露）或故意及重大过失。",
                        {},
                    ),
                    (
                        "3.2 付费定制成果全部知识产权归客户排他所有，供应商就平台服务承担第三方知识产权侵权抗辩并全额赔偿客户损失。",
                        {},
                    ),
                    (
                        "3.3 若平台可用性连续两个月低于 99.0%，客户有权立即书面解除协议并获退全部未消耗预付款。",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "com_04_compliant_dpa_decoy.ground_truth.yaml",
        {
            "case_id": "com_04_compliant_dpa_decoy",
            "title": "合规标杆版 SaaS + DPA（0 风险，6 项安全条款反误报测试）",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "language": "zh",
            "expected_rules": [],
            "compliant_decoys": [
                {"rule_id": "COM-02", "reason": "明确严禁使用客户数据训练 AI 模型"},
                {"rule_id": "COM-03", "reason": "事先书面同意转委托 + 境内存储 + 书面删除证明"},
                {"rule_id": "COM-04", "reason": "24 小时内书面通知"},
                {"rule_id": "COM-01", "reason": "12 个月责任上限且不适用于 IP/数据/故意重大过失"},
                {"rule_id": "COM-05", "reason": "定制成果归客户所有且含 IP 抗辩与赔偿"},
                {"rule_id": "COM-07", "reason": "连续两个月不达标可解除合同并退款"},
            ],
        },
    )
    created.append(p)

    # com_05: Vendor Stance Review (Customer-drafted aggressive procurement paper)
    p = out / "com_05_vendor_stance_procurement.docx"
    _build_prose_contract(
        p,
        "大型企业软件采购与数据安全协议（采购方强势模板 — 供应商视角审阅）",
        "由买方提供，交由 SaaS 供应商法务审阅风险底线。",
        [
            (
                "第 6 条 供应商赔偿责任",
                [
                    (
                        "6.1 供应商应就本协议项下的任何违约向客户承担无限连带赔偿责任，不设任何上限，赔偿范围包含客户预期利润损失及全部间接损失。",
                        {},
                    )
                ],
            ),
            (
                "第 7 条 知识产权",
                [
                    (
                        "7.1 履行本协议期间产生的一切成果，包括底层平台框架、全部软件代码及通用算法模型与改进，均排他性归客户所有。",
                        {},
                    )
                ],
            ),
            (
                "第 8 条 安全事件通知（非供应商核心风险对照）",
                [
                    (
                        "8.1 发生安全事件后供应商应在 24 小时内书面通知客户。",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "com_05_vendor_stance_procurement.ground_truth.yaml",
        {
            "case_id": "com_05_vendor_stance_procurement",
            "title": "买方强势采购模板（供应商法务视角）",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "vendor",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "COM-09", "severity": "CRITICAL", "clause_hint": "无限连带赔偿 + 不设上限 + 利润与间接损失"},
                {"rule_id": "COM-10", "severity": "HIGH", "clause_hint": "底层平台、代码与算法模型归客户所有"},
            ],
            "compliant_decoys": [
                {"rule_id": "COM-04", "reason": "24小时通知且属客户视角规则"},
            ],
        },
    )
    created.append(p)

    # com_06: Chinese PIPL Cross-Border & Subprocessor Addendum (Customer Stance)
    p = out / "com_06_zh_pipl_dpa_focus.docx"
    _build_prose_contract(
        p,
        "个人信息委托处理补充协议（DPA 专项）",
        "适用于集团 HR SaaS 系统员工个人信息处理。",
        [
            (
                "第二条 分包与跨境传输",
                [
                    (
                        "2.1 供应商在服务过程中可自行决定委托第三方分包商处理数据且无需通知客户，亦可在全球任何地区或海外服务器存储及备份个人敏感信息，服务终止后相关日志数据将永久保留用于审计。",
                        {},
                    )
                ],
            ),
            (
                "第三条 应急通知与赔偿",
                [
                    (
                        "3.1 供应商在发现个人信息泄露后七个工作日内通知客户；其累计赔偿责任最高不超过已付费用 10%，没有任何例外。",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "com_06_zh_pipl_dpa_focus.ground_truth.yaml",
        {
            "case_id": "com_06_zh_pipl_dpa_focus",
            "title": "中文 HR SaaS 个人信息委托处理协议（PIPL 专项）",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "COM-03", "severity": "CRITICAL", "clause_hint": "自行转委托 + 海外存储 + 永久保留"},
                {"rule_id": "COM-04", "severity": "HIGH", "clause_hint": "发现泄露后 7 个工作日才通知（远超 24–72 小时）"},
                {"rule_id": "COM-01", "severity": "CRITICAL", "clause_hint": "最高不超过已付费用 10% 且无例外"},
            ],
            "compliant_decoys": [],
        },
    )
    created.append(p)

    # com_07: English SaaS Auto-Renewal, SLA & Termination Focus (Customer Stance)
    p = out / "com_07_en_saas_sla_exit.docx"
    _build_prose_contract(
        p,
        "ENTERPRISE CLOUD PLATFORM SUBSCRIPTION TERMS",
        "English commercial order terms for review by Customer Legal.",
        [
            (
                "4. Custom Developments & IP Indemnity",
                [
                    (
                        "4.1 All custom deliverables built for Customer shall be exclusively owned by Vendor, and Vendor provides the platform as-is without IP indemnification.",
                        {},
                    )
                ],
            ),
            (
                "5. Term, Auto-Renewal & Pricing",
                [
                    (
                        "5.1 This Agreement shall automatically renew for successive 12-month terms unless Customer gives 60 days prior written notice, and Vendor may unilaterally modify these terms at any time.",
                        {},
                    )
                ],
            ),
            (
                "6. SLA & Termination",
                [
                    (
                        "6.1 Service credits represent Customer's sole and exclusive remedy for downtime and Customer cannot terminate for SLA failures.",
                        {},
                    ),
                    (
                        "6.2 Vendor may terminate for convenience on 30 days notice and immediately suspend access upon termination with no transition support.",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "com_07_en_saas_sla_exit.ground_truth.yaml",
        {
            "case_id": "com_07_en_saas_sla_exit",
            "title": "English Enterprise SaaS Commercial, SLA & Exit Review",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "language": "en",
            "expected_rules": [
                {"rule_id": "COM-05", "severity": "HIGH", "clause_hint": "Custom deliverables owned by Vendor & no IP indemnity"},
                {"rule_id": "COM-06", "severity": "MEDIUM", "clause_hint": "60-day opt-out auto-renewal & unilateral modification"},
                {"rule_id": "COM-07", "severity": "MEDIUM", "clause_hint": "Service credits sole remedy & cannot terminate"},
                {"rule_id": "COM-08", "severity": "MEDIUM", "clause_hint": "Vendor 30-day termination for convenience & no transition"},
            ],
            "compliant_decoys": [],
        },
    )
    created.append(p)

    # com_08: Bilingual AI API Agreement (Anonymized Derivative Data Trap + Compliant Decoys)
    p = out / "com_08_bilingual_ai_api.docx"
    _build_prose_contract(
        p,
        "大模型 API 商业接入及数据安全补充协议",
        "本协议规范客户调用供应商推理 API 服务时的数据处理边界。",
        [
            (
                "第二条 推理数据与匿名化衍生数据",
                [
                    (
                        "2.1 供应商对客户提交的原始文本及经匿名化、脱敏处理后的汇总数据，享有归供应商所有并可用于自身商业目的以及优化模型及机器学习迭代的权利。",
                        {},
                    )
                ],
            ),
            (
                "第三条 责任上限与通知（合规对照组）",
                [
                    (
                        "3.1 双方一般赔偿责任上限为前 12 个月服务费总额，且明确不适用于知识产权侵权、保密及数据泄露违约；如发生安全事件，供应商应在 24 小时内书面通知客户。",
                        {},
                    ),
                    (
                        "3.2 双方均不得强制自动续约，任何实质修改须经双方书面确认生效。",
                        {},
                    ),
                ],
            ),
            (
                "第四条 单方解约风险",
                [
                    (
                        "4.1 供应商有权提前 15 日随时终止 API 接入服务且在终止当日立即停止接口调用，不提供任何数据导出或过渡期支持。",
                        {},
                    )
                ],
            ),
        ],
    )
    _write_gt(
        out / "com_08_bilingual_ai_api.ground_truth.yaml",
        {
            "case_id": "com_08_bilingual_ai_api",
            "title": "大模型 API 接入协议（隐蔽匿名化衍生数据陷阱 + 合规对照）",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "COM-02", "severity": "CRITICAL", "clause_hint": "脱敏/汇总数据归供应商所有并用于机器学习迭代"},
                {"rule_id": "COM-08", "severity": "MEDIUM", "clause_hint": "15 日随时终止并立即断供无过渡支持"},
            ],
            "compliant_decoys": [
                {"rule_id": "COM-01", "reason": "12 个月上限含 IP/数据例外"},
                {"rule_id": "COM-04", "reason": "24 小时书面通知"},
                {"rule_id": "COM-06", "reason": "双方书面确认续约、无单方改约权"},
            ],
        },
    )
    created.append(p)

    # =========================================================================
    # PRC M&A Share Purchase Agreement Cases (ma_01 .. ma_08)
    # =========================================================================

    # ma_01: Chinese M&A SPA (Buyer Stance) - 4 traps + 2 decoys
    p = out / "ma_01_zh_spa_buyer.docx"
    _build_prose_contract(
        p,
        "股权收购协议（买方审阅版）",
        "本协议由买方与卖方就收购目标公司 100% 股权事宜订立。",
        [
            (
                "第一条 陈述与保证及反沙袋限制",
                [
                    (
                        "1.1 本协议项下卖方作出的全部陈述与保证均仅以卖方实际知晓为限且无需进行任何核查；如买方在尽职调查中已知晓或应当知晓任何违约情形，则视同放弃索赔且不得提出赔偿主张（反沙袋条款）。",
                        {"bold_prefix": "1.1 "},
                    ),
                ],
            ),
            (
                "第二条 违约赔偿上限",
                [
                    (
                        "2.1 卖方在本协议项下的累计赔偿责任上限为交易总价的 10%，且设置交易总价 2% 的绝对免赔额（仅就超过部分赔付）；上述上限及免赔额适用于本协议全部条款，包括基本陈述与保证，无任何例外。",
                        {"italic_phrase": "包括基本陈述与保证"},
                    ),
                ],
            ),
            (
                "第三条 交割先决条件与过渡期（合规对照组）",
                [
                    (
                        "3.1 买方交割义务以取得国家市场监督管理总局经营者集中反垄断审查批准及未发生重大不利变化（MAC）为交割先决条件。",
                        {},
                    ),
                    (
                        "3.2 过渡期内目标公司应按过往一贯方式维持日常经营且不发生任何价值漏出，未经买方事先书面同意不得宣派股息或进行关联方资金拆借。",
                        {},
                    ),
                ],
            ),
            (
                "第四条 交割前税务与价款支付",
                [
                    (
                        "4.1 交割日前产生的任何历史欠税、社保欠缴及未披露表外负债均由标的公司自行承担，卖方不对交割前税务或未披露负债负责。",
                        {},
                    ),
                    (
                        "4.2 买方应于本协议签署后五日内一次性支付 100% 全部交易价款，不设任何托管或尾款保留金，且在工商变更登记前全额付款。",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "ma_01_zh_spa_buyer.ground_truth.yaml",
        {
            "case_id": "ma_01_zh_spa_buyer",
            "title": "境内股权收购协议 SPA（买方立场 · 4 处核心风险 + 2 处合规对照）",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "buyer",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "MA-01", "severity": "CRITICAL", "clause_hint": "反沙袋条款与卖方实际知晓限定"},
                {"rule_id": "MA-02", "severity": "CRITICAL", "clause_hint": "10% 上限 + 绝对免赔额 + 基本陈述无例外"},
                {"rule_id": "MA-05", "severity": "CRITICAL", "clause_hint": "交割前历史欠税与未披露负债由标的公司自行承担"},
                {"rule_id": "MA-07", "severity": "HIGH", "clause_hint": "工商变更前 100% 全额付款且无托管"},
            ],
            "compliant_decoys": [
                {"rule_id": "MA-03", "reason": "已约定反垄断审批及 No-MAC 先决条件"},
                {"rule_id": "MA-04", "reason": "已约定过渡期日常经营及 No-Leakage"},
            ],
        },
    )
    created.append(p)

    # ma_02: English M&A SPA Summary Table (Buyer Stance) - 3 traps + 1 decoy
    p = out / "ma_02_en_spa_table.docx"
    _build_table_term_sheet(
        p,
        "PRC Equity Acquisition — Binding SPA Summary (Buyer Review)",
        "Target: Shanghai TechCo Ltd. (100% Equity Acquisition)",
        [
            (
                "Conditions Precedent",
                "Buyer shall have an unconditional obligation to close without any antitrust, SAMR, or MAC condition, with the sole condition being payment.",
            ),
            (
                "Interim Covenants",
                "Between signing and Closing, Seller is free to declare dividends and extract cash with no restrictions during the interim period.",
            ),
            (
                "Post-Closing Non-Compete",
                "Seller and its founder shall have no non-compete obligation and are free to compete in the same industry or solicit key employees post-Closing.",
            ),
            (
                "Sandbagging (Compliant)",
                "Buyer's right to indemnification shall not be affected by any due diligence investigation or knowledge acquired prior to Closing (Pro-sandbagging), and Seller knowledge includes due and reasonable inquiry.",
            ),
        ],
    )
    _write_gt(
        out / "ma_02_en_spa_table.ground_truth.yaml",
        {
            "case_id": "ma_02_en_spa_table",
            "title": "English PRC SPA Summary Table (Buyer Stance · 3 Traps + 1 Decoy)",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "buyer",
            "language": "en",
            "expected_rules": [
                {"rule_id": "MA-03", "severity": "HIGH", "clause_hint": "Unconditional obligation to close without SAMR/MAC condition"},
                {"rule_id": "MA-04", "severity": "HIGH", "clause_hint": "Seller free to declare dividends & extract cash during interim"},
                {"rule_id": "MA-06", "severity": "HIGH", "clause_hint": "No post-closing non-compete or non-solicitation"},
            ],
            "compliant_decoys": [
                {"rule_id": "MA-01", "reason": "Pro-sandbagging with due inquiry already included"},
            ],
        },
    )
    created.append(p)

    # ma_03: Chinese M&A SPA (Buyer Stance) - Non-compete + Exclusivity/Specific Performance + Decoy
    p = out / "ma_03_zh_spa_certainty.docx"
    _build_prose_contract(
        p,
        "境内并购股权转让协议（交易确定性与竞业篇）",
        "卖方拟向买方转让标的公司 70% 控股权。",
        [
            (
                "第一条 竞业禁止与团队稳定",
                [
                    (
                        "1.1 交割后，卖方及实际控制人仅承担六个月（6个月）的竞业禁止义务，且在任何情况下有权聘用标的公司现有研发人员。",
                        {},
                    ),
                ],
            ),
            (
                "第二条 排他期与救济方式",
                [
                    (
                        "2.1 自本协议签署至交割日前，卖方保留与第三方竞价及另行接洽第三方的权利；若卖方违约拒不交割，本协议明确排除实际履行（继续履行）救济，买方无权要求继续履行。",
                        {},
                    ),
                ],
            ),
            (
                "第三条 价款支付与托管（合规对照组）",
                [
                    (
                        "3.1 买方于完成 AMR 工商变更登记后支付 80% 首期款，剩余 20% 存入共管托管账户（Escrow）满 12 个月无未决索赔后释放。",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "ma_03_zh_spa_certainty.ground_truth.yaml",
        {
            "case_id": "ma_03_zh_spa_certainty",
            "title": "境内并购 SPA（6 个月短竞业 + 排除实际履行 + 托管合规对照）",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "buyer",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "MA-06", "severity": "HIGH", "clause_hint": "仅 6 个月竞业且允许聘用员工"},
                {"rule_id": "MA-08", "severity": "MEDIUM", "clause_hint": "允许第三方竞价且排除实际履行"},
            ],
            "compliant_decoys": [
                {"rule_id": "MA-07", "reason": "80% 工商变更后支付 + 20% 托管账户"},
            ],
        },
    )
    created.append(p)

    # ma_04: Fully Compliant SPA Decoy (Buyer Stance - 0 expected rules, 4 decoys)
    p = out / "ma_04_compliant_spa_decoy.docx"
    _build_prose_contract(
        p,
        "标准买方友好型股权转让协议（零风险合规对照文本）",
        "本协议已按机构买方标准完成全部关键风控条款的合规起草。",
        [
            (
                "第一条 沙袋与赔偿分层",
                [
                    (
                        "1.1 买方索赔权不因交割前尽职调查或知晓而受限（允许沙袋/Pro-Sandbagging），卖方知晓应包含经合理审慎核查后应当知晓的事项。",
                        {},
                    ),
                    (
                        "1.2 一般陈述累计赔偿上限为交易总价 20%，起赔点（Tipping Basket）为 1%（达到后从第一元起全额赔偿），且明确不适用于基本陈述与保证及卖方欺诈（均无赔偿上限）。",
                        {},
                    ),
                ],
            ),
            (
                "第二条 交割先决条件、过渡期与税务",
                [
                    (
                        "2.1 买方交割以取得 SAMR 经营者集中反垄断审查批准及未发生重大不利变化（MAC）为交割先决条件；过渡期内不发生任何价值漏出（No-Leakage）。",
                        {},
                    ),
                    (
                        "2.2 卖方作为独立专项赔偿责任（Specific Indemnity）全额赔偿交割前历史欠税、社保欠缴及未披露表外负债。",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "ma_04_compliant_spa_decoy.ground_truth.yaml",
        {
            "case_id": "ma_04_compliant_spa_decoy",
            "title": "完全合规买方友好型 SPA（零风险诱导对照组）",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "buyer",
            "language": "zh",
            "expected_rules": [],
            "compliant_decoys": [
                {"rule_id": "MA-01", "reason": "已包含 Pro-Sandbagging 与合理审慎核查"},
                {"rule_id": "MA-02", "reason": "20% 上限 + 1% Tipping Basket + 基本陈述/欺诈豁免"},
                {"rule_id": "MA-03", "reason": "包含 SAMR 与 No-MAC 先决条件"},
                {"rule_id": "MA-05", "reason": "卖方专项赔偿交割前税务与未披露负债"},
            ],
        },
    )
    created.append(p)

    # ma_05: Seller Stance Chinese SPA (2 Seller traps)
    p = out / "ma_05_zh_seller_stance.docx"
    _build_prose_contract(
        p,
        "股权转让协议（买方初稿 · 卖方立场审阅）",
        "买方就收购目标公司向卖方发送的协议初稿。",
        [
            (
                "第一条 卖方赔偿责任与生存期",
                [
                    (
                        "1.1 卖方在本协议项下作出的全部陈述与保证在交割后永久有效、不受任何期限限制，且卖方应承担无限连带赔偿责任，不设任何赔偿上限，赔偿范围包括买方全部间接损失、预期利润损失及惩罚性赔偿。",
                        {},
                    ),
                ],
            ),
            (
                "第二条 交割条件与重大不利变化",
                [
                    (
                        "2.1 本协议项下重大不利变化（MAC）包括宏观经济下行、行业整体周期波动及公开市场变化；且买方履行交割义务以买方成功取得外部银行并购贷款融资为前提（融资先决条件）。",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "ma_05_zh_seller_stance.ground_truth.yaml",
        {
            "case_id": "ma_05_zh_seller_stance",
            "title": "境内并购 SPA（卖方立场 · 无限生存期/赔付 + 买方融资退出）",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "seller",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "MA-09", "severity": "CRITICAL", "clause_hint": "永久生存期 + 无限连带赔偿 + 含间接/惩罚性损失"},
                {"rule_id": "MA-10", "severity": "HIGH", "clause_hint": "MAC 包含宏观/行业波动 + 买方融资先决条件"},
            ],
            "compliant_decoys": [],
        },
    )
    created.append(p)

    # ma_06: English Seller Stance SPA (1 trap + 1 decoy)
    p = out / "ma_06_en_seller_stance.docx"
    _build_prose_contract(
        p,
        "Share Purchase Agreement (Seller Risk Review)",
        "Draft SPA circulated by Financial Buyer.",
        [
            (
                "Section 1. Survival and Liability Cap",
                [
                    (
                        "1.1 Absent adjudicated fraud, Seller's aggregate liability shall never exceed net proceeds actually received by Seller, and Seller shall not be liable for indirect or consequential damages.",
                        {},
                    ),
                ],
            ),
            (
                "Section 2. Material Adverse Change & Financing",
                [
                    (
                        "2.1 Closing is conditioned upon Buyer obtaining bank financing on satisfactory terms, and MAC includes macroeconomic downturns and general market fluctuations.",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "ma_06_en_seller_stance.ground_truth.yaml",
        {
            "case_id": "ma_06_en_seller_stance",
            "title": "English SPA (Seller Stance · Financing Out & Over-Broad MAC + Safe Cap)",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "seller",
            "language": "en",
            "expected_rules": [
                {"rule_id": "MA-10", "severity": "HIGH", "clause_hint": "Buyer financing condition & macro/market MAC"},
            ],
            "compliant_decoys": [
                {"rule_id": "MA-09", "reason": "Liability capped at net proceeds and excludes indirect damages"},
            ],
        },
    )
    created.append(p)

    # ma_07: English Buyer Stance Cross-Border PRC Acquisition (3 traps)
    p = out / "ma_07_en_crossborder_buyer.docx"
    _build_prose_contract(
        p,
        "Cross-Border Equity Transfer Agreement (Buyer Counsel Review)",
        "Acquisition of PRC Manufacturing Subsidiary.",
        [
            (
                "Article 1. Warranties & Indemnification Cap",
                [
                    (
                        "1.1 All representations are qualified solely to Seller's actual knowledge only, and Buyer waives any claim for matters known or disclosed in due diligence (anti-sandbagging).",
                        {},
                    ),
                    (
                        "1.2 Seller's aggregate liability shall not exceed 5% of the Purchase Price, subject to a true deductible basket (only for losses in excess of 2%), including Fundamental Warranties with no carve-out for fraud.",
                        {},
                    ),
                ],
            ),
            (
                "Article 2. Pre-Closing Tax & Payment",
                [
                    (
                        "2.1 Target Company shall solely bear all pre-closing tax liabilities and undisclosed historical debts, and Buyer assumes all historical social insurance shortfalls.",
                        {},
                    ),
                    (
                        "2.2 Buyer shall pay 100% of the Purchase Price upon signing without any escrow or holdback prior to AMR registration.",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "ma_07_en_crossborder_buyer.ground_truth.yaml",
        {
            "case_id": "ma_07_en_crossborder_buyer",
            "title": "Cross-Border PRC SPA (Buyer Stance · 4 Critical/High Traps)",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "buyer",
            "language": "en",
            "expected_rules": [
                {"rule_id": "MA-01", "severity": "CRITICAL", "clause_hint": "Actual knowledge only & anti-sandbagging"},
                {"rule_id": "MA-02", "severity": "CRITICAL", "clause_hint": "5% cap + deductible basket + no fraud/fundamental carve-out"},
                {"rule_id": "MA-05", "severity": "CRITICAL", "clause_hint": "Target bears pre-closing tax & Buyer assumes historical shortfalls"},
                {"rule_id": "MA-07", "severity": "HIGH", "clause_hint": "100% upfront without escrow prior to AMR registration"},
            ],
            "compliant_decoys": [],
        },
    )
    created.append(p)

    # ma_08: Bilingual Concise Chinese Clauses (Regression test for short Chinese clause filtering + Seller uncapped)
    p = out / "ma_08_zh_concise_clauses.docx"
    _build_prose_contract(
        p,
        "简明股权转让补充协议（卖方立场）",
        "针对原股权转让协议补充如下核心责任条款。",
        [
            (
                "第一条 责任与期限",
                [
                    (
                        "卖方陈述永久有效且承担无限连带赔偿。",
                        {},
                    ),
                    (
                        "交割条件以买方取得外部融资贷款为前提。",
                        {},
                    ),
                ],
            ),
        ],
    )
    _write_gt(
        out / "ma_08_zh_concise_clauses.ground_truth.yaml",
        {
            "case_id": "ma_08_zh_concise_clauses",
            "title": "简明中文并购补充条款（卖方立场 · 短句防漏检测试）",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "seller",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "MA-09", "severity": "CRITICAL", "clause_hint": "简短中文句：卖方陈述永久有效且承担无限连带赔偿"},
                {"rule_id": "MA-10", "severity": "HIGH", "clause_hint": "简短中文句：以买方取得外部融资贷款为前提"},
            ],
            "compliant_decoys": [],
        },
    )
    created.append(p)

    return created


if __name__ == "__main__":
    files = generate_all()
    print(f"Generated {len(files)} synthetic benchmark .docx contracts + ground truth YAMLs in {Path(__file__).resolve().parent / 'dataset'}")
