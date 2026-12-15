---
name: deal-redline
description: Playbook-driven bilingual contract review & surgical native Word OOXML Track Changes (<w:del>/<w:ins> + <w:comment>) for PE/VC TS & SHA (incl. HKEX Pre-IPO), SaaS/PIPL DPA, and PRC M&A SPA.
---

# deal-redline（手术刀式合同 Redline 与原生 Word 修订）

## 开工三问

1. **审哪份 `.docx`？** 目标合同绝对路径（不要猜）。
2. **代表哪方立场？** 锁定唯一 Playbook 与唯一 Stance（`pe_vc_ts_sha`: `company` / `investor` / `hk_ipo_counsel`；`commercial_saas_dpa`: `customer` / `vendor`；`cn_ma_spa`: `buyer` / `seller`）。
3. **交付到哪一步？** 仅出风险清单与 `ReviewPlan JSON`，还是落盘生成原生 Word Track Changes（`<stem> - Redlined.docx` + `Risk Matrix.md`）？

## 核心铁律

1. **正则预筛只是线索，绝非结论**：`--mode prescreen` 仅作离线快速线索，在真实长合同上会漏掉定义条款陷阱与委婉表述；正式审阅必须通过 `--mode packet` 导出全文（含 Article I `Definitions`、交叉引用、表格与附表），由 Agent 或 `--mode llm` 通读语义后判断。
2. **手术刀式局部修订（Surgical Redline）**：禁止把对方整段删掉贴模板。`quote` 必须精准框定缺陷短语、数字或子句（覆盖率 `< 75%`），保留原合同定义词、条款编号与主体名称；同段多处出现同一词组时用 `[[target]]` 消歧，纯插入用 `[[]]`。
3. **安全条款豁免（Safe-Harbor Guard）**：看到敏感词（如 `liquidation`、`AI model`、`A1 Filing`）先读完整句子与定义条款；合规表述（如 `1x non-participating`、严禁训练模型、撤资权于 A1 递表前终止）绝不误报。
4. **先验再写 + 读回校验**：落盘前必须先跑 `validate-plan` 与 `apply --dry-run`；覆盖原文件前提示用户关闭 Word 并自动备份；`apply --apply` 自动校验 `<w:delText>`、段落数与批注绑定。
5. **不编造依据**：未核实的法条、规则或合同原文一律明说，不凭记忆补全。

## 路由表（Windows 本机统一使用 `.venv`）

| 用户意图 | 先读 | 执行命令 | 停在哪 |
|---|---|---|---|
| 解析合同结构与表格 | `references/review-protocol.md` | `.\.venv\Scripts\python.exe -X utf8 -m deal_redline inspect <docx> --out <scratch/doc.json>` | 返回带编号段落映射 |
| 查看 Playbook 规则 | `references/playbooks/<id>.yaml` | `.\.venv\Scripts\python.exe -X utf8 -m deal_redline playbook show <id> --stance <s>` | 确认立场与适用规则 |
| 生成 Agent 审阅数据包（推荐） | `references/review-protocol.md` | `.\.venv\Scripts\python.exe -X utf8 -m deal_redline review <docx> -p <id> -s <s> --mode packet --out <scratch/packet.json>` | 通读全文与定义后生成 `ReviewPlan JSON` |
| 校验 Plan 锚点与手术刀精度 | — | `.\.venv\Scripts\python.exe -X utf8 -m deal_redline validate-plan <docx> --plan <scratch/plan.json>` | 确认 `anchor_unresolved == 0` |
| 预览 / 落盘 Word 修订 | `references/review-protocol.md` | `.\.venv\Scripts\python.exe -X utf8 -m deal_redline apply <docx> --plan <scratch/plan.json> [--dry-run \| --apply]` | 先 `--dry-run`，确认后 `--apply` 交付 |
| 启动本地交互工作台 | — | `.\.venv\Scripts\python.exe -X utf8 -m deal_redline web --host 127.0.0.1 --port 8765` | 本地浏览器导入 JSON 或调 API 导出 |
