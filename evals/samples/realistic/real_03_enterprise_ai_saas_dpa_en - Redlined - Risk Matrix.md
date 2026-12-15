# Contract Review Risk Matrix / 合同审阅风险清单

- **Source Document / 源文档**: `real_03_enterprise_ai_saas_dpa_en.docx`
- **Redlined Deliverable / 修订稿**: `real_03_enterprise_ai_saas_dpa_en - Redlined.docx`
- **Playbook**: `commercial_saas_dpa` | **Stance / 立场**: `customer`
- **Generated At**: `2026-12-07T21:50:14Z`
- **Summary**: CRITICAL=6 | HIGH=1 | MEDIUM=2 | LOW=0 (Total=9)

| ID | Severity | Rule | Para | Action | Anchor Status | Legal Basis |
|---|---|---|---|---|---|---|
| F001 | CRITICAL | COM-01 Liability Cap & Super-Cap / Carve-outs | P014 | replace | resolved | 《民法典》第 506 条、第 584 条；企业 B2B SaaS 采购风险分配标准惯例 |
| F002 | CRITICAL | COM-02 Customer Data Ownership & AI Model Training Trap | P005 | replace | resolved | 《生成式人工智能服务管理暂行办法》第 7 条；《数据安全法》第 32 条；《个人信息保护法》 |
| F003 | CRITICAL | COM-02 Customer Data Ownership & AI Model Training Trap | P008 | replace | resolved | 《生成式人工智能服务管理暂行办法》第 7 条；《数据安全法》第 32 条；《个人信息保护法》 |
| F004 | CRITICAL | COM-02 Customer Data Ownership & AI Model Training Trap | P008 | replace | resolved | 《生成式人工智能服务管理暂行办法》第 7 条；《数据安全法》第 32 条；《个人信息保护法》 |
| F005 | CRITICAL | COM-03 PIPL Sub-processing, Cross-Border Transfer & Deletion Compliance | P009 | replace | resolved | 《个人信息保护法》（PIPL）第 21 条（委托处理与转委托须获同意）、第 38–40 条（跨境传输安全评估/标准合同/认证）、第 59 条（受托人返还或删除义务） |
| F006 | CRITICAL | COM-03 PIPL Sub-processing, Cross-Border Transfer & Deletion Compliance | P009 | replace | resolved | 《个人信息保护法》（PIPL）第 21 条（委托处理与转委托须获同意）、第 38–40 条（跨境传输安全评估/标准合同/认证）、第 59 条（受托人返还或删除义务） |
| F007 | HIGH | COM-04 Data Security Incident Notification SLA Ambiguity | P010 | replace | resolved | 《网络安全法》第 42 条；《个人信息保护法》第 57 条；《网络数据安全管理条例》应急通报时限要求 |
| F008 | MEDIUM | COM-06 Silent Auto-Renewal & Unilateral Price/Terms Modification | T01-R02-C02-P01 | replace | resolved | 《民法典》第 496–498 条（格式条款提示说明义务）、合同变更双方合意原则 |
| F009 | MEDIUM | COM-06 Silent Auto-Renewal & Unilateral Price/Terms Modification | T01-R02-C02-P01 | replace | resolved | 《民法典》第 496–498 条（格式条款提示说明义务）、合同变更双方合意原则 |

## Detailed Clause Revisions / 逐条修订与谈判策略

### F001 · [CRITICAL] COM-01 Liability Cap & Super-Cap / Carve-outs (`P014`)
- **Legal Basis / 法律与监管依据**: 《民法典》第 506 条、第 584 条；企业 B2B SaaS 采购风险分配标准惯例
- **Review Comment / 风险说明**: 第 3.3 条将供应商累计赔偿上限压低至仅 3 个月实付服务费，且明确将未经授权个人信息泄露、保密违约及第三方知识产权侵权赔偿均纳入该普通上限（且与第 3.1 条无上限 IP 赔偿担保相冲突）。建议将一般责任上限提高至前 12 个月已付及应付服务费总额，并将第三方 IP 侵权、保密与数据安全违约、故意/欺诈/重大过失列为责任上限例外。
- **Verbatim Anchor / 原文摘录**: `the fees actually paid by Customer during the three (3) months immediately preceding the claim, and this cap covers all causes of action including unauthorized personal data disclosure, breach of confidentiality, and third-party intellectual property claims.`
- **Primary Revision / 建议修订**: the total fees paid or payable by Customer during the twelve (12) months immediately preceding the claim; provided, however, that such limitation of liability shall not apply to (i) Provider's third-party intellectual property indemnification obligations under Section 3.1, (ii) breaches of confidentiality, data protection, or cybersecurity obligations (including unauthorized personal data disclosure), or (iii) losses arising from willful misconduct, fraud, or gross negligence, or liability that cannot be limited under applicable PRC law.
- **Fallback Position / 退让底线**: the total fees paid or payable by Customer during the twelve (12) months immediately preceding the claim; provided that (i) a super-cap equal to the greater of 3x such twelve (12) months' fees or RMB 3,000,000 shall apply to breaches of confidentiality and data protection/security obligations, and (ii) third-party IP indemnification under Section 3.1, fraud, willful misconduct, and gross negligence shall remain uncapped.

