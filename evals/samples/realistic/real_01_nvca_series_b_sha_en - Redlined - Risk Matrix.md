# Contract Review Risk Matrix / 合同审阅风险清单

- **Source Document / 源文档**: `real_01_nvca_series_b_sha_en.docx`
- **Redlined Deliverable / 修订稿**: `real_01_nvca_series_b_sha_en - Redlined.docx`
- **Playbook**: `pe_vc_ts_sha` | **Stance / 立场**: `company`
- **Generated At**: `2026-12-07T21:50:14Z`
- **Summary**: CRITICAL=2 | HIGH=5 | MEDIUM=0 | LOW=0 (Total=7)

| ID | Severity | Rule | Para | Action | Anchor Status | Legal Basis |
|---|---|---|---|---|---|---|
| F004 | CRITICAL | TS-03 Redemption & Founder Personal Liability Overreach | P022 | replace | resolved | 《公司法》及最高法《九民纪要》第 5 条（对赌协议减资程序约束）；《民营经济促进法》及个人破产风险隔离惯例 |
| F005 | CRITICAL | TS-04 HKEX Pre-IPO Special Rights Termination & Restoration Compliance | P028 | replace | resolved | 联交所《新上市申请人指南》（Guide for New Listing Applicants）第 4.2 章（原 HKEX-GL43-12 指引）：撤资权/回购权须于递交上市申请（A1 Filing）时或之前终止；其他特殊权利须于上市时终止。 |
| F001 | HIGH | TS-01 Liquidation Preference (Participating / Excessive Multiple) | P018 | replace | resolved | 市场惯例（早期/成长期股权融资标准为 1x 非参与分配）；《全国法院民商事审判工作会议纪要》及相关公司法司法实践 |
| F002 | HIGH | TS-02 Anti-Dilution Protection (Full Ratchet) | P008 | replace | resolved | 市场惯例（NVCA / HKVCA 标准条款为广义加权平均 Broad-Based Weighted Average） |
| F003 | HIGH | TS-02 Anti-Dilution Protection (Full Ratchet) | P019 | replace | resolved | 市场惯例（NVCA / HKVCA 标准条款为广义加权平均 Broad-Based Weighted Average） |
| F006 | HIGH | TS-05 Overbroad Protective Provisions & Veto Rights | T01-R03-C02-P01 | replace | resolved | 公司治理效率与开曼/香港法下董事会经营决策权原则；投融资市场惯例（重大事项列举清单 + 金额门槛 + 持股比例日落条款） |
| F007 | HIGH | TS-05 Overbroad Protective Provisions & Veto Rights | T01-R03-C02-P01 | replace | resolved | 公司治理效率原则；投融资市场惯例（重大事项列举清单 + 金额门槛 + 持股比例日落条款） |

## Detailed Clause Revisions / 逐条修订与谈判策略

### F004 · [CRITICAL] TS-03 Redemption & Founder Personal Liability Overreach (`P022`)
- **Legal Basis / 法律与监管依据**: 《公司法》及最高法《九民纪要》第 5 条（对赌协议减资程序约束）；《民营经济促进法》及个人破产风险隔离惯例
- **Review Comment / 风险说明**: 第 3.1 条设定年化 12% 半年复利回购利率、36 个月较短 QIPO 期限，且要求 Key Holders 以其全部个人及家庭财产对公司可分配储备不足部分承担无条件连带差额担保，创始人个人破产风险极高。建议将利率降为 8% 单利、明确公司回购受限于合法可用资金与减资程序，并将创始人补充责任严格限定于其届时所持公司股权变现价值（故意欺诈除外）；同时建议同步争取将 36 个月 QIPO 期限延长至 48–60 个月。
- **Verbatim Anchor / 原文摘录**: `twelve percent (12%) per annum compounded semi-annually; and to the extent the Company lacks legally available reserves, each Key Holder unconditionally guarantees payment of any deficiency out of all personal and household assets.`
- **Primary Revision / 建议修订**: eight percent (8%) simple interest per annum (less any declared and paid dividends), out of legally available funds (subject to statutory capital reduction procedures where applicable). Absent adjudicated intentional fraud by a Key Holder, any supplementary liability of each Key Holder shall be strictly capped at the realizable value of the Company equity then held directly or indirectly by such Key Holder, with no recourse to any Key Holder's personal or household assets.
- **Fallback Position / 退让底线**: eight percent (8%) simple interest per annum out of legally available funds; provided that, absent adjudicated intentional fraud or willful material breach, each Key Holder's personal liability shall be strictly non-recourse to personal or household assets and capped at the realizable value of the Company equity held by such Key Holder.

