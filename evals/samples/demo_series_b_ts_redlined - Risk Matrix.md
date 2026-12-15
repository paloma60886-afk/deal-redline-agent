# Contract Review Risk Matrix / 合同审阅风险清单

- **Source Document / 源文档**: `pe_01_series_b_ts_en.docx`
- **Redlined Deliverable / 修订稿**: `demo_series_b_ts_redlined.docx`
- **Playbook**: `pe_vc_ts_sha` | **Stance / 立场**: `company`
- **Generated At**: `2026-12-07T00:11:10Z`
- **Summary**: CRITICAL=2 | HIGH=2 | MEDIUM=0 | LOW=0 (Total=4)

| ID | Severity | Rule | Para | Action | Anchor Status | Legal Basis |
|---|---|---|---|---|---|---|
| F003 | CRITICAL | TS-03 Redemption & Founder Personal Liability Overreach | T01-R04-C02-P01 | replace | resolved | 《公司法》及最高法《九民纪要》第 5 条（对赌协议减资程序约束）；《民营经济促进法》及个人破产风险隔离惯例 |
| F004 | CRITICAL | TS-04 HKEX Pre-IPO Special Rights Termination & Restoration Compliance | T01-R05-C02-P01 | replace | resolved | 联交所《新上市申请人指南》（Guide for New Listing Applicants）第 4.2 章（原 HKEX-GL43-12 指引）：撤资权/回购权须于递交上市申请（A1 Filing）时或之前终止；其他特殊权利须于上市时终止。 |
| F001 | HIGH | TS-01 Liquidation Preference (Participating / Excessive Multiple) | T01-R02-C02-P01 | replace | resolved | 市场惯例（早期/成长期股权融资标准为 1x 非参与分配）；《全国法院民商事审判工作会议纪要》及相关公司法司法实践 |
| F002 | HIGH | TS-02 Anti-Dilution Protection (Full Ratchet) | T01-R03-C02-P01 | replace | resolved | 市场惯例（NVCA / HKVCA 标准条款为广义加权平均 Broad-Based Weighted Average） |

## Detailed Clause Revisions / 逐条修订与谈判策略

### F003 · [CRITICAL] TS-03 Redemption & Founder Personal Liability Overreach (`T01-R04-C02-P01`)
- **Legal Basis / 法律与监管依据**: 《公司法》及最高法《九民纪要》第 5 条（对赌协议减资程序约束）；《民营经济促进法》及个人破产风险隔离惯例
- **Review Comment / 风险说明**: 要求创始人承担个人无限连带责任回购义务，或设定过高的复利回购利率（>=12%）、过短的合格上市（QIPO）期限（<=2–3 年），将使创始人面临倾家荡产的个人债务风险。 | 建议：删除创始人个人无限连带责任，明确回购责任由公司承担（受限于法定可分配利润/减资程序），创始人仅以其届时持有公司股权的公允变现价值为限承担补充责任；利率改为单利 6%–8%/年。
- **Verbatim Anchor / 原文摘录**: `If a Qualified IPO does not occur within 36 months, Investors may require redemption at Original Issue Price plus 15% per annum compounded annually, and the Founders shall assume unlimited personal joint and several liability for such redemption price.`
- **Primary Revision / 建议修订**: Upon a Redemption Event, the Company shall redeem the Preferred Shares out of legally available funds at 1x Original Issue Price plus 8% simple interest per annum. Absent adjudicated intentional fraud, the Founders' liability shall be strictly capped at the realizable value of the Company equity then held directly or indirectly by such Founder.
- **Fallback Position / 退让底线**: Founders' redemption obligation shall be limited to 8% simple interest and strictly non-recourse to personal assets other than their equity holdings in the Company, absent fraud.

