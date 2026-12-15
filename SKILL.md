---
name: wf-design
description: "当用户要做网页、App、后台、落地页、图片、图表、演示、图标、交互动效，或要评审/改进视觉产物时使用；先定任务与分档，核验事实与参考，写设计契约，用 2～3 个差异明显的方向样板确认，再按产物进入 SOP 制作和真实验收。不用于普通办公文档、知识笔记、学习材料、只改文案或一个间距，也不替代完整开发、部署与发布。"
license: MIT
metadata:
  version: "0.1.5"
---

# 设计工作流

让没有设计基础的人看懂当前决定、进度和结果。这里只放所有设计任务共用的基础流程；具体产物怎么选技能、怎么制作、怎么验收，进入对应分支 SOP。

> 开工先跑 `py -3 scripts/check_deps.py --bootstrap`：齐全只回一行，缺项按提示装；之后不重复全量检查，真正缺依赖时跑 `--need 名字`。

## 什么时候用

做网页、App、后台、界面模块、成图设计稿、图片、图表、演示、图标、交互动效或视觉型展示物料。

界面操作流程还没定（新功能、流程简化、误操作排查）时，先用 `oil-ux` 定流程，再把方案交给界面实现。

不走：普通办公文档（`wf-office`）、知识笔记与正式文件排版、学习材料（`learning-material-design`）、只改文案或一个间距、完整开发/部署/发布。

## 先分档

小改只检查受影响区域；简单设计走“简报 → 参考 → 契约 → 方向样板 → 制作与验收”；复杂设计再加页面地图、真实垂直切片和逐片审查。完整分档与判断见 [playbook](references/playbook.md)。

已有产品优先沿用现有体系；只有要做方向比较或原方向确实不适配时，才增加候选。

## 基础六步

| # | 阶段 | 做什么 | 做到才算过 | 停点 |
| --- | --- | --- | --- | --- |
| 1 | 任务与分档 | 用 1–3 个会改变方向的问题补齐偏好、讨厌项、参考和真实内容；确认模型与复杂度 | 设计简报能说清谁在什么场景要什么；模型短板已知道 | 目标不唯一时先问 |
| 2 | 事实与参考 | 查项目、数据、规范、现有组件和必要外部参考；把参考图整理成可打开的 Moodboard | 事实 / 建议 / 待核实分开；参考只借审美与结构，不照抄 | 大改先确认参考意向 |
| 3 | 设计契约 | 定页面职责、层级、状态、响应式和共享变量；选定方向后沉淀 `DESIGN.md` | 一页契约能让执行者不再猜；共享变量有单一来源 | 契约未确认不做整套 |
| 4 | 方向样板 | 用真实内容做 2～3 个差异明显的方向，至少差在字体、版式、色彩 | 用户选定方向，或明确说「你定」；样板能打开 | 方向未定不铺开 |
| 5 | 分支制作 | 读命中的 SOP，按已确认契约做真实切片 | 当前切片能运行/能看/能验收 | 改契约或跨片时先确认 |
| 6 | 验收交付 | 底线、方向、细节、真实画面、独立复审和实现分项验收 | 每条结论有证据；L2/L3 或视觉大改有独立截图复审记录；未验证项写清 | 没真看过不算通过 |

界面任务的操作流程还没定时，步骤 1–3 先由 `oil-ux` 给流程方案：什么算办成、最少的决定、确认放在后果之前、中断后接着办；视觉与界面仍归 `oil-ui-pro`。

方向样板不要修补一个明显平庸的首稿；首稿只是模板感，换方向，不在旧地基上反复加装饰。这个判断来自 Oil Book 的 AI 界面设计经验。

方向差异必须落在字体、版式、色彩三个维度，不能只换颜色；需要时明确要求「大胆排版，打破居中对称和常规卡片堆叠」。方向选定后，把配色、字体、字号、间距、圆角、组件和图片策略沉淀到项目 `DESIGN.md`，后续页面只引用，不在每个页面重新发明。

选模型时先看 DesignArena 等盲测榜的真实网页/界面对比；接触新模型时，用一句简单需求看它的原生审美，不先堆复杂规则。榜单和模型会变，不把具体模型名写死。视觉模型常伴生文案问题，解释性小字、空泛标题和别扭按钮要主动精简，必要时交给 `oil-tone`。

设计契约可直接用 [一页模板](references/templates/design-contract.md)；L2/L3 填完整版，小改只填变化部分。

## 分支 SOP

先按产物选一条主路径，再读对应 SOP；同一任务不叠加两个相似技能。

