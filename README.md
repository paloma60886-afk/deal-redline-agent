# Deal Redline Agent

> **Hybrid Legal Redline Workbench: Playbook-Guided LLM / Agent Surgical Review + Deterministic Word OOXML Track Changes (`<w:del>`/`<w:ins>` + Comments) + Realistic Adversarial Eval**

`deal-redline-agent` (`v0.3.0`) 是一个面向真实商业交易的 **混合式（Hybrid）Legal AI 合同审阅与原生 Word 修订系统**，覆盖 **PE/VC 投融资（含港股 Pre-IPO 特殊权利合规）**、**企业级商事 SaaS / 个人信息委托处理（DPA）** 与 **境内并购股权转让协议（PRC M&A SPA）** 三大场景。

核心设计哲学是**“语义判断交给受 Playbook 约束的 LLM/Agent，底层 Word 修订与结构校验交给确定性 OOXML 引擎”**：

1. **受 Playbook 约束的手术刀式语义审阅（Playbook-Guided Surgical Review）**：
   - 支持直接作为 **Antigravity 原生插件**运行（`--mode packet` 导出结构化数据包，由当前对话 Agent 零额外 API 费用完成全文语义审阅），也支持通过 `--mode llm` 直连 OpenAI 兼容 / Gemini REST 接口。
   - **拒绝整段模板覆盖**：强制要求大模型仅框定有缺陷的短语或子句（`Surgical Redline`），保留原合同的 `Definitions` 术语、条款编号与主体名称，禁止把整段条款删掉贴模板。
   - 内置轻量 `RegexPreScreener`（`--mode prescreen`）仅作为**离线初筛线索与基线对照**，明确不替代语义审阅。
2. **确定性 OOXML 原生 Word 修订与读回护栏（Deterministic OOXML & IO Guard）**：
   - 直接操作底层 OOXML 生成可在 Microsoft Word / WPS 中逐条“接受/拒绝修订”的 `<w:del>` / `<w:ins>` 修订痕及右侧结构化 `<w:comment>` 批注（支持表格单元格定位、跨格式 Run 切分、超链接安全降级），并配发**改前自动备份 + 写后读回校验（`io_guard`）**。
3. **高仿真长合同对抗评测（Realistic Adversarial Benchmark）**：
   - 不拿短句套正则自夸 100%——项目主评测集采用 **4 份多章节、含 Article I 定义条款、交叉引用、附表及委婉措辞的真实感长合同**（共 16 处隐蔽陷阱 + 10 处复杂合规诱导项），真实测量 **F1 / Recall / Decoy FPR / Surgical Edit Rate（手术刀局部修订率）/ OOXML Anchor Rate**。

---

## Architecture / 系统架构

```mermaid
flowchart LR
    A[".docx Source Contract<br/>(Body · Definitions · Tables)"] --> B["OOXML Reader<br/>(anchor.py / reader.py)"]
    P["3 YAML Playbooks · 32 Rules<br/>(PE/VC & HKEX · SaaS & DPA · PRC M&A SPA)"] --> C["Agent Packet / LLM Reviewer<br/>(Semantic + Surgical Protocol + Anchor Guard)"]
    B --> C
    R["Offline Regex Pre-Screener<br/>(Advisory Clues Only)"] -.-> C
    C --> D["Validated ReviewPlan JSON<br/>(Surgical Quotes + Fallbacks)"]
    D --> E["OOXML Redliner<br/>(Cross-Run Split · Track Changes · Comments)"]
    E --> F["IO Guard Read-Back Check<br/>(delText · Unique w:id · Zip · Backups)"]
    F --> G["Verified - Redlined.docx<br/>+ Risk Matrix.md"]
```

---

## Realistic Adversarial Benchmark / 高仿真长合同实证评测（同模型三路盲测）

为验证架构真实价值，我们在 `evals/realistic_dataset/` 构建了 **4 份高仿真长合同**（每份含定义条款、跨段交叉引用、Word 附表及刻意避开正则关键词的委婉法律表达，共 **16 处隐蔽陷阱 + 10 处复杂合规对照项**）。在**完全屏蔽标准答案与生成脚本、且未针对测试集修改任何 Playbook 正则**的前提下，使用同一模型（`Gemini Flash`）对比以下 4 路系统：