### F005 · [CRITICAL] TS-04 HKEX Pre-IPO Special Rights Termination & Restoration Compliance (`P028`)
- **Legal Basis / 法律与监管依据**: 联交所《新上市申请人指南》（Guide for New Listing Applicants）第 4.2 章（原 HKEX-GL43-12 指引）：撤资权/回购权须于递交上市申请（A1 Filing）时或之前终止；其他特殊权利须于上市时终止。
- **Review Comment / 风险说明**: 第 4.4 条交叉引用第 1.12 条“Termination Date”（即联交所主板挂牌上市日），将第 3.1 条回购/撤资权约定为在挂牌上市日方才终止，违反联交所《新上市申请人指南》第 4.2 章（原 GL43-12）硬性合规要求。撤资权与回购权必须在首次正式递交 A1 上市申请之日或之前自动终止（仅可在申请撤回、被拒或失效时恢复），其他特殊权利则于 Termination Date 永久终止。
- **Verbatim Anchor / 原文摘录**: `, including all redemption and put options under Section 3.1, shall automatically cease and terminate on the Termination Date (as defined in Section 1.12).`
- **Primary Revision / 建议修订**:  (other than redemption and put options under Section 3.1) shall automatically and permanently cease and terminate on the Termination Date (as defined in Section 1.12), while all redemption and put options under Section 3.1 (and any other divestment rights) shall automatically terminate on or prior to the date of the Company's first formal submission of a listing application (A1 Filing) to HKEX and may only be restored if such listing application is withdrawn, rejected, or lapses.
- **Fallback Position / 退让底线**: (other than divestment rights) shall automatically and permanently terminate on the Termination Date, while all redemption and put options under Section 3.1 shall automatically terminate immediately prior to the first A1 Filing with HKEX (restorable only if the listing application is withdrawn, rejected, or lapses after twelve (12) months).

### F001 · [HIGH] TS-01 Liquidation Preference (Participating / Excessive Multiple) (`P018`)
- **Legal Basis / 法律与监管依据**: 市场惯例（早期/成长期股权融资标准为 1x 非参与分配）；《全国法院民商事审判工作会议纪要》及相关公司法司法实践
- **Review Comment / 风险说明**: 第 2.2 条设置 150%（1.5x）清算优先倍数且允许完全参与剩余分配（Participating / Double-Dipping），严重摊薄普通股团队及创始人在并购或清算时的收益。建议修改为标准的 1x 非参与优先分配（1x 原始投资额加已宣派未付股息，与转股后按比例分配两者孰高）。
- **Verbatim Anchor / 原文摘录**: `one hundred fifty percent (150%) of its Original Issue Price plus declared but unpaid dividends, and shall thereafter share ratably on an as-converted basis in all remaining distributable proceeds alongside Ordinary Shares.`
- **Primary Revision / 建议修订**: the greater of (i) one hundred percent (100%) (1x) of its Original Issue Price plus declared but unpaid dividends, or (ii) such amount per share as would have been payable had all Series B Preferred Shares been converted into Ordinary Shares immediately prior to such Liquidation Event (1x non-participating), and shall not thereafter participate in any remaining distributable proceeds.
- **Fallback Position / 退让底线**: 100% (1x) of its Original Issue Price plus declared but unpaid dividends, and may thereafter participate pro rata on an as-converted basis in remaining distributable proceeds until aggregate liquidation proceeds received by such holder reach a cap of 2.5x its Original Issue Price.

