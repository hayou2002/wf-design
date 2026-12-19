---
name: wf-design
description: "当用户要求设计或评审产品功能、无界面业务规则、交互流程、网站、App、图片、图表、演示、图标或动效时使用。根据任务选择功能设计、美术创作或两者结合，按需协调 UI、UX、动效和文案，验证真实结果。不用于纯文案润色、普通办公、纯后端实现或部署发布。"
license: MIT
metadata:
  version: "0.2.10"
---

# 综合设计工作流

先从已有信息判断交付终点，缺少关键事实才问。讨论给判断，只要提示词就停在提示词，要求成品就制作并验收。作为受委派者只做派单范围，主理人负责取舍和交付。角色、模型和平台可变，设计方法通用。

## 先选问题，再选产物

- **功能设计** 先读[专业设计实践](references/professional-practice.md)，保持全流程专业判断。再找用户要办成的事。检查已有功能、规则和约束，比较复用、简化和新增，再决定入口及默认行为。读[功能设计](references/function-design.md)，操作路径交给 `oil-ux`。功能设计是独立主线。即使没有页面，也要定能力边界、触发方式、权限、状态变化、冲突与失败恢复，用可验证的结果交付。涉及工程时在选型前和验收时与开发共用这份规则。
- **美术设计** 先找观众要感受到的东西和题材独有的瞬间。读[艺术指导](references/art-direction.md)，让视角、构图、材质与节奏服务创意。纯画面无需产品流程。
- **混合任务** 先用真实内容走通最重要的任务，再决定第一眼看什么、下一步怎么做。若创意改变入口或理解顺序，回到该任务验证。

**界面体验四核心** 按问题调用，无需全套加载。UI 用 `oil-ui-pro` 确定层次和视觉语言，UX 用 `oil-ux` 组织选择与恢复，动效用 `oil-motion-effect` 表达因果和反馈，文案用 `oil-tone` 贯穿构思、制作与验收。技术实现归 `oil-frontend`。这四项服务界面体验，不能代替产品功能设计与业务建模。

只要创作、修改或审阅用户可见文字，就把实际文案放进样板。海报让文字补充画面，允许无字。界面在操作前交代重要代价，按钮说清动作，结果只承诺系统实际完成的事。最终尺寸连读，检查术语、断行、截断和状态是否一致。跨产物保持语气，保留用户指定的原文。

## 分档与基础六步

- 小改直接做并查受影响部分。明确的单图按授权制作一次，看原图和缩略图。无需预建文档、查榜或反复确认。
- 方向开放时先提出首选与取舍。确有比较价值再用 2～3 个不同构思或最小样板，已有方向直接沿用。文字构思不自动授权多次生图。
- 完整产品、系列或跨页面改造先做代表样和高风险路径。沿用项目规范，必要时用[设计契约](references/templates/design-contract.md)记录共享决定，定版后再沉淀到 `DESIGN.md`。

六步可合并，按[执行手册](references/playbook.md)取需要的部分。① 定用途、受众和交付范围。② 查真实材料、约束与必要参考。③ 定成功条件、不可变项和可探索项。④ 有分歧才比较方向。⑤ 按分支制作或交接。⑥ 按目标验收。用户已选定或说“你定”就自主推进，只有查不到且会改变结果的关键问题才集中询问。业务、费用、权限和破坏性操作遵守各自授权。

按需要检查依赖，先看[环境](references/environment.md)。仅调用所需技能，缺项时按 SOP 降级，未经许可不安装、不切换付费通道。

## 分支 SOP

先按产物选一条主路径，再读对应 SOP；同一任务不叠加两个相似技能。

