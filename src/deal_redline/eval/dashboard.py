"""Generate a 100% offline, self-contained interactive HTML evaluation dashboard."""

from __future__ import annotations

import json
from pathlib import Path


def render_eval_dashboard(eval_json_path: Path, output_html: Path) -> Path:
    """Render an offline interactive HTML Eval Dashboard from `latest_eval.json`."""
    data = json.loads(Path(eval_json_path).read_text(encoding="utf-8"))
    embedded_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Deal Redline Agent — Legal AI Benchmark Dashboard</title>
<style>
  :root {{
    --bg: #0b1120;
    --surface: #111827;
    --card: #162033;
    --border: #24324b;
    --text: #e5edf8;
    --muted: #93a4be;
    --accent: #38bdf8;
    --accent2: #818cf8;
    --good: #10b981;
    --warn: #f59e0b;
    --bad: #ef4444;
    --del-bg: rgba(239, 68, 68, 0.16);
    --del-fg: #fca5a5;
    --ins-bg: rgba(16, 185, 129, 0.16);
    --ins-fg: #6ee7b7;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }}
  .wrap {{ max-width: 1280px; margin: 0 auto; padding: 28px 20px 60px; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
    gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 18px; margin-bottom: 24px;
  }}
  h1 {{ margin: 0; font-size: 24px; font-weight: 700; letter-spacing: -0.02em; }}
  .sub {{ color: var(--muted); font-size: 13px; margin-top: 4px; }}
  .tabs {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .tab-btn {{
    background: var(--card); color: var(--muted); border: 1px solid var(--border);
    padding: 8px 16px; border-radius: 8px; cursor: pointer; font-size: 13px; font-weight: 600;
  }}
  .tab-btn.active {{ background: var(--accent); color: #06121f; border-color: var(--accent); }}
  .panel {{ display: none; }}
  .panel.active {{ display: block; }}
  .grid {{ display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); margin-bottom: 22px; }}
  .kpi {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px;
  }}
  .kpi .label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi .val {{ font-size: 28px; font-weight: 700; margin: 6px 0 4px; font-variant-numeric: tabular-nums; }}
  .kpi .cmp {{ font-size: 12px; color: var(--muted); }}
  .good {{ color: var(--good); }}
  .bad {{ color: var(--bad); }}
  .warn {{ color: var(--warn); }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 20px;
  }}
  .card h2 {{ margin: 0 0 12px; font-size: 16px; }}
  .filters {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 14px; align-items: center; }}
  select {{
    background: var(--surface); color: var(--text); border: 1px solid var(--border);
    padding: 6px 10px; border-radius: 8px; font-size: 13px;
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 10px 8px; border-bottom: 1px solid var(--border); vertical-align: top; }}
  th {{ color: var(--muted); font-weight: 600; font-size: 12px; text-transform: uppercase; }}
  .badge {{
    display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700;
  }}
  .b-pass {{ background: rgba(16,185,129,0.18); color: #6ee7b7; }}
  .b-fail {{ background: rgba(239,68,68,0.18); color: #fca5a5; }}
  .b-crit {{ background: rgba(239,68,68,0.22); color: #fecaca; }}
  .b-high {{ background: rgba(245,158,11,0.22); color: #fde68a; }}
  .b-med {{ background: rgba(56,189,248,0.2); color: #bae6fd; }}
  .diff-card {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
    padding: 14px; margin-bottom: 12px;
  }}
  .diff-del {{ background: var(--del-bg); color: var(--del-fg); text-decoration: line-through; padding: 2px 4px; border-radius: 4px; }}
  .diff-ins {{ background: var(--ins-bg); color: var(--ins-fg); padding: 2px 4px; border-radius: 4px; }}
  .comment-box {{
    margin-top: 10px; padding: 10px 12px; background: rgba(129, 140, 248, 0.08);
    border-left: 3px solid var(--accent2); border-radius: 6px; font-size: 12.5px;
  }}
  .bar-row {{ display: grid; grid-template-columns: 74px 1fr 180px; gap: 10px; align-items: center; margin-bottom: 8px; font-size: 12px; }}
  .bar-track {{ background: var(--surface); border-radius: 6px; padding: 2px; border: 1px solid var(--border); display: flex; flex-direction: column; gap: 2px; }}
  .bar-seg {{ height: 6px; border-radius: 3px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Deal Redline Agent · Hybrid Legal AI &amp; Surgical OOXML Eval</h1>
      <div class="sub" id="meta-line">Playbook-Guided LLM Agent vs. Bare LLM vs. Offline Regex Baselines</div>
    </div>
    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('overview', this)">评测总览 & 多系统对比</button>
      <button class="tab-btn" id="cases-tab-btn" onclick="switchTab('cases', this)">埋雷合同明细</button>
      <button class="tab-btn" onclick="switchTab('redlines', this)">修订对比 & 批注样本</button>
    </div>
  </header>

  <section id="tab-overview" class="panel active">
    <div class="grid" id="kpi-grid"></div>
    <div class="card">
      <h2>多系统综合指标对比（Playbook-Guided Agent vs. Bare LLM vs. Offline Regex Baselines）</h2>
      <div style="overflow-x:auto"><table id="sys-table"></table></div>
    </div>
    <div class="card">
      <h2>分 Playbook 指标对比（PE/VC & HKEX · SaaS & PIPL DPA · PRC M&A SPA）</h2>
      <div style="overflow-x:auto"><table id="pb-table"></table></div>
    </div>
    <div class="card">
      <h2>分规则 F1 得分对比（绿色：Playbook Engine ｜ 蓝色：外部大模型对比 ｜ 琥珀色：Naive Baseline）</h2>
      <div id="rule-bars"></div>
    </div>
  </section>

  <section id="tab-cases" class="panel">
    <div class="card">
      <h2>合约级评测钻取</h2>
      <div class="filters">
        <label>Playbook:
          <select id="f-pb" onchange="renderCases()"><option value="ALL">全部</option></select>
        </label>
        <label>立场 Stance:
          <select id="f-stance" onchange="renderCases()"><option value="ALL">全部</option></select>
        </label>
        <label>语言:
          <select id="f-lang" onchange="renderCases()"><option value="ALL">全部</option></select>
        </label>
      </div>
      <div style="overflow-x:auto"><table id="cases-table"></table></div>
    </div>
  </section>

  <section id="tab-redlines" class="panel">
    <div class="card">
      <h2>典型条款 Redline 修订预览与批注依据</h2>
      <div class="filters">
        <label>选择样本合同:
          <select id="f-sample" onchange="renderRedlines()"></select>
        </label>
      </div>
      <div id="redline-list"></div>
    </div>
  </section>
</div>

<script id="eval-data" type="application/json">{embedded_json}</script>
<script>
const DATA = JSON.parse(document.getElementById("eval-data").textContent);
const SYSTEMS = DATA.systems || {{}};
const LABELS = DATA.system_labels || {{}};
const SYS_KEYS = Object.keys(SYSTEMS);
const EXT_KEYS = SYS_KEYS.filter(k => k !== "regex_prescreener" && k !== "naive_baseline");
const PRIMARY_KEY = EXT_KEYS.length > 0 ? EXT_KEYS[EXT_KEYS.length - 1] : "regex_prescreener";
const PB = SYSTEMS[PRIMARY_KEY];
const BASE = SYSTEMS.naive_baseline;

function pct(v) {{ return ((v || 0) * 100).toFixed(1) + "%"; }}
function esc(s) {{
  return String(s || "").replace(/[&<>"]/g, ch => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[ch]));
}}
function sysLabel(k) {{ return LABELS[k] || k; }}
function switchTab(id, btn) {{
  document.querySelectorAll(".panel").forEach(el => el.classList.remove("active"));
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.getElementById("tab-" + id).classList.add("active");
  btn.classList.add("active");
}}

function renderOverview() {{
  document.getElementById("meta-line").textContent =
    `评测样本数: ${{DATA.dataset_count}} 份双语合同 · 主评测系统: ${{sysLabel(PRIMARY_KEY)}} · 生成时间: ${{DATA.generated_at}}`;
  document.getElementById("cases-tab-btn").textContent = `${{DATA.dataset_count}} 份合同评测明细`;

  const o = PB.overall, b = BASE.overall;
  const cmpKey = EXT_KEYS.length > 1 ? EXT_KEYS[0] : (SYS_KEYS.includes("regex_prescreener") && PRIMARY_KEY !== "regex_prescreener" ? "regex_prescreener" : "naive_baseline");
  const cmpOv = SYSTEMS[cmpKey].overall;
  const cmpName = sysLabel(cmpKey);

  const kpis = [
    {{ label: "综合 F1 Score", val: pct(o.f1), cmp: `${{cmpName}}: ${{pct(cmpOv.f1)}} (${{(o.f1 - cmpOv.f1 >= 0 ? "+" : "") + ((o.f1 - cmpOv.f1)*100).toFixed(1)}}pp)`, cls: o.f1 >= 0.85 ? "good" : "warn" }},
    {{ label: "精准率 Precision", val: pct(o.precision), cmp: `${{cmpName}}: ${{pct(cmpOv.precision)}} (FP: ${{o.fp}} vs ${{cmpOv.fp}})`, cls: o.precision >= 0.85 ? "good" : "warn" }},
    {{ label: "风险召回率 Recall", val: pct(o.recall), cmp: `${{cmpName}}: ${{pct(cmpOv.recall)}} (${{o.tp}}/${{o.tp + o.fn}})`, cls: o.recall >= 0.85 ? "good" : "warn" }},
    {{ label: "合规诱导误报 Decoy FPR", val: pct(o.decoy_fp_rate), cmp: `${{cmpName}}: ${{pct(cmpOv.decoy_fp_rate)}} (${{cmpOv.decoy_fp}}/${{cmpOv.decoy_total}})`, cls: o.decoy_fp_rate <= 0.05 ? "good" : "warn" }},
    {{ label: "手术刀局部修订率 Surgical", val: pct(o.surgical_edit_rate), cmp: `平均句段覆盖率: ${{pct(o.avg_quote_coverage)}} (${{cmpName}}: ${{pct(cmpOv.surgical_edit_rate)}})`, cls: (o.surgical_edit_rate || 0) >= 0.8 ? "good" : "warn" }},
    {{ label: "OOXML 锚点定位率", val: pct(o.anchor_resolution_rate), cmp: `${{cmpName}}: ${{pct(cmpOv.anchor_resolution_rate)}}`, cls: "good" }}
  ];
  document.getElementById("kpi-grid").innerHTML = kpis.map(k => `
    <div class="kpi">
      <div class="label">${{k.label}}</div>
      <div class="val ${{k.cls}}">${{k.val}}</div>
      <div class="cmp">${{esc(k.cmp)}}</div>
    </div>
  `).join("");

  const sysRows = SYS_KEYS.map(k => {{
    const m = SYSTEMS[k].overall;
    const isPb = k === PRIMARY_KEY;
    return `<tr>
      <td><strong>${{esc(sysLabel(k))}}</strong></td>
      <td class="${{isPb ? "good" : ""}}"><strong>${{pct(m.f1)}}</strong></td>
      <td>${{pct(m.precision)}}</td>
      <td>${{pct(m.recall)}}</td>
      <td>${{pct(m.critical_recall)}}</td>
      <td class="${{m.decoy_fp_rate === 0 ? "good" : "bad"}}">${{pct(m.decoy_fp_rate)}} (${{m.decoy_fp}}/${{m.decoy_total}})</td>
      <td class="${{(m.surgical_edit_rate || 0) >= 0.8 ? "good" : "warn"}}">${{pct(m.surgical_edit_rate)}}</td>
      <td>${{pct(m.anchor_resolution_rate)}}</td>
      <td>${{m.avg_latency_ms}} ms</td>
    </tr>`;
  }}).join("");
  document.getElementById("sys-table").innerHTML = `
    <thead><tr>
      <th>评测系统</th><th>F1</th><th>Precision</th><th>Recall</th>
      <th>Critical 召回</th><th>Decoy 误报率</th><th>手术刀精准度</th><th>OOXML 锚点率</th><th>平均耗时</th>
    </tr></thead><tbody>${{sysRows}}</tbody>`;

  const pbIds = Object.keys(PB.by_playbook);
  const pbRows = [];
  pbIds.forEach(pid => {{
    SYS_KEYS.forEach(sk => {{
      const m = (SYSTEMS[sk].by_playbook || {{}})[pid];
      if (!m) return;
      pbRows.push(`<tr>
        <td><strong>${{esc(pid)}}</strong></td>
        <td>${{esc(sysLabel(sk))}}</td>
        <td>${{m.cases}}</td>
        <td class="${{sk === PRIMARY_KEY ? "good" : ""}}"><strong>${{pct(m.f1)}}</strong></td>
        <td>${{pct(m.precision)}}</td>
        <td>${{pct(m.recall)}}</td>
        <td class="${{m.decoy_fp_rate === 0 ? "good" : "bad"}}">${{pct(m.decoy_fp_rate)}}</td>
        <td>${{pct(m.anchor_resolution_rate)}}</td>
      </tr>`);
    }});
  }});
  document.getElementById("pb-table").innerHTML = `
    <thead><tr>
      <th>Playbook</th><th>评测系统</th><th>合同数</th><th>F1</th><th>Precision</th><th>Recall</th><th>Decoy 误报率</th><th>OOXML 锚点率</th>
    </tr></thead><tbody>${{pbRows.join("")}}</tbody>`;

  const allRids = Array.from(new Set(SYS_KEYS.flatMap(sk => Object.keys(SYSTEMS[sk].by_rule || {{}})))).sort();
  const colors = {{ regex_prescreener: "var(--accent2)", naive_baseline: "var(--warn)" }};
  colors[PRIMARY_KEY] = "var(--good)";
  document.getElementById("rule-bars").innerHTML = allRids.map(rid => {{
    const segs = SYS_KEYS.map(sk => {{
      const f1 = ((SYSTEMS[sk].by_rule || {{}})[rid] || {{f1: 0}}).f1;
      const col = colors[sk] || "var(--accent)";
      return `<div class="bar-seg" title="${{esc(sysLabel(sk))}}: ${{pct(f1)}}" style="width:${{(f1*100).toFixed(1)}}%;background:${{col}};"></div>`;
    }}).join("");
    const labels = SYS_KEYS.map(sk => pct(((SYSTEMS[sk].by_rule || {{}})[rid] || {{f1: 0}}).f1)).join(" / ");
    return `<div class="bar-row">
      <strong>${{esc(rid)}}</strong>
      <div class="bar-track">${{segs}}</div>
      <span>${{labels}}</span>
    </div>`;
  }}).join("");
}}

function initFilters() {{
  const pbs = new Set(), stances = new Set(), langs = new Set();
  PB.per_case.forEach(c => {{ pbs.add(c.playbook_id); stances.add(c.stance); langs.add(c.language); }});
  const addOpts = (id, vals) => {{
    const sel = document.getElementById(id);
    Array.from(vals).sort().forEach(v => {{
      const o = document.createElement("option"); o.value = v; o.textContent = v; sel.appendChild(o);
    }});
  }};
  addOpts("f-pb", pbs); addOpts("f-stance", stances); addOpts("f-lang", langs);

  const sSel = document.getElementById("f-sample");
  (DATA.sample_previews || []).forEach((s, i) => {{
    const o = document.createElement("option"); o.value = i; o.textContent = `${{s.case_id}} (${{s.stance}})`; sSel.appendChild(o);
  }});
}}

function renderCases() {{
  const fp = document.getElementById("f-pb").value;
  const fs = document.getElementById("f-stance").value;
  const fl = document.getElementById("f-lang").value;
  const cmpKey = EXT_KEYS.length > 1 ? EXT_KEYS[0] : (SYS_KEYS.includes("regex_prescreener") && PRIMARY_KEY !== "regex_prescreener" ? "regex_prescreener" : "naive_baseline");
  const cmpById = Object.fromEntries((SYSTEMS[cmpKey].per_case || []).map(c => [c.case_id, c]));

  const rows = PB.per_case.filter(c =>
    (fp === "ALL" || c.playbook_id === fp) &&
    (fs === "ALL" || c.stance === fs) &&
    (fl === "ALL" || c.language === fl)
  ).map(c => {{
    const cc = cmpById[c.case_id];
    const badge = c.passed ? `<span class="badge b-pass">PASS</span>` : `<span class="badge b-fail">MISS/FP</span>`;
    return `<tr>
      <td><strong>${{esc(c.case_id)}}</strong><div class="sub">${{esc(c.title)}}</div></td>
      <td>${{esc(c.playbook_id)}}<div class="sub">${{esc(c.stance)}} · ${{esc(c.language)}}</div></td>
      <td>${{c.expected_rules.join(", ") || "— (0 陷阱)"}}</td>
      <td>${{c.predicted_rules.join(", ") || "—"}}</td>
      <td>${{cc ? (cc.predicted_rules.join(", ") || "—") : "—"}}</td>
      <td>${{c.decoy_fp}}/${{c.decoy_total}} <span class="sub">(${{esc(sysLabel(cmpKey))}}: ${{cc ? cc.decoy_fp : 0}}/${{c.decoy_total}})</span></td>
      <td>${{badge}}</td>
    </tr>`;
  }}).join("");
  document.getElementById("cases-table").innerHTML = `
    <thead><tr><th>合同 ID</th><th>Playbook / 立场</th><th>标准陷阱</th><th>Engine 检出</th><th>${{esc(sysLabel(cmpKey))}} 检出</th><th>诱导误报</th><th>Engine 状态</th></tr></thead>
    <tbody>${{rows}}</tbody>`;
}}

function renderRedlines() {{
  const idx = parseInt(document.getElementById("f-sample").value || "0", 10);
  const sample = (DATA.sample_previews || [])[idx];
  const el = document.getElementById("redline-list");
  if (!sample) {{ el.innerHTML = "<p>暂无样本</p>"; return; }}
  el.innerHTML = sample.findings.map(f => {{
    const bCls = f.risk_level === "CRITICAL" ? "b-crit" : f.risk_level === "HIGH" ? "b-high" : "b-med";
    return `<div class="diff-card">
      <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <strong>${{esc(f.finding_id)}} · ${{esc(f.rule_id)}} ${{esc(f.rule_title)}}</strong>
        <div><span class="badge ${{bCls}}">${{esc(f.risk_level)}}</span> <span class="sub">Para: ${{esc(f.para_id)}}</span></div>
      </div>
      <div><span class="diff-del">${{esc(f.quote)}}</span></div>
      ${{f.replacement ? `<div style="margin-top:6px;"><span class="diff-ins">${{esc(f.replacement)}}</span></div>` : ""}}
      <div class="comment-box">
        <div><strong>依据：</strong>${{esc(f.legal_basis)}}</div>
        <div><strong>批注意见：</strong>${{esc(f.comment_summary)}}</div>
        <div><strong>退让底线 (Fallback)：</strong>${{esc(f.fallback_clause)}}</div>
      </div>
    </div>`;
  }}).join("");
}}

renderOverview();
initFilters();
renderCases();
renderRedlines();
</script>
</body>
</html>
"""
    out = Path(output_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out
