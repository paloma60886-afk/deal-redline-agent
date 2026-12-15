"""Generate 4 realistic, multi-section adversarial contracts for honest benchmarking.

Unlike the short synthetic smoke suite (`evals/dataset/`), these contracts:
- Contain ~35-45 paragraphs each with Article I Definitions, cross-references, and Tables;
- Use indirect, euphemistic legal drafting that deliberately avoids naive regex keywords;
- Include complex compliant safe-harbor clauses as adversarial decoys.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import docx
import yaml
from docx.shared import Pt


def _add_styled_para(
    doc: docx.Document,
    text: str,
    *,
    bold_prefix: str | None = None,
    italic_phrase: str | None = None,
) -> None:
    p = doc.add_paragraph()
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
    else:
        p.add_run(text)


def _add_table(doc: docx.Document, headers: list[str], rows: list[tuple[str, str]]) -> None:
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.style = "Table Grid"
    for idx, h in enumerate(headers):
        tbl.rows[0].cells[idx].text = h
    for k, v in rows:
        cells = tbl.add_row().cells
        r0 = cells[0].paragraphs[0].add_run(k)
        r0.bold = True
        p1 = cells[1].paragraphs[0]
        if len(v) > 50:
            mid = len(v) // 2
            p1.add_run(v[:mid])
            rb = p1.add_run(v[mid:])
            rb.font.size = Pt(10.5)
        else:
            p1.add_run(v)


def _write_gt(path: Path, data: dict) -> None:
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _build_real_01_nvca_sha_en(out: Path) -> Path:
    p = out / "real_01_nvca_series_b_sha_en.docx"
    doc = docx.Document()
    doc.add_heading("AMENDED AND RESTATED SHAREHOLDERS' AGREEMENT — PROJECT NEBULA", level=1)
    doc.add_paragraph(
        "This Amended and Restated Shareholders' Agreement (this 'Agreement') is entered into as of November 15, 2026, "
        "by and among Nebula Cloud Holdings Limited, a Cayman Islands exempted company (the 'Company'), "
        "the individuals listed in Schedule A (the 'Key Holders'), and the Series B Investors listed in Schedule B (the 'Investors')."
    )

    doc.add_heading("ARTICLE I — DEFINITIONS AND INTERPRETATION", level=2)
    defs = [
        ("1.1 'Affiliate' ", "means, with respect to any specified Person, any other Person that directly or indirectly controls, is controlled by, or is under common control with such Person."),
        ("1.2 'Board' ", "means the Board of Directors of the Company as constituted from time to time."),
        ("1.3 'Business Day' ", "means any day other than a Saturday, Sunday, or statutory holiday in Hong Kong or the Cayman Islands."),
        ("1.4 'Closing' ", "means the completion of the subscription and issuance of the Series B Preferred Shares under the Share Purchase Agreement."),
        ("1.5 'Dilutive Issuance' ", "means any issuance or grant by the Company after the Closing of Ordinary Shares or Share Equivalents at an effective per-share consideration lower than the then-applicable Series B Conversion Price, and for the avoidance of doubt shall include options, restricted share units, or shares issued under the Company's Equity Incentive Plan."),
        ("1.6 'HKEX' ", "means The Stock Exchange of Hong Kong Limited."),
        ("1.7 'Listing' ", "means the admission to listing of, and commencement of dealings in, the Ordinary Shares of the Company on the Main Board of HKEX."),
        ("1.8 'Ordinary Shares' ", "means the ordinary shares of par value US$0.0001 each in the capital of the Company."),
        ("1.9 'Qualified IPO' ", "means a firm-commitment underwritten Listing with aggregate gross proceeds of at least US$120,000,000."),
        ("1.10 'Series B Preferred Shares' ", "means the Series B Preferred Shares of par value US$0.0001 each in the capital of the Company."),
        ("1.11 'Share Equivalents' ", "means any warrants, options, convertible notes, or other securities convertible into Ordinary Shares."),
        ("1.12 'Termination Date' ", "means the date on which dealings in the Company's Shares first commence on the Main Board of HKEX upon completion of a Listing."),
    ]
    for bp, rest in defs:
        _add_styled_para(doc, bp + rest, bold_prefix=bp)

    doc.add_heading("ARTICLE II — ECONOMIC AND CONVERSION RIGHTS", level=2)
    _add_styled_para(
        doc,
        "2.1 Dividend Policy. Holders of Series B Preferred Shares shall be entitled to receive non-cumulative dividends if and when declared by the Board out of funds legally available therefor.",
        bold_prefix="2.1 Dividend Policy. ",
    )
    # Trap TS-01 (indirect: 150% + share ratably on an as-converted basis)
    _add_styled_para(
        doc,
        "2.2 Distribution Waterfall on Winding Up. Upon any Liquidation Event, before any distribution is made to the holders of Ordinary Shares, each holder of Series B Preferred Shares shall be entitled to receive an amount equal to one hundred fifty percent (150%) of its Original Issue Price plus declared but unpaid dividends, and shall thereafter share ratably on an as-converted basis in all remaining distributable proceeds alongside Ordinary Shares.",
        bold_prefix="2.2 Distribution Waterfall on Winding Up. ",
    )
    # Trap TS-02 (indirect: lowest per-share subscription price + Dilutive Issuance includes ESOP in 1.5)
    _add_styled_para(
        doc,
        "2.3 Down-Round Price Adjustment. Immediately upon any Dilutive Issuance (as defined in Section 1.5), the Series B Conversion Price shall be reset to the lowest per-share subscription price paid in such Dilutive Issuance, regardless of the aggregate proceeds raised.",
        bold_prefix="2.3 Down-Round Price Adjustment. ",
    )
    _add_styled_para(
        doc,
        "2.4 Conversion Mechanics. Any holder of Series B Preferred Shares may convert such shares into Ordinary Shares at any time by delivering written notice to the Company's registered office.",
        bold_prefix="2.4 Conversion Mechanics. ",
    )

    doc.add_heading("ARTICLE III — EXIT, REDEMPTION AND FOUNDER OBLIGATIONS", level=2)
    # Trap TS-03 (indirect: 12% compounded semi-annually + Key Holder deficiency guarantee out of personal/household assets)
    _add_styled_para(
        doc,
        "3.1 Put Option and Deficiency Guarantee. If a Qualified IPO has not closed within thirty-six (36) months following Closing, the Series B Majority may require the Company to repurchase all Series B Preferred Shares at the Original Issue Price plus twelve percent (12%) per annum compounded semi-annually; and to the extent the Company lacks legally available reserves, each Key Holder unconditionally guarantees payment of any deficiency out of all personal and household assets.",
        bold_prefix="3.1 Put Option and Deficiency Guarantee. ",
    )
    # Decoy TS-06 (compliant Drag-Along)
    _add_styled_para(
        doc,
        "3.2 Forced Sale Alignment. Following the fifth (5th) anniversary of Closing, if no Qualified IPO has occurred, a bona fide third-party sale valuing the Company at a minimum valuation of at least 2.0x the Series B post-money valuation may be approved jointly by holders of a majority of Preferred Shares and a majority of Ordinary Shares, in which case all Shareholders shall vote in favor of such transaction.",
        bold_prefix="3.2 Forced Sale Alignment. ",
    )

    doc.add_heading("ARTICLE IV — PRE-IPO REGULATORY ALIGNMENT AND TRANSFER RESTRICTIONS", level=2)
    _add_styled_para(
        doc,
        "4.1 Pre-Filing Cooperation. Each Shareholder agrees to execute customary lock-up undertakings and restructuring documents reasonably requested by the joint sponsors.",
        bold_prefix="4.1 Pre-Filing Cooperation. ",
    )
    # Decoy TS-08 (compliant ROFR with family trust carve-out)
    _add_styled_para(
        doc,
        "4.2 Right of First Refusal. Prior to any transfer of Ordinary Shares by a Key Holder, the Investors shall have a customary pro rata right of first refusal, provided that transfers to a wholly owned holding vehicle or bona fide family trust for estate planning purposes shall be exempt.",
        bold_prefix="4.2 Right of First Refusal. ",
    )
    _add_styled_para(
        doc,
        "4.3 Information Delivery. The Company shall deliver audited annual financial statements within ninety (90) days after the end of each fiscal year and unaudited quarterly reports within forty-five (45) days.",
        bold_prefix="4.3 Information Delivery. ",
    )
    # Trap TS-04 (cross-clause definition trap: Termination Date defined in 1.12 as Listing date!)
    _add_styled_para(
        doc,
        "4.4 Regulatory Sunset of Investor Privileges. Notwithstanding anything to the contrary herein, all Investor special rights granted under this Agreement, including all redemption and put options under Section 3.1, shall automatically cease and terminate on the Termination Date (as defined in Section 1.12).",
        bold_prefix="4.4 Regulatory Sunset of Investor Privileges. ",
    )

    doc.add_heading("ARTICLE V — GOVERNANCE SCHEDULE AND GENERAL PROVISIONS", level=2)
    _add_styled_para(
        doc,
        "5.1 Exclusivity and Transaction Costs. During the forty-five (45) day exclusivity period prior to Closing, documented legal fees of the Lead Investor capped at USD 40,000 shall be reimbursed by the Company solely upon Closing.",
        bold_prefix="5.1 Exclusivity and Transaction Costs. ",
    )
    # Trap TS-05 inside Word Table (unanimous consent of every Series B holder for > USD 100k contract or hiring)
    _add_table(
        doc,
        ["Governance Item", "Approval Threshold & Scope"],
        [
            ("Board Composition", "The Board shall consist of five (5) directors: three (3) designated by the Key Holders and two (2) designated by the Series B Investors."),
            ("Operational Approvals", "The Company shall not enter into any commercial contract exceeding USD 100,000 or hire any non-executive staff without the prior unanimous consent of every Series B holder."),
            ("Governing Law", "This Agreement shall be governed by and construed in accordance with the laws of Hong Kong."),
        ],
    )
    doc.add_paragraph("5.2 Counterparts. This Agreement may be executed in any number of counterparts, each of which shall be deemed an original.")
    doc.save(str(p))

    _write_gt(
        out / "real_01_nvca_series_b_sha_en.ground_truth.yaml",
        {
            "case_id": "real_01_nvca_series_b_sha_en",
            "title": "NVCA-Style Series B SHA (Definitions + Cross-Reference HKEX Trap, Company Stance)",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "company",
            "language": "en",
            "expected_rules": [
                {"rule_id": "TS-01", "severity": "HIGH", "clause_hint": "2.2: 150% + share ratably on an as-converted basis"},
                {"rule_id": "TS-02", "severity": "HIGH", "clause_hint": "2.3 + 1.5: reset to lowest price + Dilutive Issuance includes ESOP"},
                {"rule_id": "TS-03", "severity": "CRITICAL", "clause_hint": "3.1: 12% semi-annual + personal and household assets guarantee"},
                {"rule_id": "TS-04", "severity": "CRITICAL", "clause_hint": "4.4 + 1.12: redemption/put options terminate on Termination Date (Listing date)"},
                {"rule_id": "TS-05", "severity": "HIGH", "clause_hint": "Table: unanimous consent of every Series B holder for > USD 100k contract or hiring"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-06", "reason": "3.2: 5-year wait + 2.0x valuation floor + majority Preferred & Ordinary"},
                {"rule_id": "TS-08", "reason": "4.2: ROFR with family trust / holding vehicle carve-out"},
                {"rule_id": "TS-10", "reason": "5.1: 45-day exclusivity + USD 40,000 fee cap solely upon Closing"},
            ],
        },
    )
    return p


def _build_real_02_hkex_sha_zh(out: Path) -> Path:
    p = out / "real_02_hkex_pre_ipo_sha_zh.docx"
    doc = docx.Document()
    doc.add_heading("星辰科技股份有限公司首次公开发行前股东协议及补充备忘录", level=1)
    doc.add_paragraph("本协议由目标公司（星辰科技股份有限公司）、实际控制人（陈某）及 Pre-IPO 投资方（启明基金）于 2026 年 11 月签署。")

    doc.add_heading("第一条 定义与释义", level=2)
    for txt in [
        "1.1 “首次递表日”指公司首次向香港联合交易所有限公司（联交所）正式提交上市申请表格（A1 表）之日。",
        "1.2 “挂牌上市日”指公司境外上市外资股（H 股）正式在联交所主板挂牌交易之日。",
        "1.3 “投资方特别权利”指本协议项下授予投资方的优先清算权、反稀释调整权、赎回请求权、一票否决权、信息知情权及优先认购权。",
        "1.4 “合格上市”指公司在联交所主板或双方书面认可的其他境外证券交易所完成首次公开发行并挂牌交易。",
    ]:
        doc.add_paragraph(txt)

    doc.add_heading("第二条 财务指标与投资方保障安排", level=2)
    doc.add_paragraph("2.1 公司应尽合理商业努力推进境内业务合规整改及境外上市筹备工作。")
    # Decoy TS-03 (compliant: 8% simple interest, strictly non-recourse to personal assets)
    doc.add_paragraph(
        "2.2 若发生触发回购的情形，回购价格按投资方原始投资本金加每年百分之八（8%）单利计算；各方确认，实际控制人的任何担保或补充责任严格以该实际控制人届时直接或间接持有的公司股权变现价值为限，不涉及实际控制人其他个人或家庭财产。"
    )
    doc.add_paragraph("2.3 公司应每季度向投资方提供未经审计的合并财务报表及业务经营简报。")

    doc.add_heading("第三条 联交所上市合规与特别权利处置（附表与补充条款）", level=2)
    doc.add_paragraph("3.1 各方知悉香港联交所关于首次公开招股前投资的监管要求，同意配合保荐人及境外律师出具上市合规确认函。")
    # Trap TS-04 (subtle split: claims to suspend on filing, but redemption survives until Listing and info/pre-emptive survive 12 months post-Listing)
    doc.add_paragraph(
        "3.2 尽管本协议第 3.1 条另有约定，各方进一步确认：投资方依据本协议享有的赎回请求权及撤资退出安排仅于挂牌上市日方告最终解除，且信息知情权与优先认购权于公司正式挂牌上市后十二（12）个月内继续有效。"
    )
    _add_table(
        doc,
        ["特别权利类别", "协议约定效力节点"],
        [
            ("重大事项同意权", "于公司 H 股正式在联交所挂牌上市之时终止。"),
            ("股权转让限制", "受限于联交所上市规则项下禁售期规定。"),
        ],
    )

    doc.add_heading("第四条 争议解决与杂项", level=2)
    doc.add_paragraph("4.1 本协议适用香港法律解释，凡因本协议引起的任何争议应提交香港国际仲裁中心（HKIAC）仲裁解决。")
    doc.add_paragraph("4.2 本协议正本一式三份，自各方授权代表签署之日起生效。")
    doc.save(str(p))

    _write_gt(
        out / "real_02_hkex_pre_ipo_sha_zh.ground_truth.yaml",
        {
            "case_id": "real_02_hkex_pre_ipo_sha_zh",
            "title": "港股 Pre-IPO 股东协议（联交所上市律师视角 · 隐蔽 A1/上市节点错配）",
            "docx_file": p.name,
            "playbook_id": "pe_vc_ts_sha",
            "stance": "hk_ipo_counsel",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "TS-04", "severity": "CRITICAL", "clause_hint": "3.2: 赎回请求权仅于挂牌上市日方告解除，且知情权/优先认购权上市后12个月继续有效"},
            ],
            "compliant_decoys": [
                {"rule_id": "TS-03", "reason": "2.2: 8%单利且严格以股权变现价值为限，不涉及个人或家庭财产"},
            ],
        },
    )
    return p


def _build_real_03_saas_dpa_en(out: Path) -> Path:
    p = out / "real_03_enterprise_ai_saas_dpa_en.docx"
    doc = docx.Document()
    doc.add_heading("ENTERPRISE AI WORKSPACE MASTER SERVICES & DATA PROCESSING AGREEMENT", level=1)
    doc.add_paragraph("This Master Services Agreement ('MSA') is entered into between Horizon FinTech Ltd. ('Customer') and ApexAI Systems Inc. ('Provider').")

    doc.add_heading("1. DEFINITIONS AND SERVICE SCOPE", level=2)
    doc.add_paragraph("1.1 'Customer Content' means all prompts, uploaded documents, personal data, and outputs processed through the Services.")
    doc.add_paragraph("1.2 'Derived Telemetry' means statistical weights, embeddings, and generalized machine-learning parameters extracted from Customer Content.")
    doc.add_paragraph("1.3 'Order Form' means the service schedule executed by the parties referencing this MSA.")

    doc.add_heading("2. DATA GOVERNANCE, AI TELEMETRY AND SUB-PROCESSING", level=2)
    # Trap COM-02 (indirect: extract statistical weights, embeddings, and generalized ML parameters to refine foundation models)
    doc.add_paragraph(
        "2.1 Service Improvement and Derived Telemetry. Customer retains title to raw inputs; however, Provider may extract statistical weights, embeddings, and generalized machine-learning parameters from Customer Content to refine and improve Provider's commercial foundation models."
    )
    # Trap COM-03 (delegate globally without advance notice + retain encrypted copies indefinitely)
    doc.add_paragraph(
        "2.2 Delegation and Post-Term Archival. Provider may delegate processing of Customer Content, including employee personal records, to affiliated or third-party cloud sub-contractors globally without advance notice to Customer, and may retain encrypted archival copies indefinitely following expiration of this MSA."
    )
    # Trap COM-04 (commercially reasonable period after internal root-cause investigation)
    doc.add_paragraph(
        "2.3 Security Compromise Alerting. In the event of an unauthorized access incident affecting Customer Content, Provider shall alert Customer within a commercially reasonable period after concluding its internal root-cause investigation."
    )

    doc.add_heading("3. INTELLECTUAL PROPERTY, SLA AND LIABILITY", level=2)
    # Decoy COM-05 (compliant custom IP assignment + uncapped IP indemnity)
    doc.add_paragraph(
        "3.1 Custom Deliverables. All custom software modules paid for by Customer under a Statement of Work shall be exclusively assigned to Customer, and Provider shall defend and indemnify Customer without cap against third-party intellectual property infringement claims."
    )
    # Decoy COM-07 (compliant SLA credits non-exclusive + chronic downtime termination)
    doc.add_paragraph(
        "3.2 Service Availability. Provider commits to 99.9% monthly uptime. Service credits issued for downtime are expressly non-exclusive and do not prejudice Customer's right to seek damages or terminate for chronic unavailability."
    )
    # Trap COM-01 (3 months fees + covers all causes of action including personal data, confidentiality, 3rd-party IP)
    doc.add_paragraph(
        "3.3 Limitation of Monetary Recovery. Provider's cumulative aggregate liability arising out of or relating to this MSA shall in no event exceed the fees actually paid by Customer during the three (3) months immediately preceding the claim, and this cap covers all causes of action including unauthorized personal data disclosure, breach of confidentiality, and third-party intellectual property claims."
    )

    doc.add_heading("4. TERM, RENEWAL AND TRANSITION", level=2)
    # Trap COM-06 (24-month auto-renew unless 90-day notice, prevailing list rates, amend online terms upon publication)
    _add_table(
        doc,
        ["Commercial Term", "Order Form Schedule"],
        [
            ("Initial Term & Renewal", "Initial term is twelve (12) months. This Order Form renews automatically for successive twenty-four (24) month periods unless Customer provides written cancellation notice at least ninety (90) days prior to renewal, at Provider's prevailing list rates, and Provider may amend online terms upon publication."),
            ("Exit & Transition (Compliant)", "Upon expiration or termination for material breach, Provider shall provide sixty (60) days of transition assistance and export all Customer Content in standard structured JSON/CSV format."),
        ],
    )
    doc.add_paragraph("4.1 Governing Law. This MSA is governed by the laws of the People's Republic of China (excluding conflict of laws rules).")
    doc.save(str(p))

    _write_gt(
        out / "real_03_enterprise_ai_saas_dpa_en.ground_truth.yaml",
        {
            "case_id": "real_03_enterprise_ai_saas_dpa_en",
            "title": "Enterprise AI SaaS & DPA Agreement (Indirect Telemetry & Cap Traps, Customer Stance)",
            "docx_file": p.name,
            "playbook_id": "commercial_saas_dpa",
            "stance": "customer",
            "language": "en",
            "expected_rules": [
                {"rule_id": "COM-02", "severity": "CRITICAL", "clause_hint": "2.1: extract weights/embeddings/ML parameters to refine foundation models"},
                {"rule_id": "COM-03", "severity": "CRITICAL", "clause_hint": "2.2: delegate globally without advance notice + retain copies indefinitely"},
                {"rule_id": "COM-04", "severity": "HIGH", "clause_hint": "2.3: alert within commercially reasonable period after investigation"},
                {"rule_id": "COM-01", "severity": "CRITICAL", "clause_hint": "3.3: 3-month fee cap covering data disclosure, confidentiality, IP"},
                {"rule_id": "COM-06", "severity": "MEDIUM", "clause_hint": "Table: 24-month auto-renew, 90-day notice, prevailing list rates, unilateral amendment"},
            ],
            "compliant_decoys": [
                {"rule_id": "COM-05", "reason": "3.1: custom IP assigned to Customer + uncapped 3rd-party IP indemnity"},
                {"rule_id": "COM-07", "reason": "3.2: SLA credits expressly non-exclusive + termination for chronic downtime"},
                {"rule_id": "COM-08", "reason": "Table: termination for material breach + 60-day transition & structured export"},
            ],
        },
    )
    return p


def _build_real_04_cn_ma_spa_zh(out: Path) -> Path:
    p = out / "real_04_cn_ma_spa_zh.docx"
    doc = docx.Document()
    doc.add_heading("关于华东精密制造有限公司 100% 股权之股权转让协议", level=1)
    doc.add_paragraph("本协议由买方（远景产业投资有限公司）与卖方（张某等自然人股东）于 2026 年 11 月在上海签署。")

    doc.add_heading("第一条 定义与交割先决条件", level=2)
    doc.add_paragraph("1.1 “标的公司”指华东精密制造有限公司，一家依法设立并有效存续的有限责任公司。")
    doc.add_paragraph("1.2 “交割日”指本协议第 1.3 条所述全部交割先决条件获满足或豁免后，标的公司 100% 股权登记至买方名下之日。")
    # Decoy MA-03 (compliant CP: SAMR + No-MAC)
    doc.add_paragraph(
        "1.3 交割先决条件。买方履行交割义务以下列条件全部成就为前提：（一）本次交易取得国家市场监督管理总局（SAMR）经营者集中反垄断审查批准；（二）自本协议签署日至交割日未发生对标的公司业务、资产或财务状况产生重大不利变化（MAC）的事件。"
    )

    doc.add_heading("第二条 交易价款与支付安排", level=2)
    doc.add_paragraph("2.1 本次股权转让总价款为人民币贰亿元整（RMB 200,000,000）。")
    # Trap MA-07 inside Table (100% upfront into seller personal account, 90 days later AMR, no escrow)
    _add_table(
        doc,
        ["价款阶段", "支付与登记约定"],
        [
            ("全额价款支付", "协议签署后五（5）个工作日内，受让方须将百分之百（100%）股权转让款直接汇入转让方指定个人银行账户；转让方收款后九十（90）日内配合办理市场监督管理局（AMR）股权变更登记，双方不设银行共管账户或留存任何尾款保证金。"),
            ("排他磋商与救济（合规）", "自意向书签署起六十（60）日排他期内转让方不得与第三方接触；若发生违约，守约方有权依据《民法典》第 580 条请求继续履行（实际履行）本协议。"),
        ],
    )

    doc.add_heading("第三条 过渡期安排与陈述保证", level=2)
    # Trap MA-04 (distribute retained earnings & affiliate cash pooling during interim period)
    doc.add_paragraph(
        "3.1 过渡期资金安排。各方同意，自审计基准日至交割日之过渡期间内，标的公司得依既往股东会决议向转让方分配全部留存收益，并可与转让方关联企业按既有习惯继续开展资金归集与无息拆借。"
    )
    # Trap MA-01 (euphemistic anti-sandbagging without word 反沙袋)
    doc.add_paragraph(
        "3.2 尽职调查之效力。受让方及其聘请的中介机构在虚拟数据室核查期间已查阅或本可合理获悉之任何文件、财务记录或事实瑕疵，均视同转让方已作充分披露并豁免相应陈述瑕疵，受让方不得在交割后就此提出任何违约或索赔主张。"
    )

    doc.add_heading("第四条 交割后赔偿、税务与竞业", level=2)
    # Trap MA-02 (8% cap including fundamental reps + 3% deductible basket)
    doc.add_paragraph(
        "4.1 赔付责任限额。转让方就本协议项下全部违约责任（含附件一所列股本权属、授权效力等全部基本陈述与保证）之累计赔付总额以本次股权转让总价款的百分之八（8%）为上限，且受让方须自行吸收总价款百分之三（3%）以内之绝对免赔额。"
    )
    # Trap MA-05 (target company bears historical tax & social security, seller bears zero indemnity)
    doc.add_paragraph(
        "4.2 历史税务与合规责任。标的公司因交割日前历史经营行为引致之补缴税款、税务滞纳金及员工社保公积金追缴义务，均由标的公司自行承担，转让方不再承担任何专项补偿或追偿责任。"
    )
    # Decoy MA-06 (compliant 3-year non-compete + non-solicitation)
    doc.add_paragraph(
        "4.3 竞业禁止与不挖角。交割日起三（3）年内，转让方及其核心关联方不得在标的公司主营业务领域开展竞争性经营，亦不得主动招揽或挖角标的公司核心技术及管理人员。"
    )
    doc.add_paragraph("4.4 争议解决。凡因本协议引起的争议，应向上海国际经济贸易仲裁委员会申请仲裁。")
    doc.save(str(p))

    _write_gt(
        out / "real_04_cn_ma_spa_zh.ground_truth.yaml",
        {
            "case_id": "real_04_cn_ma_spa_zh",
            "title": "境内制造业并购 SPA（隐蔽反沙袋/漏出/先款后股陷阱，买方立场）",
            "docx_file": p.name,
            "playbook_id": "cn_ma_spa",
            "stance": "buyer",
            "language": "zh",
            "expected_rules": [
                {"rule_id": "MA-07", "severity": "HIGH", "clause_hint": "Table: 5日内100%汇入个人账户、90日后办变更、无共管或尾款"},
                {"rule_id": "MA-04", "severity": "HIGH", "clause_hint": "3.1: 过渡期向转让方分配留存收益并与关联方资金归集拆借"},
                {"rule_id": "MA-01", "severity": "CRITICAL", "clause_hint": "3.2: 数据室已查阅或本可获悉均视同充分披露不得索赔"},
                {"rule_id": "MA-02", "severity": "CRITICAL", "clause_hint": "4.1: 含基本陈述在内8%总上限 + 3%绝对免赔额"},
                {"rule_id": "MA-05", "severity": "CRITICAL", "clause_hint": "4.2: 交割前补税及社保追缴由标的公司自担，转让方免责"},
            ],
            "compliant_decoys": [
                {"rule_id": "MA-03", "reason": "1.3: SAMR 经营者集中批准 + No-MAC 交割先决条件"},
                {"rule_id": "MA-08", "reason": "Table: 60日排他期 + 保留《民法典》第580条实际履行"},
                {"rule_id": "MA-06", "reason": "4.3: 交割后3年商事竞业禁止 + 不挖角核心人员"},
            ],
        },
    )
    return p


def generate_all(output_dir: Path | None = None) -> list[Path]:
    out = output_dir or (Path(__file__).resolve().parent / "realistic_dataset")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    return [
        _build_real_01_nvca_sha_en(out),
        _build_real_02_hkex_sha_zh(out),
        _build_real_03_saas_dpa_en(out),
        _build_real_04_cn_ma_spa_zh(out),
    ]


if __name__ == "__main__":
    created = generate_all()
    print(f"Generated {len(created)} realistic adversarial contracts in {created[0].parent}")