| 界面与内容 | 默认主路径 | SOP |
| --- | --- | --- |
| 官网、落地页、作品集与展示网站 | 按访客决策顺序组织内容，艺术主视觉可选 `oil-art-landing` | [web-design](references/sops/web-design.md) |
| 任务型 Web、App、后台与局部组件 | `oil-ux`（流程未定时）→ `oil-ui-pro` → `oil-frontend` | [ui-product](references/sops/ui-product.md) |
| 成图设计稿、按截图还原、小程序高保真 | `draw-ui` | [ui-product](references/sops/ui-product.md) |
| 封面、插画、海报、社媒卡、信息图、IP、电商图、摄影 | `image-gen` + [生图策略](references/image-prompt.md)；漫画墨线/透明素材用 `oil-visual` | [image](references/sops/image.md) |
| 图表、架构图、流程图、时序、ER、桑基、数据图 | `diagram-design`；纯数据图可选 `data-visualization` | [diagram](references/sops/diagram.md) |

| 演示与动态 | 默认主路径 | SOP |
| --- | --- | --- |
| 视觉型演示、旧 PPT 翻新、3:4/9:16/1:1 图文卡片 | `oil-slide` | [presentation](references/sops/presentation.md) |
| 轻量 16:9 HTML 演示、已有 oil-ppt 项目 | `oil-ppt` | [presentation](references/sops/presentation.md) |
| 产品截图展示卡、功能拆解图、Bento 总览 | `oil-showcase`（按需） | [presentation](references/sops/presentation.md) |
| 交互动效、连续镜头、AI 视频素材 | `oil-motion-effect` / `oil-motion` | [motion](references/sops/motion.md) |

| 交付与复刻 | 默认主路径 | SOP |
| --- | --- | --- |
| 成套功能图标、栏目图标、品牌图标 | `oil-icon` | [icon](references/sops/icon.md) |
| 用户点名的 HTML 分享文档 | `oil-html` | [html-share](references/sops/html-share.md) |
| 有授权的参考站复刻、逆向 | `clone-website`（按需安装） | [clone-website](references/sops/clone-website.md) |

分支按产物选，四核心按问题配合。缺少专业技能时说明影响，不宣称已使用。

技能按三层使用，不把“会用一点设计”的都塞进生产核心：

- **生产核心**：每个分支真正需要的主技能，共 14 个：`oil-tone`、`oil-ui-pro`、`oil-ux`、`oil-frontend`、`draw-ui`、`image-gen`、`oil-visual`、`diagram-design`、`oil-ppt`、`oil-slide`、`oil-icon`、`oil-motion-effect`、`oil-motion`、`oil-html`。
- **按问题选用**：陌生专业领域读 `pathfinder`，做法与目标冲突读 `reframe`，业务概念有歧义读 `domain-modeling`，术语用 `vibehub`，原创长文缺作者材料时用 `oil-write`，艺术官网视觉稿用 `oil-art-landing`，需要独立分工才用 `wf-agent-team`。界面审美有争议时可读 `tastemaker`，只补充未解决的判断。
- **按需增强**：只在对应产物出现时加载：`oil-showcase`、`handraw-style`、`oil-cover`、`bulkgen`、`clone-website`、`ux-review`。

新增技能必须补一个现有技能不能做的能力，或明显提升质量/速度；只是“也懂一点设计”的不加。支持层也不改变主路径：文案结论回设计契约，视觉判断仍由 `oil-ui-pro` / `draw-ui` 负责。

## 质量门

- **底线**：只查 [quality.md](references/quality.md) 中与本次产物相关的客观问题，复用已有证据。
- **体验与艺术**：走查成功与关键失败路径。评价艺术选择时对照创作目标，允许有意打破惯例。
- **流程**：有流程方案的界面任务，确认放在后果之前、中断后能接着办，界面说出口的结果逐条核实，模拟的标明模拟。
- **细节**：字体、图标、动效按 [quality.md](references/quality.md) 的细节补遗。
- **独立复审**：复杂或视觉大改按 [quality.md](references/quality.md) 盲审。按影响处理，不以分数返工。
- **分产物验收**：按 [acceptance.md](references/acceptance.md) 只读对应小节。
- **图片**：真打开、文字逐字核对、透明底必须是真 Alpha；编号不进画面。
- **网页**：真实浏览器打开，关键路径和状态真操作；只看代码或构建通过不算。
- **演示/视频**：真打开、真播放；不能播放就写未验证。