| 界面与内容 | 默认主路径 | SOP |
| --- | --- | --- |
| 网页、App、后台、落地页、界面模块 | `oil-ux`（流程未定时）→ `oil-ui-pro` → `oil-frontend`；艺术落地页可选 `oil-art-landing` | [ui-product](references/sops/ui-product.md) |
| 成图设计稿、按截图还原、小程序高保真 | `draw-ui` | [ui-product](references/sops/ui-product.md) |
| 封面、插画、海报、社媒卡、信息图、IP、电商图、摄影 | `image-gen` + [六段 Brief](references/image-prompt.md)；漫画墨线/透明素材用 `oil-visual` | [image](references/sops/image.md) |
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

分支只负责“这个产物怎么做深”；所有分支仍要过基础六步和下面的质量门。界面体验由三件核心技能分担：`oil-ui-pro` 管界面，`oil-ux` 管交互与流程，`oil-motion-effect` 管动效反馈。外部技能未安装时按 SOP 的降级路径走，不假装可用。

技能按三层使用，不把“会用一点设计”的都塞进生产核心：

- **生产核心**：每个分支真正需要的主技能，共 13 个：`oil-ui-pro`、`oil-ux`、`oil-frontend`、`draw-ui`、`image-gen`、`oil-visual`、`diagram-design`、`oil-ppt`、`oil-slide`、`oil-icon`、`oil-motion-effect`、`oil-motion`、`oil-html`。
- **默认支持层**：在基础六步的固定节点挂载，不单独承担一个分支：`oil-tone` 在步骤 3 和 6 统一标题、按钮与交付表达；`vibehub` 在步骤 1 把模糊描述转成准确术语；`oil-art-landing` 在步骤 4–5 做艺术品牌官网/多屏落地页视觉稿；`wf-agent-team` 在步骤 4–5 组织独立探索、切片制作与评审。
- **按需增强**：只在对应产物出现时加载：`oil-showcase`、`handraw-style`、`oil-cover`、`bulkgen`、`clone-website`、`ux-review`。

新增技能必须补一个现有技能不能做的能力，或明显提升质量/速度；只是“也懂一点设计”的不加。支持层也不改变主路径：文案结论回设计契约，视觉判断仍由 `oil-ui-pro` / `draw-ui` 负责。

## 质量门

- **底线**：逐条过 [quality.md](references/quality.md) 的 Floor；任何一条失败即阻断。
- **方向**：一个记忆点、镜像测试、真实材料三栏；例外写理由。
- **流程**：有流程方案的界面任务，确认放在后果之前、中断后能接着办，界面说出口的结果逐条核实，模拟的标明模拟。
- **细节**：字体、图标、动效按 [quality.md](references/quality.md) 的细节补遗。
- **独立复审**：L2/L3 或视觉大改，用无上下文子 Agent 只看截图和 2–4 张 Moodboard 参考图，按 10 分制指出位置与改法；低于 9 分在当前切片修，最多 2 轮，不无限循环。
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

- 目标不唯一或方向样板未确认：先列出候选，等用户选。
- 要覆盖、删除、移动已有内容：先问。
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

- 版本：同一维护批次收口 +0.0.1，用 `wf.py bump` 记一条 `history`；只是用它做设计、只读检查或刷新参考基线都不升版。
- 体检：每月 `audit`；每季度或每用 10 次跑 `usability`，重点看「方向样板是否真的减少了返工」和「验收是否有真实画面」。
- 回看：新增参考或规则先判断该进基础流程、分支 SOP、质量层还是 habits，不直接往文件末尾追加。

## 资源导航

- 执行：[playbook](references/playbook.md)、[SOP 索引](references/sops/index.md)。
- 模板：[设计契约](references/templates/design-contract.md)。
- 分支：[网页与界面](references/sops/ui-product.md)、[图片](references/sops/image.md)、[图表](references/sops/diagram.md)、[演示](references/sops/presentation.md)、[动效](references/sops/motion.md)、[图标](references/sops/icon.md)、[HTML 分享](references/sops/html-share.md)、[参考站复刻](references/sops/clone-website.md)。
- 质量：[底线、方向与细节](references/quality.md)、[验收卡](references/acceptance.md)。
- 经验：[habits](references/habits.md)。
- 参考：[参考资源索引](references/references-library.md)。
- 图片：[图片支线](references/image-design.md)。
- 依赖：[environment](references/environment.md)。
- 内置副本：[design-reference-library](vendor/design-reference-library/ENTRY.md)、[image-gen](vendor/image-gen/ENTRY.md)；正文提到同名技能时直接读这里。







