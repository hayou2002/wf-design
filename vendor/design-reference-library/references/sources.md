# 来源与边界

最后核对：2026-11-25。来源会更新，使用前重新检查页面、许可证和维护状态。

## 组件横向对比

### Component Gallery

- 站点：https://component.gallery/
- 源码：https://github.com/inbn/component-gallery
- 价值：60 类通用组件、约 95 个设计系统、2600+ 真实案例；适合查组件标准名、别名、无障碍和不同系统实现。
- 限制：项目使用私有 Airtable 数据和 token，公开仓库没有足够数据复现整站，也未声明明确的内容许可证。
- 用法：作为公开索引阅读和链接，**不批量抓取、不镜像其数据、不把案例当模板**。

### Claude Code Minoan · component-gallery

- 仓库：https://github.com/tdimino/claude-code-minoan/tree/main/skills/design-media/component-gallery
- 价值：本地静态索引、RAG 查询、设计系统索引和 AI 界面模式覆盖，方法接近本库需求。
- 许可证：仓库代码 MIT；其抓取语料来自 component.gallery，数据权利不能仅凭代码许可证推定。
- 用法：可选安装或借鉴查询接口；不把抓取语料作为本库内置数据。

## 设计系统发现

### Awesome Design Systems

- 仓库：https://github.com/alexpate/awesome-design-systems
- 价值：约 26k stars 的设计系统目录，标记组件、Voice & Tone、设计工具包和源码。
- 许可证：Unlicense。
- 限制：它是静态索引，不是预览库；每个条目的实际许可证必须回到原项目核实。

### Awesome DESIGN.md

- 站点：https://getdesign.md/
- 仓库：https://github.com/VoltAgent/awesome-design-md
- 价值：把真实产品视觉语言整理成可移植的 `DESIGN.md`，适合学习令牌、排版和设计规则结构。
- 许可证：仓库和 `DESIGN.md` 文档为 MIT；品牌名称、商标、字体和图片仍归各品牌，不能因为仓库 MIT 就直接复用品牌素材。
- 用法：学习 `DESIGN.md` 的结构、令牌和规则表达；当前不批量导入品牌素材。

### Open Design

- 站点：https://open-design.ai/
- 仓库：https://github.com/nexu-io/open-design
- 许可证：Apache-2.0。
- 价值：本地优先的设计工作台、可移植 `DESIGN.md`、技能与模板组织方式。
- 限制：完整应用依赖 Node、桌面环境和大量可选数据；本库只借鉴结构，不复制整套产品。

## 组件与工具

### Ant Design

- 站点：https://ant.design/
- 源码：https://github.com/ant-design/ant-design
- 许可证：MIT。
- 价值：后台表格、复杂表单、企业数据密集界面的成熟模式。
- 注意：参考结构和交互，不直接套用其品牌视觉。

### Storybook

- 站点：https://storybook.js.org/
- 源码：https://github.com/storybookjs/storybook
- 许可证：MIT。
- 价值：组件目录、状态用例、交互测试和视觉回归；适合沉淀项目自有组件，不负责外部库索引。

## 认知与经验

### Oil Book

- 站点：https://book.oiloil.org
- 价值：设计认知、复杂项目、Agent 工作流、Vibe Coding 与上线复盘。
- 限制：内容有独立版权；只引用短结论并回到原始资料。

### VibeHub

- 站点：https://vibe-hub.org
- 本机：`~/.config/magpie/library/skills/vibehub`
- 价值：组件、交互、开发和 Agent 术语的认知补全。
- 限制：词典不是设计系统；有匹配词条才添加链接。

## 视觉锚点

### Oil Art Landing

- 本机：按当前宿主的技能根目录查找 `oil-art-landing`；不在工作流里写死路径。
- 价值：本地 50 套视觉锚点、索引和离线预览目录。
- 限制：只适合匹配的艺术官网方向，不作为后台组件库。

## 视频资料

B 站视频只在任务确实需要经验补充时使用。优先公开字幕或用户提供的字幕稿；需要登录时，凭据应从本机安全存储读取，不进入仓库、日志、目录或对话。无法取得字幕时记录“未完整观看”，不用标题补写观点。