| Metric / 评测指标 | Playbook-Guided Agent (`Flash`) | Bare-Prompt LLM (`Flash`) | Regex Pre-Screener (`v0.2` 正则未改) | Naive Keyword Baseline |
|---|---:|---:|---:|---:|
| **Recall（风险召回率）** | **100.0% (16/16)** | **100.0% (16/16)** | 18.8% (3/16) | 37.5% (6/16) |
| **Decoy FPR（合规诱导误报率）** | **0.0% (0/10)** | **0.0% (0/10)** | 10.0% (1/10) | 80.0% (8/10) |
| **Surgical Edit Rate（手术刀局部修订率）** | **100.0% (24/24)** | **35.3% (6/17)** | 0.0% (0/4) | 100.0% (comment-only) |
| **Avg Quote Coverage（平均句段覆盖率）** | **48.5%** | 81.9% | 100.0% | — |
| **OOXML Anchor Rate（锚点落盘率）** | **100.0% (24/24)** | 100.0% (17/17) | 100.0% (4/4) | 100.0% |
| **Raw Finding-Count Precision / F1** | 66.7% / 0.8000 | 94.1% / 0.9697 | 75.0% / 0.3000 | 33.3% / 0.3529 |

### 关键实证发现（为什么这套架构有存在价值）
1. **纯正则引擎在真实长合同上彻底失效**：面对 `150% + share ratably on an as-converted basis`、`Termination Date` 藏在定义条款里指向挂牌日、`statistical weights/embeddings` 等真实法律措辞，未改动的正则引擎召回率暴跌至 **18.8%**，且一旦命中就是 **100% 整段覆盖**（`Surgical Rate = 0.0%`）。
2. **裸大模型（Bare LLM）懂法律但不会“手术刀式改合同”**：同款 `Gemini Flash` 零样本也能抓出全部 16 处陷阱，但 **64.7% 的修订是把整段原文删掉重写**（`Surgical Rate = 35.3%`，平均句段覆盖率 `81.9%`），极易误删原合同的交叉引用、主体简称和格式。
3. **Playbook + 手术刀协议 + OOXML 护栏的效果**：在 **100% 召回**且 **0% 误报**的基础上，将 **手术刀局部修订率提升至 100.0%**（例如同时精准修订 `Article I` 定义与正文操作条款、或在同一段落内拆分两处不重叠的局部修改），且 4 份复杂长合同生成的原生修订 `.docx`（`evals/samples/realistic/`）全部 `100%` 通过 `io_guard` 读回校验。
   > *注：表格中 `Playbook-Guided Agent` 的按条数 Precision 为 66.7%，是因为评测脚本按“单条规则出现次数”计分，而手术刀修订将同一规则（如 `COM-02`、`MA-02`、`MA-07`）合理拆分成了多处局部切片（例如同时改定义条款和正文条款），并非对合规条款的误报（Decoy FPR 仍为 **0.0%**）。*

> **关于旧版 24 份短文本测试集（`evals/dataset/`）**：保留作为 **Fast Smoke / Regression Suite（快速回归测试集）**，用于验证 Playbook Schema、跨 Run 切分与基础 CI 回归，不再作为主宣传基准。

---

## Covered Legal Playbooks / 规则手册覆盖范围（3 套共 32 条）

- **`pe_vc_ts_sha`**（12 条，`company` / `investor` / `hk_ipo_counsel`）：清算优先权、反稀释（含 ESOP 豁免）、回购利率与创始人个人连带责任隔离、**联交所《新上市申请人指南》第 4.2 章 A1 递表前撤资权终止红线**、保护性条款与日落机制、领售权估值底价、成熟期与竞业补偿等。
- **`commercial_saas_dpa`**（10 条，`customer` / `vendor`）：12 个月责任上限与核心例外、**AI 模型训练与向量/衍生遥测禁止**、**PIPL 转委托/跨境/删除闭环**、24–72 小时安全事件通知、定制 IP 归属、自动续约与单方改约等。
- **`cn_ma_spa`**（10 条，`buyer` / `seller`）：反沙袋（Pro-Sandbagging）与合理核查知晓、分层赔偿与基本陈述/欺诈豁免、SAMR/No-MAC 交割先决条件、过渡期 No-Leakage、交割前历史税务/社保兜底、3–5 年商事竞业、先款后股与共管账户（Escrow）衔接等。

---

## Quick Start / 快速上手

### 1. 安装（Windows / macOS / Linux）

```bash
git clone <your-repo-url>
cd deal-redline-agent
python -X utf8 -m pip install -e ".[dev]"
```

### 2. 作为 Antigravity 原生插件使用（零额外 API Key）