### F004 · [CRITICAL] TS-04 HKEX Pre-IPO Special Rights Termination & Restoration Compliance (`T01-R05-C02-P01`)
- **Legal Basis / 法律与监管依据**: 联交所《新上市申请人指南》（Guide for New Listing Applicants）第 4.2 章（原 HKEX-GL43-12 指引）：撤资权/回购权须于递交上市申请（A1 Filing）时或之前终止；其他特殊权利须于上市时终止。
- **Review Comment / 风险说明**: 港股上市规则严禁投资方在上市后保留任何非全体股东共享的特殊权利，且撤资权（回购权/赎回权）必须在正式递交 A1 上市申请之日或之前终止（仅可约定在上市申请撤回/失效等特定情形下恢复），不能等到“上市时（upon Listing）”才终止，亦不得允许某些特殊权利在上市后继续存续。 | 建议：严格区分两类时间节点：（1）撤资权/回购权必须在公司向联交所正式提交上市申请（A1 Filing）当日或之前自动终止，仅可在申请被撤回、拒绝或失效满一定期限后恢复；（2）其他一切特殊权利最迟于上市（Listing）完成之时自动且不可逆地终止。
- **Verbatim Anchor / 原文摘录**: `In anticipation of a Hong Kong Listing, Investors agree that all divestment and redemption rights shall terminate only upon the completion of Listing, and Investor veto and information rights shall survive Listing.`
- **Primary Revision / 建议修订**: In compliance with Chapter 4.2 of the HKEX Guide for New Listing Applicants (formerly HKEX-GL43-12): (a) all divestment and redemption rights shall automatically terminate on or prior to the date of the first formal submission of the listing application (A1 Filing) to HKEX, and may only be restored if such listing application is withdrawn, rejected, or lapses; and (b) all other special rights granted to the Investors shall automatically and permanently terminate upon Listing, such that all shareholders rank pari passu post-Listing.
- **Fallback Position / 退让底线**: Divestment rights terminate immediately prior to A1 Filing (restorable upon withdrawal, rejection, or lapse after 12 months); all other special rights terminate automatically upon Listing.

### F001 · [HIGH] TS-01 Liquidation Preference (Participating / Excessive Multiple) (`T01-R02-C02-P01`)
- **Legal Basis / 法律与监管依据**: 市场惯例（早期/成长期股权融资标准为 1x 非参与分配）；《全国法院民商事审判工作会议纪要》及相关公司法司法实践
- **Review Comment / 风险说明**: 投资方要求超过 1 倍（如 1.5x、2x）的清算优先额，或在拿回优先清算额后继续按持股比例参与剩余财产分配（Participating / Double-Dipping），严重摊薄创始人与普通股团队在并购或清算退出时的收益。 | 建议：修改为“1 倍（1x）原始投资额加已宣布未派发股息，与按转换后普通股比例可分得金额两者孰高（1x non-participating）”。
- **Verbatim Anchor / 原文摘录**: `Upon any Liquidation Event, holders of Series B Preferred Shares shall receive 2x the Original Issue Price plus declared dividends, and thereafter participate pro rata with Ordinary Shares in all remaining assets without cap.`
- **Primary Revision / 建议修订**: Each holder of Preferred Shares shall be entitled to receive, prior and in preference to Ordinary Shares, an amount equal to the greater of (i) 1x the Original Issue Price plus declared and unpaid dividends, or (ii) such amount per share as would have been payable had all Preferred Shares been converted into Ordinary Shares immediately prior to such Liquidation Event (1x non-participating).
- **Fallback Position / 退让底线**: After payment of 1x the Original Issue Price, holders of Preferred Shares may participate pro rata with Ordinary Shares until aggregate proceeds reach a cap of 2.5x the Original Issue Price.

### F002 · [HIGH] TS-02 Anti-Dilution Protection (Full Ratchet) (`T01-R03-C02-P01`)
- **Legal Basis / 法律与监管依据**: 市场惯例（NVCA / HKVCA 标准条款为广义加权平均 Broad-Based Weighted Average）
- **Review Comment / 风险说明**: 存在完全棘轮（Full Ratchet）反稀释机制，即只要后续出现哪怕极小金额的低价融资，前轮全部优先股转换价格均直接下调至该最低价，极易导致创始人股权在过桥融资中发生雪崩式稀释；或未豁免员工持股计划（ESOP）、拆股等常规发行。 | 建议：将反稀释公式改为“广义加权平均（Broad-Based Weighted Average）”，并明确列出 ESOP、股息派发、战略合作认股权证等豁免情形。
- **Verbatim Anchor / 原文摘录**: `In any down-round financing, the Conversion Price of Series B Preferred Shares shall be adjusted on a full-ratchet basis directly to the lowest new issuance price with no carve-out for ESOP issuances.`
- **Primary Revision / 建议修订**: In the event of a down-round issuance at a price below the applicable Conversion Price, the Conversion Price shall be adjusted on a broad-based weighted average basis, subject to customary carve-outs including Board-approved ESOP issuances, share splits, and strategic issuances.
- **Fallback Position / 退让底线**: Adjustment shall be calculated on a narrow-based weighted average basis with customary carve-outs for Board-approved ESOP up to 15% of post-closing share capital.
