/**
 * md2html 组件注册表
 *
 * 每个组件包含：
 *   name     — 中文名
 *   category — 分类（echarts / diagram / typography / container / data / signal / chart）
 *   when     — 何时使用（模型做选择的依据）
 *   css      — 组件 CSS（空字符串表示无额外样式）
 *   deps     — 外部依赖（null / "echarts" / "mermaid"）
 *   tokens   — 令牌集（"light" 或 "dark"）
 *
 * 注意：HTML 渲染逻辑由 skeleton.html 统一提供，
 *       组件不需要定义 pattern，模型根据 when 字段选择组件
 */
export const components = {

  // ─── ECharts 高级可视化 ──────────────────────────

  radar: {
    name: "雷达图",
    category: "echarts",
    when: "多维度数据对比，如能力评估、产品多维度比较、过去vs未来权重",
    css: "",
    deps: "echarts",
    tokens: "light"
  },

  donut: {
    name: "环形饼图",
    category: "echarts",
    when: "占比/分配数据展示，如时间分配、资源占比、市场构成",
    css: "",
    deps: "echarts",
    tokens: "light"
  },

  hbar: {
    name: "横向条形图",
    category: "echarts",
    when: "排名对比数据，如模型排行榜、方案评分排序",
    css: "",
    deps: "echarts",
    tokens: "light"
  },

  vbar: {
    name: "纵向柱状图",
    category: "echarts",
    when: "分类数值对比，如通过率、得分对比、指标柱状图",
    css: "",
    deps: "echarts",
    tokens: "light"
  },

  // ─── 图表与代码 ──────────────────────────────────

  mermaid: {
    name: "Mermaid 流程图",
    category: "diagram",
    when: "复杂架构图、决策树、多分支流程、时序图",
    css: `.dpnl{border:none;border-radius:0;padding:12px 0;background:transparent;overflow-x:auto;margin:4px 0 8px}
.dpnl pre.mermaid,.dpnl .mermaid{background:transparent !important;border:none !important;padding:0 !important;margin:0 !important;text-align:center}
.dpnl svg{max-width:none;width:auto;display:block;margin:0 auto}
.dpnl svg text,.dpnl svg .nodeLabel,.dpnl svg .label,.dpnl svg foreignObject *{fill:var(--slate) !important;color:var(--slate) !important;font-family:"Noto Sans SC","PingFang SC",system-ui,sans-serif;font-weight:500}
.dpnl svg g.cluster>text,.dpnl svg g.cluster text.label{font-weight:700 !important;fill:var(--slate) !important}
.dcap{text-align:center;font-family:var(--mono);font-size:11px;color:var(--g500);margin-top:16px;letter-spacing:.05em}`,
    deps: "mermaid",
    tokens: "light"
  },

  codeblock: {
    name: "暗色代码块",
    category: "typography",
    when: "代码片段展示，支持语法高亮和语言标签",
    css: `pre.cb{background:var(--code-bg);color:var(--code-txt);padding:16px 24px;border-radius:var(--radius-md);overflow-x:auto;font-family:var(--mono);font-size:13px;line-height:1.7;margin:0;border:1px solid var(--g300);position:relative}
.cl{position:absolute;top:8px;right:12px;font-size:10px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--g500);user-select:none}
.kw{color:#C678DD}.fn{color:#61AFEF}.st{color:#98C379}.cm{color:#5C6370;font-style:italic}.nb{color:#E5C07B}`,
    deps: null,
    tokens: "light"
  },

  // ─── 内容容器 ────────────────────────────────────

  drilldown: {
    name: "Drill-Down 展开列表",
    category: "container",
    when: "可展开的详情列表，如 Top N 项目、详细日志、深层信息",
    css: `.dr details{border-top:1px solid var(--g300)}
.dr details:last-of-type{border-bottom:1px solid var(--g300)}
.dr summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:8ch 1fr;gap:16px;padding:10px 4px;align-items:baseline}
.dr summary::-webkit-details-marker{display:none}
.dr summary:hover{background:var(--g150)}
.dr .amt{font-weight:700;text-align:right;color:var(--clay)}
.dr .desc{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dr .meta{grid-column:2;font-size:11px;color:var(--g500)}
.dr details[open] summary .desc{white-space:normal}
.dr .body{padding:4px 4px 14px calc(8ch + 20px);font-size:12px;color:var(--g500)}`,
    deps: null,
    tokens: "light"
  },

  filetree: {
    name: "文件树",
    category: "container",
    when: "展示目录结构、文件层级、组织架构",
    css: `.ft{font-family:var(--mono);font-size:13px;background:var(--g150);padding:16px 20px;border-radius:8px;border:1px solid var(--g300);line-height:2}
.tfo{font-weight:600;color:var(--slate);display:block;margin-bottom:4px}
.tfi{padding-left:20px;color:var(--g700);display:block;margin-bottom:2px}
.tfi::before{content:"\\251C\\2500 ";color:var(--g500)}
.tfi:last-child::before{content:"\\2514\\2500 ";color:var(--g500)}
.cm{color:var(--g500);font-size:12px}`,
    deps: null,
    tokens: "light"
  },

  // ─── 数据展示 ────────────────────────────────────

  steps: {
    name: "步骤列表",
    category: "data",
    when: "分步骤说明、操作指南、学习方法路径",
    css: `.sl{display:flex;flex-direction:column;gap:12px}
.si{display:flex;gap:16px;padding:16px 20px;background:var(--paper);border:1px solid var(--g300);border-radius:var(--radius-md);transition:all .25s}
.si:hover{border-color:var(--clay);transform:translateX(4px);box-shadow:0 4px 16px rgba(217,119,87,.04)}
.sn{font-family:var(--serif);font-size:26px;font-weight:700;color:var(--clay);min-width:36px;line-height:1}
.st h4{font-size:15px;font-weight:600;margin-bottom:4px;color:var(--slate)}
.st p{font-size:13px;color:var(--g700);margin:0}`,
    deps: null,
    tokens: "light"
  },

  takeaways: {
    name: "Takeaways 洞察",
    category: "data",
    when: "核心发现/洞察列表，带数字前缀和语义颜色（好/坏/中性）。禁止放在最后一个 section 末尾（紧邻 footer），避免与 summary-box 功能重叠造成双层总结",
    css: `.tk{display:grid;grid-template-columns:9ch 1fr;gap:18px;padding:7px 0;align-items:baseline}
.tk .fg{text-align:right;font-weight:700;font-size:15px}
.tk .tx{color:var(--g500);font-size:13px;line-height:1.55}
.tk .tx b{color:var(--slate);font-weight:500}
.tk.bad .fg{color:var(--rust)}.tk.good .fg{color:var(--olive)}.tk.info .fg{color:var(--blue)}`,
    deps: null,
    tokens: "light"
  },

  // ─── 信号与标签 ──────────────────────────────────

  signal: {
    name: "信号标签 + 列表",
    category: "signal",
    when: "正负面信号对比、优缺点分析、利弊评估",
    css: `.sg{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.tp,.tn{display:inline-block;font-family:var(--mono);font-size:11px;padding:3px 10px;border-radius:var(--radius-pill);font-weight:600;text-transform:uppercase;margin-bottom:6px}
.tp{background:rgba(120,140,93,.14);color:var(--olive)}
.tn{background:rgba(176,74,63,.12);color:var(--rust)}
.sp{border-left:3px solid var(--olive);padding-left:16px;margin:4px 0 14px;list-style:none}
.sn2{border-left:3px solid var(--rust);padding-left:16px;margin:4px 0;list-style:none}
.sp li,.sn2 li{margin-bottom:4px;font-size:13px;color:var(--g700);line-height:1.7}`,
    deps: null,
    tokens: "light"
  },

  inlinebar: {
    name: "行内进度条",
    category: "signal",
    when: "表格中嵌入小型进度条，直观对比数值大小",
    css: `.ib{display:inline-block;height:4px;border-radius:2px;margin-left:8px;vertical-align:middle}
.ib.c{background:var(--clay)}.ib.b{background:var(--blue)}`,
    deps: null,
    tokens: "light"
  },

  // ─── 可视化图表（纯 CSS） ────────────────────────

  blockbars: {
    name: "Block-Char Bars 块字符条形图",
    category: "chart",
    when: "用 Unicode 块字符(█░)绘制的条形图，终端风格，无需 ECharts",
    css: `.bar{display:grid;grid-template-columns:20ch 1fr 8ch;gap:14px;padding:3px 0;align-items:center;font-size:13px}
.bar .nm{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar .bk{color:var(--clay);white-space:pre;overflow:hidden}
.bar .bk .em{color:var(--g300)}
.bar .pc{text-align:right;color:var(--g500)}
.bar:hover .nm{color:var(--clay)}`,
    deps: null,
    tokens: "light"
  },

  layers: {
    name: "知识层卡片",
    category: "chart",
    when: "分类卡片展示（3列），如知识分层、方案分类、优先级层",
    css: `.kl{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.lc{padding:20px;background:var(--paper);border:1px solid var(--g300);border-radius:var(--radius-lg);border-top:4px solid var(--clay);transition:all .25s}
.lc:hover{transform:translateY(-3px);box-shadow:0 8px 24px rgba(217,119,87,.06)}
.lc.ea{border-top-color:var(--rust)}.lc.am{border-top-color:var(--olive)}.lc.fu{border-top-color:var(--gold)}
.lt{display:inline-block;font-family:var(--mono);font-size:10px;padding:3px 10px;border-radius:var(--radius-pill);margin-bottom:10px;text-transform:uppercase;font-weight:600}
.lc.ea .lt{background:rgba(176,74,63,.1);color:var(--rust)}
.lc.am .lt{background:rgba(120,140,93,.12);color:var(--olive)}
.lc.fu .lt{background:rgba(201,169,97,.14);color:var(--gold)}
.lc h4{font-family:var(--serif);font-size:17px;margin-bottom:8px;color:var(--slate)}
.lc p{font-size:13px;color:var(--g700);margin:0;line-height:1.7}`,
    deps: null,
    tokens: "light"
  },

  compress: {
    name: "压缩可视化",
    category: "chart",
    when: "展示知识/技能的压缩程度，从旧到新的转化比例",
    css: `.cv{display:flex;flex-direction:column;gap:14px;padding:20px;background:var(--paper);border:1.5px solid var(--g300);border-radius:var(--radius-lg)}
.cr{display:flex;align-items:center;gap:14px}
.cvl{font-family:var(--mono);font-size:12px;color:var(--g500);min-width:80px;text-align:right}
.ct2{flex:1;height:28px;background:var(--g150);border-radius:var(--radius-pill);overflow:hidden;position:relative}
.cf{height:100%;border-radius:var(--radius-pill);display:flex;align-items:center;padding:0 12px;font-family:var(--mono);font-size:11px;font-weight:700;color:#fff}
.cf.hi{background:var(--rust);width:90%}.cf.me{background:var(--clay);width:55%}.cf.lo{background:var(--olive);width:20%}
.ca{font-size:18px;color:var(--g500)}
.crs{font-family:var(--mono);font-size:12px;color:var(--g500);min-width:60px}`,
    deps: null,
    tokens: "light"
  },

  ability: {
    name: "能力矩阵",
    category: "chart",
    when: "2×2 网格展示核心能力/概念，带图标和描述",
    css: `.ag{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
.ac{padding:18px;background:var(--paper);border:1.5px solid var(--g300);border-radius:var(--radius-md);transition:all .2s}
.ac:hover{border-color:var(--clay);box-shadow:0 4px 16px rgba(217,119,87,.05);transform:translateY(-2px)}
.ci{font-size:24px;margin-bottom:8px}
.ct3{font-family:var(--serif);font-size:16px;font-weight:600;color:var(--slate);margin-bottom:6px}
.cd{font-size:13px;color:var(--g500);line-height:1.65}`,
    deps: null,
    tokens: "light"
  }

};