### F002 · [CRITICAL] COM-02 Customer Data Ownership & AI Model Training Trap (`P005`)
- **Legal Basis / 法律与监管依据**: 《生成式人工智能服务管理暂行办法》第 7 条；《数据安全法》第 32 条；《个人信息保护法》
- **Review Comment / 风险说明**: 第 1.2 条“Derived Telemetry”定义允许从 Customer Content 中提取统计权重、向量嵌入（embeddings）及机器学习参数，为第 2.1 条模型训练留出定义后门。建议将 Derived Telemetry 严格限缩为不含任何业务文本、个人信息或客户内容表征的纯系统性能与运维遥测指标。
- **Verbatim Anchor / 原文摘录**: `statistical weights, embeddings, and generalized machine-learning parameters extracted from`
- **Primary Revision / 建议修订**: non-content system performance and operational metrics (such as API latency and error counts) containing no business text, personal data, or representations of
- **Fallback Position / 退让底线**: non-content operational telemetry (such as service uptime, API latency, and error counts) containing no business text, prompts, outputs, embeddings, or personal data derived from

### F003 · [CRITICAL] COM-02 Customer Data Ownership & AI Model Training Trap (`P008`)
- **Legal Basis / 法律与监管依据**: 《生成式人工智能服务管理暂行办法》第 7 条；《数据安全法》第 32 条；《个人信息保护法》
- **Review Comment / 风险说明**: 第 2.1 条仅确认客户对“raw inputs”保留所有权，未涵盖提示词、上传文档及平台输出结果等全部 Customer Content。建议明确客户对其全部 Customer Content 享有唯一排他所有权。
- **Verbatim Anchor / 原文摘录**: `title to raw inputs`
- **Primary Revision / 建议修订**: sole and exclusive ownership of all Customer Content (including all inputs, prompts, uploaded documents, personal data, and outputs)
- **Fallback Position / 退让底线**: sole and exclusive ownership of all Customer Content (including prompts, uploaded documents, personal data, and outputs)

### F004 · [CRITICAL] COM-02 Customer Data Ownership & AI Model Training Trap (`P008`)
- **Legal Basis / 法律与监管依据**: 《生成式人工智能服务管理暂行办法》第 7 条；《数据安全法》第 32 条；《个人信息保护法》
- **Review Comment / 风险说明**: 第 2.1 条允许供应商从客户内容中提取权重、向量嵌入及参数用于改进其商业基础大模型，存在严重商业秘密与个人信息反向泄露风险。建议严禁将任何 Customer Content（无论是否经过脱敏或匿名化）用于训练、微调或改进 AI/ML 模型。
- **Verbatim Anchor / 原文摘录**: `Provider may extract statistical weights, embeddings, and generalized machine-learning parameters from Customer Content to refine and improve Provider's commercial foundation models.`
- **Primary Revision / 建议修订**: Provider shall process Customer Content solely to provide the Services to Customer and is strictly prohibited from extracting weights or embeddings from, or using any Customer Content (whether raw, de-identified, or anonymized) to train, fine-tune, evaluate, or improve any machine-learning or commercial foundation models.
- **Fallback Position / 退让底线**: Provider shall not use any Customer Content (including inputs, prompts, or outputs) for AI model training or algorithm optimization without Customer's explicit prior written consent, and may collect only non-content operational telemetry for service uptime monitoring.

### F005 · [CRITICAL] COM-03 PIPL Sub-processing, Cross-Border Transfer & Deletion Compliance (`P009`)
- **Legal Basis / 法律与监管依据**: 《个人信息保护法》（PIPL）第 21 条（委托处理与转委托须获同意）、第 38–40 条（跨境传输安全评估/标准合同/认证）、第 59 条（受托人返还或删除义务）
- **Review Comment / 风险说明**: 第 2.2 条允许供应商不经事先通知即向全球第三方分包商转委托处理含员工个人信息在内的客户内容，违反《个人信息保护法》第 21 条（转委托须获同意）及第 38–40 条（跨境传输法定合规路径）。建议要求转委托须经客户事先书面同意且供应商承担连带责任，并明确数据默认留存中国大陆境内，跨境传输须获客户书面批准并完成法定程序。
- **Verbatim Anchor / 原文摘录**: `Provider may delegate processing of Customer Content, including employee personal records, to affiliated or third-party cloud sub-contractors globally without advance notice to Customer`
- **Primary Revision / 建议修订**: Provider shall not sub-contract or delegate processing of Customer Content (including employee personal data) to any affiliated or third-party sub-processor without Customer's prior written consent (and Provider shall remain fully and jointly liable for all acts and omissions of any approved sub-processor). All Customer Content shall be stored and processed strictly within Mainland China unless expressly approved in writing by Customer with valid statutory cross-border transfer mechanisms completed under the PRC Personal Information Protection Law (PIPL)
- **Fallback Position / 退让底线**: Provider may engage only approved sub-processors listed in an agreed schedule and shall provide at least thirty (30) days' prior written notice of any new or replacement sub-processor (with Customer having a fifteen (15) day right to object on reasonable data-security grounds and terminate affected Services without penalty), remains fully liable for sub-processors, and shall store and process all Customer Content strictly within Mainland China

