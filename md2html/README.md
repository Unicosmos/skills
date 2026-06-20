# md2html

将 Markdown 转换为自包含可视化 HTML 页面。

## 功能

- 从 Markdown 提取结构化数据，自动匹配 16 种可视化组件（柱状图、步骤条、信号标签、文件树、雷达图等）
- 输出单文件 HTML，含亮/暗主题切换、目录导航、滚动动画、ECharts/Mermaid 图表
- 组件由 `components.js` 注册表管理，骨架由 `skeleton.html` 提供，职责分离

## 使用方式

1. 将 `SKILL.md` 注册为 Agent Skill / 让agent按SKILL.md执行
2. 提供 Markdown 文件，Agent 自动完成：提取数据 → 选组件 → 组装 HTML
3. 输出文件命名：`源文件名-export-YYYYMMDD-HHmm.html`

## 适用场景

- 技术文章、研究报告、知识总结需要高质量可视化呈现
- 需要将纯文本内容转化为可交互、可分享的独立 HTML 页面
