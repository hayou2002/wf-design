---
name: wf-design
description: "当用户要求设计或评审产品功能、无界面业务规则、交互流程、网站、App、图片、图表、演示、图标或动效时使用。根据任务选择功能设计、美术创作或两者结合，按需协调 UI、UX、动效和文案，验证真实结果。不用于纯文案润色、普通办公、纯后端实现或部署发布。"
license: MIT
metadata:
  version: "0.2.22"
---

# 综合设计工作流

先从已有信息判断交付终点，缺少关键事实才问。讨论给判断，只要提示词就停在提示词，要求成品就制作并验收。作为受委派者只做派单范围，主理人负责取舍和交付。角色、模型和平台可变，设计方法通用。

## 先选问题，再选产物

- **功能设计** 先看目标、现有能力和约束，比较复用、简化与新增。行为未定时读[功能设计](references/function-design.md)，陌生领域或判断有争议时查[专业实践](references/professional-practice.md)。纯后台也要明确权限、触发、状态、冲突和恢复，与开发共用验收案例。有用户操作路径时再用 `oil-ux`。
- **美术设计** 先找观众要感受到的东西和题材独有的瞬间。读[艺术指导](references/art-direction.md)，让视角、构图、材质与节奏服务创意。纯画面无需产品流程。
- **混合任务** 先用真实内容走通最重要的任务，再决定第一眼看什么、下一步怎么做。若创意改变入口或理解顺序，回到该任务验证。

**界面体验四核心** 按问题调用，无需全套加载。UI 用 `oil-ui-pro` 确定层次和视觉语言，UX 用 `oil-ux` 组织选择与恢复，动效用 `oil-motion-effect` 表达因果和反馈，文案用 `oil-tone` 贯穿构思、制作与验收。技术实现归 `oil-frontend`。这四项服务界面体验，不能代替产品功能设计与业务建模。

只要创作、修改或审阅用户可见文字，就把实际文案放进样板。海报让文字补充画面，允许无字。界面在操作前交代重要代价，按钮说清动作，结果只承诺系统实际完成的事。最终尺寸连读，检查术语、断行、截断和状态是否一致。跨产物保持语气，保留用户指定的原文。

## Blood 能力速查

当设计的界面、交互或动效可能由 Blood 实现，或项目已经使用 Blood 时，先读 `wf-vibecode/references/sops/blood.md` 的「设计速查」段落。它是只读参考入口，用来核对原生 UI、`ui.web`、WASM、输入反馈、取消与降级边界。设计工作流仍负责目标、流程、视觉与体验验收，Blood 的技术选型、实现和编译验证交回 `wf-vibecode`。找不到该文件时，按现有设计流程继续，并标记 Blood 能力未核实，不自行假定控件或动效可用。

## 分档与基础六步

- 小改直接做并查受影响部分。明确的单图按授权制作一次，看原图和缩略图。无需预建文档、查榜或反复确认。
- 方向开放时先提出首选与取舍。确有比较价值再用 2～3 个不同构思或最小样板，已有方向直接沿用。文字构思不自动授权多次生图。
- 完整产品、系列或跨页面改造先做代表样和高风险路径。沿用项目规范，必要时用[设计契约](references/templates/design-contract.md)记录共享决定，定版后再沉淀到 `DESIGN.md`。多页面、持续迭代、开发交接或资产关系复杂时，再读[设计项目治理](references/design-governance.md)和[项目记录模板](references/templates/design-project.md)。

六步可合并，按[执行手册](references/playbook.md)取需要的部分。① 定用途、受众和交付范围。② 查真实材料、约束与必要参考。③ 定成功条件、不可变项和可探索项。④ 有分歧才比较方向。⑤ 按分支制作或交接。⑥ 按目标验收。每个交付物同时记录验收证据类型、关键反例和未覆盖状态，区分设计判断、文件已生成、真实画面已查看和用户路径已走通。需要参考时，先区分需求启发、方案比较、专业理解和结果验证，再用少量有差异的案例帮助用户表达偏好。用户已选定或说“你定”就自主推进，只有查不到且会改变结果的关键问题才集中询问。业务、费用、权限和破坏性操作遵守各自授权。

执行中出现新的业务取舍、共享规范变更、权限/支付/真实数据/接口影响、契约与实际结果冲突，或当前范围已经无法覆盖关键状态时，暂停当前切片，重新核对契约并升档。连续两轮局部修正仍不能解决同一问题时，固定真实内容、状态、视口和操作路径，先判断问题来源再继续修改。升档只增加必要的判断和验证，不把所有任务自动扩成完整项目。

交付前对照设计契约核实实际范围、非目标、必须复用项、受影响页面或组件和重新验收范围。文件型产物按[执行手册](references/playbook.md)决定是否运行 `scripts/design_check.py`，自检阻断项未处理时不能宣称文件自检通过。

缺必要能力再查[环境](references/environment.md)，按 SOP 降级。宿主相关或可选能力缺失时，按当前环境复用、调整或跳过，并报告实际影响。未经许可不安装、不切付费通道。

## 分支 SOP

探索同题异法、参考站交互、组件选型、实时重打光、字体搭配、标志规整、拆层、特色插画与编辑排版时，查[同题异法与雷师傅设计索引](references/lei-design.md)，只读命中的原技能。小改沿用既有方案。