### F006 · [CRITICAL] COM-03 PIPL Sub-processing, Cross-Border Transfer & Deletion Compliance (`P009`)
- **Legal Basis / 法律与监管依据**: 《个人信息保护法》（PIPL）第 21 条（委托处理与转委托须获同意）、第 38–40 条（跨境传输安全评估/标准合同/认证）、第 59 条（受托人返还或删除义务）
- **Review Comment / 风险说明**: 第 2.2 条允许供应商在协议终止后无限期保留加密归档副本，违反《个人信息保护法》第 59 条受托人终止后返还或删除义务。建议约定协议终止或到期后 30 日内完整返还并不可逆删除全部数据及备份，且出具书面销毁证明。
- **Verbatim Anchor / 原文摘录**: `may retain encrypted archival copies indefinitely following expiration of this MSA.`
- **Primary Revision / 建议修订**: within thirty (30) days following expiration or termination of this MSA, Provider shall return to Customer and irreversibly delete all Customer Content and personal data (including all archival and backup copies) from its systems and provide written certification of deletion signed by an authorized representative.
- **Fallback Position / 退让底线**: within thirty (30) days following expiration or termination of this MSA, Provider shall return and irreversibly delete all Customer Content and personal data (including backups) and confirm deletion in writing.

### F007 · [HIGH] COM-04 Data Security Incident Notification SLA Ambiguity (`P010`)
- **Legal Basis / 法律与监管依据**: 《网络安全法》第 42 条；《个人信息保护法》第 57 条；《网络数据安全管理条例》应急通报时限要求
- **Review Comment / 风险说明**: 第 2.3 条将安全事件通知时限设定为“完成内部根因调查后的商业合理期限内”，既无明确小时数硬指标，又将起算点延迟至内部调查结束之后，极易导致客户错过法定 72 小时监管上报窗口。建议改为发现或合理怀疑发生安全事件后 24 小时内（最迟不超过 48 小时）书面通知并配合处置上报。
- **Verbatim Anchor / 原文摘录**: `within a commercially reasonable period after concluding its internal root-cause investigation.`
- **Primary Revision / 建议修订**: in writing within twenty-four (24) hours (and in no event later than forty-eight (48) hours) after becoming aware of or reasonably suspecting such incident (without awaiting completion of internal root-cause investigation), providing details of the incident, affected data scope, and remedial measures, and shall cooperate fully with Customer's investigation and regulatory reporting obligations.
- **Fallback Position / 退让底线**: in writing without undue delay and in no event later than forty-eight (48) hours after discovering or reasonably suspecting such incident, and shall promptly provide affected data scope updates and cooperate with Customer's remediation and regulatory reporting.

### F008 · [MEDIUM] COM-06 Silent Auto-Renewal & Unilateral Price/Terms Modification (`T01-R02-C02-P01`)
- **Legal Basis / 法律与监管依据**: 《民法典》第 496–498 条（格式条款提示说明义务）、合同变更双方合意原则
- **Review Comment / 风险说明**: Order Form 附表设定了长达 24 个月的自动续约周期及提前 90 天通知的严苛不续约窗口，存在隐蔽捆绑续约风险。建议取消强制自动续约，改为到期前经双方提前 30 日书面确认方可续约。
- **Verbatim Anchor / 原文摘录**: `renews automatically for successive twenty-four (24) month periods unless Customer provides written cancellation notice at least ninety (90) days prior to renewal`
- **Primary Revision / 建议修订**: may be renewed for successive twelve (12) month terms solely upon mutual written confirmation by both parties at least thirty (30) days prior to expiration (no silent auto-renewal)
- **Fallback Position / 退让底线**: renews automatically for successive twelve (12) month periods only if Provider delivers a written renewal reminder at least forty-five (45) days prior to expiration and Customer does not opt out in writing up to fifteen (15) days before expiration (without penalty)

### F009 · [MEDIUM] COM-06 Silent Auto-Renewal & Unilateral Price/Terms Modification (`T01-R02-C02-P01`)
- **Legal Basis / 法律与监管依据**: 《民法典》第 496–498 条（格式条款提示说明义务）、合同变更双方合意原则
- **Review Comment / 风险说明**: Order Form 附表允许供应商按届时挂牌价无上限自动续约并单方通过在线发布修改协议条款，缺乏价格锁定与变更合意保护。建议限定续约涨幅不超过 5% 且实质性条款变更须经双方书面签署补充协议。
- **Verbatim Anchor / 原文摘录**: `at Provider's prevailing list rates, and Provider may amend online terms upon publication.`
- **Primary Revision / 建议修订**: at pricing mutually agreed in writing (with any renewal price increase capped at 5%), and any material amendment to this MSA or online terms shall require a written amendment signed by authorized representatives of both parties.
- **Fallback Position / 退让底线**: with any renewal unit price increase capped at 5% over the prior term's rates, and no material modification to binding legal or commercial terms shall take effect without a mutually signed written amendment.
