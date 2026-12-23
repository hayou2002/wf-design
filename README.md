# wf-design

> 当前版本 `0.2.15`（2026-12-23） · 常规维护每批递增 `0.0.1`

内置 [Taste Skill 参考库](references/art-direction.md#找到画面)。方向未定时按问题找样例，普通小改跳过。专业功能、业务术语和用户语言按需路由原版技能。

![wf-design 功能设计与美术创作工作流，以订阅续费页为例](assets/readme/hero.svg)

**wf-design 是给 AI 助手用的产品设计工作流。** 功能设计是核心，不需要界面也能独立完成；界面、体验和美术是另一条同等重要的设计主线。可以只讨论一个功能、创作一幅画，也可以把产品从行为规则设计到可用界面。

## 试着这样提需求

| 你可以这样说 | 工作流会关注什么 |
| --- | --- |
| 用户续费前总问还剩几天，帮我看看现有页面。 | [功能设计](references/function-design.md)先核对续费规则，检查确认页能否直接展示新到期日。 |
| 画一只雨后捞月亮的猫，爪尖碰到水时，月光变成小鱼。 | [艺术指导](references/art-direction.md)抓住爪尖触水的瞬间，给构图和画风留出空间。 |
| 做一个洗衣进度页，关掉再打开也知道还要等多久。 | [界面设计](references/sops/ui-product.md)同时考虑进度恢复、剩余时间的视觉层级、更新反馈和断网提示。 |

## 安装

```bash
npx skills add hayou2002/wf-design
```

## 怎么走

基础六步可合并。定目标、查事实、定成功条件、按需比较、制作、验证。

- 小改只检查受影响区域，不重做整套。
- 方向明确或已授权自主决定时直接推进。需要比较时用真实内容做 2～3 个有实质差异的方向。界面对比布局、字体、色彩和阅读顺序，图片对比叙事、视角或媒介。只改颜色不够。
- 复杂设计增加页面地图、真实垂直切片、分批制作和逐片审查。多页面、持续迭代或需要开发交接时，再启用[设计项目治理](references/design-governance.md)，记录当前规范、决策、资产状态和验收证据。
- 执行中出现新的业务取舍、共享规范或真实数据/权限影响，暂停当前切片并重新核对契约与验收范围。连续两轮局部修改仍失败时，固定真实内容、状态、视口和操作路径，先判断问题来源再继续修改。
- 界面操作流程还没定时，先用 `oil-ux` 定流程方案（什么算办成、最少决定、确认时机、中断恢复），写进设计契约，再交给界面实现。
- 多页面项目可将已定的设计规范写入 `DESIGN.md`，供后续页面复用。项目记录模板只在确有持续维护或交接需要时创建。
- 已有产品先沿用现有设计体系；只有用户要比较或明确要更有辨识度时才增加候选。

## 分支 SOP

按访客要做的事选择流程。比如同一个订阅产品，公开套餐介绍页走[网页设计](references/sops/web-design.md)，先安排阅读顺序，让访客有依据选购。续费管理页走[界面产品](references/sops/ui-product.md)，让用户看清到期日、费用和操作结果。两页共用视觉规范。

分支覆盖：网页/App/后台/落地页、成图与按图还原、图片与摄影、图表与架构图、视觉型演示与轻量 HTML 演示、产品展示卡、交互动效与视频素材、成套图标、HTML 分享文档、有授权的参考站复刻。

主路径按产物走：界面是 `oil-ux`（流程未定时）→ `oil-ui-pro` → `oil-frontend`；成图/按图还原是 `draw-ui`；图片是 `image-gen` + 生图策略，统一漫画墨线/透明素材再加 `oil-visual`；图表是 `diagram-design`；视觉型演示/多画幅卡片是 `oil-slide`，轻量 HTML 演示是 `oil-ppt`，产品展示卡是 `oil-showcase`；动效是 `oil-motion-effect` / `oil-motion`；图标是 `oil-icon`；HTML 分享是 `oil-html`。

具体路由、降级方式与验收见 [SOP 索引](references/sops/index.md)；主文件不再重复整张表。

## 三层技能

- **生产核心（14 个）**：`oil-tone`、`oil-ui-pro`、`oil-ux`、`oil-frontend`、`draw-ui`、`image-gen`、`oil-visual`、`diagram-design`、`oil-ppt`、`oil-slide`、`oil-icon`、`oil-motion-effect`、`oil-motion`、`oil-html`。每个分支只选一条主路径。
- 界面体验四核心按需使用。`oil-ui-pro` 管视觉，`oil-ux` 管交互，`oil-motion-effect` 管反馈，`oil-tone` 管文案。这些界面技能不替代功能设计和领域建模。
- **功能规则未定时，与开发在选型前共定角色、默认值、状态、冲突和失败恢复。** 纯后台功能不要求制作页面；开发实现后用共同的正常路径和反例复核。
- 用户使用日常语言时，按需加载 `pathfinder`、`reframe`、`domain-modeling` 与 `vibehub`，保留有价值的专业术语并说明实际影响。
- **按问题选用**。术语不清时查 `vibehub`，艺术官网视觉稿用 `oil-art-landing`，复杂分工用 `wf-agent-team`。作者材料不足时用 `oil-write`，界面审美有争议时查 `tastemaker`。小改直接做，已有证据直接复用。
- **按需增强**：`oil-showcase`、`handraw-style`、`oil-cover`、`bulkgen`、`clone-website`、`ux-review`。只在对应产物出现时加载；未安装时按 SOP 降级，不假装可用。
- **路由以职责为核心**。宿主入口、局部脚本和参考资源可以由 Agent 按当前环境调整或跳过，不要求每个宿主都完成同一套适配。只要核心路由清楚、缺失有降级、结果有验收，就继续工作并记录未验证部分。

## 质量门

- 底线按 [quality.md](references/quality.md) 逐条过，任何一条失败即阻断。
- 体验看任务结果和恢复，艺术看是否实现创作意图。
- 细节问题在切片内修完，不留给“后续优化”。
- 网页用真实浏览器打开，图片真打开，演示真播放，动效真实操作；没看就写“视觉未验证”。
- 有流程方案的界面任务，确认放在后果之前，中断后能接着办，界面说出口的结果逐条核实。
- 复杂或视觉大改时，独立评审只看目标、成品截图和必要参考，不给实现历史。按位置、影响和改法反馈，区分缺陷与审美偏好。最多两轮，未解决的风险单列。
- 交付前对照设计契约核实范围、非目标、必须复用项和重新验收范围。生成图不能冒充真实产品截图、客户案例或数据；透明素材必须是真 Alpha。
- [生图策略](references/image-prompt.md)按约束分自由创作、艺术指导、精确控制。

## 交付前自检

```bash
py -3 scripts/design_check.py check <路径>
```

检查标题、占位文字、图片路径、本机路径、SVG 和透明 PNG。退出码 1 表示有阻断项，先改再交。

## 依赖

技能按需安装，一个不装也能走底座（只是产出靠通用能力）。主路径缺失时按 SOP 的降级路径走，并说明影响。宿主相关扩展可以适配、跳过或留待验证：

- 图片：`image-gen` + 按需选生图策略；统一插画/透明素材再用 `oil-visual`；`handraw-style` 未安装不影响默认路径。
- 图表：`diagram-design` 未安装时手写 SVG/HTML，仍按图表 SOP 自检。
- 动效：`oil-motion-effect` 未安装时按原生 CSS/JS 和动效细则执行。
- 演示：`oil-slide` 缺失时用 `oil-ppt` 或 HTML/CSS；`oil-ppt` 缺失时用 HTML/CSS。
- 文案：`oil-tone` 未安装时用通用写作能力；`vibehub` 用于把模糊描述转成准确术语，不替代设计判断。
- 流程：`oil-ux` 未安装时按通用流程判断补上完成条件、最少决定、确认时机和中断恢复，写进契约。
- 艺术落地页：`oil-art-landing` 未安装时用 `oil-ui-pro` 的方向探索 + `oil-frontend` 落地。
- 协作：`wf-agent-team` 未安装时保留主 Agent + 一次性子 Agent，不升级固定小队。
- 参考站：`clone-website` 未安装时用截图 + 计算样式分析 + 手写实现。

## 同系列

- [wf-maker](https://github.com/hayou2002/wf-maker):把流程做成工作流 Skill
- [wf-github-ops](https://github.com/hayou2002/wf-github-ops):本地 Git 整理与 GitHub 上传
- [wf-vibecode](https://github.com/hayou2002/wf-vibecode):日常 Vibe Coding
- [wf-hana-app](https://github.com/hayou2002/wf-hana-app):Hana 扩展应用开发
- [wf-office](https://github.com/hayou2002/wf-office):办公文档排版与验收

项目治理模板：[设计项目治理](references/design-governance.md) · [项目记录](references/templates/design-project.md)

## 许可

MIT