### F002 · [HIGH] TS-02 Anti-Dilution Protection (Full Ratchet) (`P008`)
- **Legal Basis / 法律与监管依据**: 市场惯例（NVCA / HKVCA 标准条款为广义加权平均 Broad-Based Weighted Average）
- **Review Comment / 风险说明**: 第 1.5 条“Dilutive Issuance”定义将公司员工股权激励计划（Equity Incentive Plan）项下授予的期权、RSU 及股份明确纳入稀释发行范围，且缺少拆股、合并、派息及经董事会批准的战略发行等常规豁免（Excluded Issuances），导致员工激励落地即触发反稀释调整。建议将该等常规发行明确豁免。
- **Verbatim Anchor / 原文摘录**: `and for the avoidance of doubt shall include options, restricted share units, or shares issued under the Company's Equity Incentive Plan.`
- **Primary Revision / 建议修订**: but shall exclude (i) options, restricted share units, or Ordinary Shares issued under the Company's Board-approved Equity Incentive Plan, (ii) share splits, share consolidations, or share dividends, and (iii) strategic issuances or warrants approved by the Board.
- **Fallback Position / 退让底线**: but shall exclude options, restricted share units, or Ordinary Shares issued under the Company's Board-approved Equity Incentive Plan (up to 15% of post-Closing share capital) and customary share splits or issuances approved by the Investors.

### F003 · [HIGH] TS-02 Anti-Dilution Protection (Full Ratchet) (`P019`)
- **Legal Basis / 法律与监管依据**: 市场惯例（NVCA / HKVCA 标准条款为广义加权平均 Broad-Based Weighted Average）
- **Review Comment / 风险说明**: 第 2.3 条采用完全棘轮（Full Ratchet）反稀释机制，无论低价增资规模大小均将全部 Series B Preferred Shares 转换价直接下调至最低发行价，易在后续融资中引发雪崩式稀释。建议修改为广义加权平均（Broad-Based Weighted Average）公式。
- **Verbatim Anchor / 原文摘录**: `shall be reset to the lowest per-share subscription price paid in such Dilutive Issuance, regardless of the aggregate proceeds raised.`
- **Primary Revision / 建议修订**: shall be adjusted on a broad-based weighted average basis in accordance with customary market formula, taking into account the aggregate proceeds raised and total fully-diluted share capital.
- **Fallback Position / 退让底线**: shall be adjusted on a narrow-based weighted average basis in accordance with customary market formula.

### F006 · [HIGH] TS-05 Overbroad Protective Provisions & Veto Rights (`T01-R03-C02-P01`)
- **Legal Basis / 法律与监管依据**: 公司治理效率与开曼/香港法下董事会经营决策权原则；投融资市场惯例（重大事项列举清单 + 金额门槛 + 持股比例日落条款）
- **Review Comment / 风险说明**: 治理附表“Operational Approvals”将单笔超过 10 万美元的日常商业合同及普通非高管员工招聘纳入投资方一票否决范围，严重干预公司日常运营效率。建议将保护性条款限定于核心治理与重大资本/预算外交易事项（金额门槛提升至人民币 500 万元或等值美元以上），排除日常经营及非高管招聘。
- **Verbatim Anchor / 原文摘录**: `any commercial contract exceeding USD 100,000 or hire any non-executive staff`
- **Primary Revision / 建议修订**: any fundamental corporate action (charter amendments, capital changes, M&A, or dissolution) or any unbudgeted expenditure or indebtedness exceeding RMB 5,000,000 (or USD equivalent), excluding ordinary-course commercial contracts, budgeted expenditures, and non-executive hiring,
- **Fallback Position / 退让底线**: any fundamental corporate action or unbudgeted expenditure or indebtedness exceeding RMB 3,000,000 (or USD equivalent), excluding ordinary-course contracts and non-executive hiring,

### F007 · [HIGH] TS-05 Overbroad Protective Provisions & Veto Rights (`T01-R03-C02-P01`)
- **Legal Basis / 法律与监管依据**: 公司治理效率原则；投融资市场惯例（重大事项列举清单 + 金额门槛 + 持股比例日落条款）
- **Review Comment / 风险说明**: 治理附表“Operational Approvals”要求全部 Series B 投资方一致同意（即赋予任一单个投资方一票否决权）且未设置持股比例日落条款（Sunset）。建议改为合计持有过半数（>50%）Series B Preferred Shares 的股东同意，并增加持股低于 5% 时否决权自动终止的日落条款。
- **Verbatim Anchor / 原文摘录**: `unanimous consent of every Series B holder.`
- **Primary Revision / 建议修订**: consent of holders of a majority (>50%) of the Series B Preferred Shares (voting together as a single class), which approval right shall automatically terminate if the Investors' aggregate shareholding falls below 5% of the Company's total share capital.
- **Fallback Position / 退让底线**: consent of holders of at least two-thirds (2/3) of the Series B Preferred Shares, which approval right shall automatically terminate if the Investors' aggregate shareholding falls below 3% of the Company's total share capital.