本项目已配置 `plugin.json` 与 `skills/deal-redline/SKILL.md`。在 Antigravity 中直接把 `.docx` 合同路径和立场发给 Agent，它会按以下标准工作流推进：

```bash
# Step 1: 导出含全文、Definitions、表格与参考 Playbook 的 Agent 审阅数据包
python -X utf8 -m deal_redline review contract.docx -p pe_vc_ts_sha -s company --mode packet --out scratch/packet.json

# Step 2: 由 Agent 通读全文并生成手术刀式 ReviewPlan JSON 后，校验 OOXML 锚点与手术刀精度
python -X utf8 -m deal_redline validate-plan contract.docx --plan scratch/plan.json

# Step 3: 先 Dry-Run 预览，再落盘生成原生修订 .docx 与 Risk Matrix.md
python -X utf8 -m deal_redline apply contract.docx --plan scratch/plan.json --dry-run
python -X utf8 -m deal_redline apply contract.docx --plan scratch/plan.json --apply
```

### 3. 直连大模型 API 或启动本地 Web 工作台

```bash
# 直连 OpenAI 兼容接口（或 --provider gemini）执行手术刀审阅
python -X utf8 -m deal_redline review contract.docx -p cn_ma_spa -s buyer --mode llm --provider openai --model gpt-4o-mini --out plan.json

# 启动零依赖本地 Web 工作台（支持导入 ReviewPlan JSON、在线编辑修订文本、直连 LLM API 或离线初筛）
python -X utf8 -m deal_redline web --host 127.0.0.1 --port 8765
```

### 4. 复现真实长合同三路评测 & 运行自动化测试

```bash
python -X utf8 -m deal_redline eval --dataset evals/realistic_dataset \
  --compare "bare_llm_flash=evals/external_plans/realistic_bare_flash" \
  --compare "playbook_llm_agent=evals/external_plans/realistic_playbook_agent_flash" \
  --out-dir evals/reports

python -X utf8 -m pytest -v
```

---

## Resume Showcase Templates / 简历写法参考（实事求是、经得起深挖）

- **中文简历（LegalTech / 律所资本市场或并购组 / 大厂法务与 Legal Ops）**：
  > **Deal Redline Agent — Playbook 约束的大模型合同手术刀修订与 OOXML 交付引擎**
  > - **混合式架构设计**：将“法律语义判断（Playbook 约束 LLM/Agent）”与“底层文档交付（确定性 OOXML 引擎）”解耦，内置 PE/VC（含联交所第 4.2 章 A1 递表前撤资权终止红线）、SaaS/PIPL DPA 与境内并购 SPA 三套共 32 条分立场审查手册；
  > - **确定性工程护栏**：自研跨格式 Run 切分、Word 表格定位、同段多处局部修订及 `<w:delText>` 写后读回校验机制（`io_guard`），配合支持导入 `ReviewPlan JSON` 与逐条微调的本地 Web 工作台，直接输出可在 Word/WPS 逐条接受/拒绝的修订稿；
  > - **高仿真长合同评测**：构建含 `Article I` 定义陷阱、交叉引用与委婉措辞的 4 份长合同对抗测试集，实证揭露纯正则基线召回率仅 **18.8%**、裸大模型整段覆盖率高达 **64.7%**；采用 Playbook + 手术刀协议的同模型 Agent 实现 **100% 召回**、**0% 诱导误报**、**100% 手术刀局部修订率**与 **100% OOXML 锚点落盘率**。

- **English Resume**:
  > **Deal Redline Agent — Hybrid Playbook-Guided LLM & Deterministic OOXML Redlining Engine**
  > - Architected a hybrid contract review system decoupling LLM/Agent semantic reasoning (32 stance-aware bilingual rules across PE/VC & HKEX Chapter 4.2, SaaS/PIPL DPA, and PRC M&A SPAs) from deterministic OOXML Track Changes (`<w:del>`/`<w:ins>` + `<w:comment>`) execution;
  > - Engineered cross-run formatting preservation, table-cell anchoring, automated Anchor Guard repair, timestamped backups, post-write OOXML verification (`io_guard`), and a zero-dependency Web workbench for plan import and inline redline editing;
  > - Designed a multi-section adversarial long-contract benchmark (with definitions, cross-references, and euphemistic traps), demonstrating that Playbook-guided surgical prompting raises surgical edit precision from **35.3%** (bare LLM) and **0.0%** (regex baseline) to **100.0%** at **100.0%** recall, **0.0%** decoy FPR, and **100.0%** OOXML anchor resolution.
