# Deal Redline Agent

> **面向非诉交易律师的合同智能审阅与原生 Word 修订工作台**  
> *Playbook-Guided Legal Review · Surgical Word Track Changes & Comments · Empirical Benchmark*

`deal-redline-agent` (`v0.3.0`) 是一个面向 **PE/VC 股权投融资、境内并购（M&A）及企业商事合同** 场景的 Legal AI 辅助审阅系统。它采用**“法律语义判断交给受 Playbook 约束的审阅引擎，底层文档交付交给确定性 Word 修订引擎”**的混合架构，专注解决传统 AI 改合同的三大痛点：

1. **局部手术刀式修订（不破坏原稿结构）**：强制只修改有缺陷的短语或子句，完整保留原合同的定义条款（Definitions）、条款编号、主体简称与交叉引用，拒绝“把整段原文删掉贴模板”。
2. **原生 Word / WPS 修订与批注（交付即用）**：直接生成可在 Microsoft Word / WPS 中逐条**“接受 / 拒绝修订”**的红线稿及右侧结构化批注（完整支持 Word 表格条款、加粗/斜体格式保留与写前自动备份）。
3. **分立场审查 + 商业退让底线（Playbook & Fallback）**：严格锁定交易立场（如买方 vs 卖方、公司方 vs 投资方），每条修改意见均附带法律依据、首选修订措辞、谈判退让底线（Fallback）及《风险谈判清单》。

---

## 成果样本直达（4 份高仿真长合同实测交付物）

以下样本均由系统对多章节长合同（含定义条款、交叉引用、附表与委婉措辞）直接生成，并全部通过 Word 结构完整性校验：

| 交易场景 | 审查立场 | 原生 Word 修订稿（可逐条接受/拒绝） | 风险谈判清单（含 Fallback） |
|---|---|---|---|
| **英文 B 轮股东协议（NVCA Series B SHA）** | 公司方 (`company`) | [real_01_nvca_series_b_sha_en - Redlined.docx](evals/samples/realistic/real_01_nvca_series_b_sha_en%20-%20Redlined.docx) | [Risk Matrix](evals/samples/realistic/real_01_nvca_series_b_sha_en%20-%20Redlined%20-%20Risk%20Matrix.md) |
| **中文 Pre-IPO 股东协议（含港股退出衔接）** | 公司方 / Pre-IPO (`hk_ipo_counsel`) | [real_02_hkex_pre_ipo_sha_zh - Redlined.docx](evals/samples/realistic/real_02_hkex_pre_ipo_sha_zh%20-%20Redlined.docx) | [Risk Matrix](evals/samples/realistic/real_02_hkex_pre_ipo_sha_zh%20-%20Redlined%20-%20Risk%20Matrix.md) |
| **境内并购股权转让协议（PRC M&A SPA）** | 买方 (`buyer`) | [real_04_cn_ma_spa_zh - Redlined.docx](evals/samples/realistic/real_04_cn_ma_spa_zh%20-%20Redlined.docx) | [Risk Matrix](evals/samples/realistic/real_04_cn_ma_spa_zh%20-%20Redlined%20-%20Risk%20Matrix.md) |
| **企业级 AI SaaS 与数据合规协议（DPA）** | 采购方 (`customer`) | [real_03_enterprise_ai_saas_dpa_en - Redlined.docx](evals/samples/realistic/real_03_enterprise_ai_saas_dpa_en%20-%20Redlined.docx) | [Risk Matrix](evals/samples/realistic/real_03_enterprise_ai_saas_dpa_en%20-%20Redlined%20-%20Risk%20Matrix.md) |

---

## 覆盖的法律审查手册（3 套 Playbook · 32 条分立场规则）

- **1. PE/VC 股权投融资（TS / SHA，`pe_vc_ts_sha`，12 条）**
  - **覆盖立场**：`company`（融资方）/ `investor`（投资方）/ `hk_ipo_counsel`（Pre-IPO 港股退出衔接视角）
  - **核心审查点**：清算优先权（1x 非参与 vs 多倍参与）、反稀释机制（加权平均 vs 完全棘轮及 ESOP 豁免）、回购利率与创始人个人连带责任隔离、保护性条款与日落机制、领售权估值底价、成熟期与竞业补偿，以及 **Pre-IPO 退出合规衔接**（按联交所《新上市申请人指南》第 4.2 章核查撤资权须在 A1 递表前终止）。
- **2. 境内并购股权转让协议（PRC M&A SPA，`cn_ma_spa`，10 条）**
  - **覆盖立场**：`buyer`（买方）/ `seller`（卖方）
  - **核心审查点**：反沙袋（Pro-Sandbagging）与合理核查知晓、分层赔偿上限与基本陈述/欺诈豁免、SAMR 反垄断及 No-MAC 交割先决条件、过渡期防价值漏损（No-Leakage）、交割前历史税务/社保专项兜底、3–5 年商事竞业与共管账户（Escrow）付款节奏衔接。
- **3. 企业商事 SaaS 与数据合规（扩展场景，`commercial_saas_dpa`，10 条）**
  - **覆盖立场**：`customer`（采购方）/ `vendor`（供应商）
  - **核心审查点**：12 个月责任上限与核心例外、AI 模型训练与向量/衍生遥测禁止、PIPL 转委托/跨境/删除闭环、24–72 小时安全事件通知与单方改约限制等。