## 协作与上下文

- 默认主 Agent 完成；需要独立截图评审、参考检索或一条切片时，可自主派一次性子 Agent。
- 复杂设计且页面/文件归属能分开时，按 `wf-agent-team` 的条件自主升级固定小队（默认支持层，已安装）；方向未定、同文件强耦合、严格串行不扩队。
- 子 Agent 只拿任务包：目标、范围、相关文件、验收、禁改、已确认决策和返回格式；不让它猜完整对话。
- 需要修改已有网页的具体元素时，优先用 Selector 在页面上点选并粘贴 DOM 路径，不让用户用“右上角第二个卡片”这类自然语言猜定位。
- 工作流只写调度和交接：谁在什么时候用什么技能、交出什么、怎么验收；角色专属的完整执行规范放对应子 Agent 配置或技能本体，不在每次任务包里重复。
- 主 Agent 保留设计契约、方向选择和最终验收；子 Agent 汇报不能代替真实画面验收。

## 停下来问

- 缺少关键决策且没有授权代选时，给首选和取舍，等用户决定。
- 要破坏性覆盖、删除或移动未授权的已有内容：先问。
- 要动真实数据、权限、线上配置、费用或发布：按原业务工作流停点确认。
- 参考站没有授权：只做结构与文字分析，不做像素级复刻。

## 重点强调与约束

- C1 事实、建议、待核实分开：未验证的结论不交给执行者照抄。
- C2 真看过才算验收：网页用真实浏览器，图片真打开，演示真播放；没看就写「视觉未验证」。
- C3 一个职责一个主技能：设计判断、成图、代码实现、图片风格各司其职；换路说明影响范围。
- C4 设计稿不等于实现：测试通过不能替代视觉与真实任务验收。

完整字段与执行证据见 [constraints.md](references/constraints.md)。

## 文件治理

设计产物按五区放：源文件、组件和设计稿留在项目既有位置；`DESIGN.md`、验收记录和决策进项目 `docs/`；过程小样、截图和评审证据进 `.oil-ui/<任务>/` 或项目既有过程目录；交付图、导出和演示文件进 `outputs/`；一次性截图与临时导出进 `_temp/`。参考素材只登记来源，不整库镜像；清理只动可重建文件。

## 维护与治理

- 维护按 `wf-maker` 每批升一个补丁版。仅在配置缺少设计角色的新环境时参考[角色模板](references/templates/AGENTS.md)，已有角色保持原样。
- 体检：每月 `audit`；每季度或每用 10 次跑 `usability`，重点看「方向样板是否真的减少了返工」和「验收是否有真实画面」。
- 回看：新增参考或规则先判断该进基础流程、分支 SOP、质量层还是 habits，不直接往文件末尾追加。

## 资源导航

- 执行：[playbook](references/playbook.md)、[SOP 索引](references/sops/index.md)。
- 模板：[设计契约](references/templates/design-contract.md)。
- 分支：[展示网站](references/sops/web-design.md)、[界面产品](references/sops/ui-product.md)、[图片](references/sops/image.md)、[图表](references/sops/diagram.md)、[演示](references/sops/presentation.md)、[动效](references/sops/motion.md)、[图标](references/sops/icon.md)、[HTML 分享](references/sops/html-share.md)、[参考站复刻](references/sops/clone-website.md)。
- 质量：[底线、方向与细节](references/quality.md)、[验收卡](references/acceptance.md)。
- 经验：[habits](references/habits.md)。
- 参考：[参考资源索引](references/references-library.md)。
- 图片：[图片支线](references/image-design.md)。
- 依赖：[environment](references/environment.md)。
- 内置副本：[design-reference-library](vendor/design-reference-library/ENTRY.md)、[image-gen](vendor/image-gen/ENTRY.md)；正文提到同名技能时直接读这里。