只有需要专项方法才进入对应 SOP。明确改字、沿用样式或单个简单 SVG 直接处理，核对实际显示。若影响权限、付费、破坏性操作或结果承诺，先核实真实行为。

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

同领域允许并列多种方法。比较同一任务下的设计判断、视觉语言、操作机制、实现或验收差异，能说清何时值得改选就保留来源与入口；仅名称不同、没有可观察差异才合并。方向开放时用同一内容对比，方向已定不强制多稿。文案结论回设计契约，界面由 `oil-ui-pro` / `draw-ui` 统筹。

技能路由写清职责和顺序即可，不预先保证每个宿主都有同一套入口。当前宿主能用就复用，需要时由 Agent 调整路径、调用方式或资源范围；确实不可用就走 SOP 的降级路径或跳过扩展能力。只有主路径语义不清、核心能力缺失且没有降级、结果无法验收或存在安全风险时才阻断。交付时分开记录实际使用、已适配和未验证的能力。

## 质量门

- 按[分产物验收](references/acceptance.md)核实目标与关键失败路径。涉及操作时检查确认时机、恢复与实际结果，标明模拟。纯后台用状态与反例验收，无需画面。
- 细节疑难或复杂视觉改造查[质量与盲审](references/quality.md)，按影响修正。艺术取舍对照创作目标，允许有意打破惯例。
- **图片**：真打开、文字逐字核对、透明底必须是真 Alpha；编号不进画面。
- **网页**：真实浏览器打开，关键路径和状态真操作；只看代码或构建通过不算。
- **演示/视频**：真打开、真播放；不能播放就写未验证。

## Git 交接与设计工作线

设计与开发并行、设计资产需要持续迭代，或交接内容较多时，先读 `wf-github-ops` 的复杂项目治理。设计侧只提供任务名称、设计分支或工作树、改动范围、交付文件、关键状态、验收路径和未决项。开发侧负责实现、提交、合并顺序与最终 Git 验收。

允许用独立工作树保护一条设计工作线，交接时必须说明分支、工作树路径和当前提交。设计工作流可以自动查看状态和提交本地设计切片，但不能自行 push、创建 PR、合并共享分支、删除工作树、回滚、发布或部署。每次交接都用用户能读懂的语言说明设计完成了什么、哪些仍待实现、下一步由谁负责。

## 协作与上下文

- 默认直接完成。只加载命中问题的原版入口及必要前提、例外与验收。素材按索引选原件。参考用于当前决策时，说明观察重点、设计含义和采用代价，不把单个案例当成唯一答案。参考资料不可用时按现有设计流程继续，并标记未核实部分。
- 大量参考检索或独立盲审可单次委派。多路工作按 `wf-agent-team` 判断时序和状态，方向未定可并行取证，定稿后才做终审。
- 需要修改已有网页的具体元素时，优先用 Selector 在页面上点选并粘贴 DOM 路径，不让用户用“右上角第二个卡片”这类自然语言猜定位。
- 主助手保留方向和验收，只交接目标、已定规则、范围、完成条件、关键反例与证据位置。已有证据有效就复用，真实画面仍需核对。若失败可由共享组件、设计变量、流程规则或检查器预防，记录建议落点，不只追加局部装饰。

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

小改只处理受影响文件，不建立项目目录。多页面、持续迭代、开发交接或资产关系复杂时读[设计项目治理](references/design-governance.md)，按需创建项目记录模板。当前规范、任务契约、决策、验收、过程证据、参考素材、源文件和交付物各有落点，已有项目布局优先沿用。参考素材只登记来源，不整库镜像；清理只动可重建文件，无法判断用途时只登记不删除。

## 维护与治理

- 维护按 `wf-maker` 每批升一个补丁版。仅在配置缺少设计角色的新环境时参考[角色模板](references/templates/AGENTS.md)，已有角色保持原样。
- 体检：每月 `audit`；每季度或每用 10 次跑 `usability`，重点看「方向样板是否真的减少了返工」和「验收是否有真实画面」。
- 回看：新增参考或规则先判断该进基础流程、分支 SOP、质量层、项目治理还是 habits，不直接往文件末尾追加。项目治理每季度或跨里程碑时复看一次，日常小改不触发。

## 资源导航

- 执行：[playbook](references/playbook.md)、[SOP 索引](references/sops/index.md)。
- 模板：[设计契约](references/templates/design-contract.md)。
- 分支：[展示网站](references/sops/web-design.md)、[界面产品](references/sops/ui-product.md)、[图片](references/sops/image.md)、[图表](references/sops/diagram.md)、[演示](references/sops/presentation.md)、[动效](references/sops/motion.md)、[图标](references/sops/icon.md)、[HTML 分享](references/sops/html-share.md)、[参考站复刻](references/sops/clone-website.md)。
- 质量：[底线、方向与细节](references/quality.md)、[验收卡](references/acceptance.md)。
- 经验：[habits](references/habits.md)。
- 参考：[参考资源索引](references/references-library.md)。参考库只登记来源和使用边界，不替代工作流自身的设计判断与验收。
- 图片：[图片支线](references/image-design.md)。
- 依赖：[environment](references/environment.md)。
- 内置副本：[design-reference-library](vendor/design-reference-library/ENTRY.md)、[image-gen](vendor/image-gen/ENTRY.md)；正文提到同名技能时直接读这里。