---

## 为什么不直接把合同丢给通用大模型修改？

在 `evals/realistic_dataset/` 的 **4 份高仿真长合同盲测**（共 **16 处隐蔽陷阱 + 10 处复杂合规诱导项**，均使用同一 `Gemini Flash` 模型）中，实测暴露了纯规则与裸大模型的各自短板：

1. **纯关键词/正则脚本漏掉 81.2% 的隐蔽陷阱**：面对定义条款嵌套（如 `Termination Date` 指向挂牌日）或委婉商业措辞（如 `150% + share ratably on an as-converted basis`），传统正则召回率仅 **18.8%**。
2. **裸大模型（Bare LLM）懂法律但不会“手术刀式改合同”**：虽然也能抓出全部陷阱，但 **64.7%** 的修订是把整段原文删掉重写（局部手术刀修订率仅 **35.3%**），极易误删原合同的交叉引用、定义术语与格式。
3. **本方案（Playbook + 局部修订协议 + 确定性 Word 引擎）**：实现 **100.0% 风险召回率**、**0.0% 合规条款误报率**、**100.0% 手术刀局部修订率**，且生成的 `.docx` 全部 **100.0%** 通过写后结构校验。

<details>
<summary>点击展开完整四路实证评测数据表（同一模型盲测对比）</summary>

| 评测指标 | Playbook-Guided Agent (`Flash`) | Bare-Prompt LLM (`Flash`) | Regex Pre-Screener | Naive Keyword Baseline |
|---|---:|---:|---:|---:|
| **Recall（风险召回率）** | **100.0% (16/16)** | **100.0% (16/16)** | 18.8% (3/16) | 37.5% (6/16) |
| **Decoy FPR（合规诱导误报率）** | **0.0% (0/10)** | **0.0% (0/10)** | 10.0% (1/10) | 80.0% (8/10) |
| **Surgical Edit Rate（手术刀局部修订率）** | **100.0% (24/24)** | **35.3% (6/17)** | 0.0% (0/4) | 100.0% (comment-only) |
| **Avg Quote Coverage（平均句段覆盖率）** | **48.5%** | 81.9% | 100.0% | — |
| **OOXML Anchor Rate（Word 锚点落盘率）** | **100.0% (24/24)** | 100.0% (17/17) | 100.0% (4/4) | 100.0% |

</details>

---

## 系统架构与本地部署（面向工程与 LegalTech 审阅）

```mermaid
flowchart LR
    A[".docx Source Contract<br/>(Body · Definitions · Tables)"] --> B["OOXML Reader<br/>(anchor.py / reader.py)"]
    P["3 YAML Playbooks · 32 Rules<br/>(PE/VC · PRC M&A SPA · SaaS/DPA)"] --> C["Agent Packet / LLM Reviewer<br/>(Semantic + Surgical Protocol + Anchor Guard)"]
    B --> C
    R["Offline Regex Pre-Screener<br/>(Advisory Clues Only)"] -.-> C
    C --> D["Validated ReviewPlan JSON<br/>(Surgical Quotes + Fallbacks)"]
    D --> E["OOXML Redliner<br/>(Cross-Run Split · Track Changes · Comments)"]
    E --> F["IO Guard Read-Back Check<br/>(delText · Unique w:id · Zip · Backups)"]
    F --> G["Verified - Redlined.docx<br/>+ Risk Matrix.md"]
```

### 快速安装与运行

```bash
git clone https://github.com/paloma60886-afk/deal-redline-agent.git
cd deal-redline-agent
python -X utf8 -m pip install -e ".[dev]"
```

```bash
# 1. 作为 Antigravity 插件：导出审阅数据包 -> 校验修订计划 -> 预览并生成原生修订稿
python -X utf8 -m deal_redline review contract.docx -p pe_vc_ts_sha -s company --mode packet --out scratch/packet.json
python -X utf8 -m deal_redline validate-plan contract.docx --plan scratch/plan.json
python -X utf8 -m deal_redline apply contract.docx --plan scratch/plan.json --dry-run
python -X utf8 -m deal_redline apply contract.docx --plan scratch/plan.json --apply

# 2. 启动本地 Web 工作台（支持导入 ReviewPlan、逐条勾选与退让底线切换）
python -X utf8 -m deal_redline web --host 127.0.0.1 --port 8765

# 3. 运行单元测试与高仿真长合同评测
python -X utf8 -m pytest -v
python -X utf8 -m deal_redline eval --dataset evals/realistic_dataset \
  --compare "bare_llm_flash=evals/external_plans/realistic_bare_flash" \
  --compare "playbook_llm_agent=evals/external_plans/realistic_playbook_agent_flash" \
  --out-dir evals/reports
```

---

## 免责声明 / Disclaimer

本项目开源用于 **LegalTech 工程探索与非诉法律实务效率研究**（MIT License），所有测试合同与样本数据均为公开范本或合成模拟文件。工具输出的修订建议与风险清单仅作为专业律师的辅助参考，**不构成任何正式法律意见**；实际交易文件交付前须由执业律师结合具体商业背景独立审阅并承担最终专业判断。
