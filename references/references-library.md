# 参考资源索引

只在基础六步的“事实与参考”确实需要外部参考时读取。按真实任务选来源，不全量浏览；参考检索不是每个设计任务的必经步骤。
## 目录

- 四种处置
- 核心生产线
- 默认支持层
- 按需增强
- 已提炼
- Oil Book 参考
- 评估后不采用
- 模板怎么找
- 冲突对与配额
- AI 先检索具体问题
- 参考顺序
- 灵感库（仅链接）
- 从 URL 逆向参考
- 预览与许可
- 参考库维护
- 视频经验

## 四种处置

| 处置 | 含义 | 约束 |
| --- | --- | --- |
| 安装 | 技能在本机，可被触发，由 `sources.json` 登记哈希 | 有明确的单一职责，不与 oil-* 抢同一件事 |
| 提炼 | 只把规则或数值写进本工作流，原仓库作溯源 | 不复制主题包、模板和整段文案 |
| 取样 | 不常驻；需要时读上游的单个文件或条目 | 一次最多取样 2 个，不整库下载 |
| 仅链接 | 付费、受限、未验证或体量过大 | 只记入口、条件和许可，不假装可用 |

先本地 oil-*，再外部；同一职责只留一个主用。选路结果写进设计简报。

## 核心生产线

这些是默认安装、跨分支高频的技能。`design-reference-library` 与 `image-gen` 是内置副本，其余按来源安装。

| 技能 | 来源与许可 | 用在哪 | 边界 |
| --- | --- | --- | --- |
| oil-ui-pro | oil-oil/oil-ui（Pro 通过 oil-cli），v0.35.3 | UI/UX 方向、设计契约、真实浏览器截图评审 | 只做设计判断，不写业务代码 |
| oil-frontend | oil-oil/oil-frontend，MIT | 组件、Token、数据状态、弹层、动效性能与前端验证 | 不做视觉方向；视觉判断回 oil-ui-pro |
| draw-ui | oil-oil/draw-ui | 成图设计稿、按截图/设计稿还原、小程序高保真 | 不用于普通插画、海报、图表 |
| oil-tone | oil-oil/oil-tone，MIT | 用户可见文案 | 贯穿方向探索、样板和成品走读，核对事实和语气 |
| image-gen | 本工作流内置副本 | 本机文生图/改图执行通道 | 只负责执行；提示词按 [生图策略](image-prompt.md) |
| oil-visual | oil-oil/oil-visual，MIT | 漫画墨线解释图、透明角色/物件素材 | 不是通用生图器；不套写实摄影/电商/UI |
| diagram-design | cathrynlavery/diagram-design，MIT，v2.6 | 54 类架构/流程/数据图 HTML/SVG | 首次使用过 style guide gate；Windows 用 `py -3` 跑 `self_check.py` |
| oil-ppt | oil-oil/oil-ppt，v1.0.0 | 轻量 16:9 HTML 演示、已有 oil-ppt 项目、按需 PPTX | 不做旧 PPT 翻新/多画幅组图；那类走 oil-slide |
| oil-slide | oil-oil/oil-slide，MIT，v0.10.0 | 视觉型演示、发布会、旧 PPT 翻新、3:4/9:16/1:1 图文卡片 | 依赖 Python/Playwright/LibreOffice 时先验证；缺依赖降级 HTML/图片版 |
| oil-icon | oil-oil/oil-icon，MIT | 成套图标、栏目图标、品牌图标 | 单个简单图标直接写 SVG；不混图标风格 |
| oil-motion-effect | oil-oil/oil-ui，MIT，v0.35.3 | 界面微交互、弹层/页面转场、状态切换、逐帧手感检查 | 原生 CSS 优先；Node.js 22+；逐帧检查需 Chrome/Chromium/Edge |
| oil-motion | oil-oil/oil-motion，MIT | 连续镜头、AI 视频素材、序列帧、网页运行时接入 | 不用于独立成片剪辑或纯 CSS 微交互 |
| oil-html | oil-oil/oil-html，MIT | 用户点名的单页滚动 HTML 分享文档 | 只在用户点名 oil-html 时触发；不是通用网页 |

`design-reference-library` 是内置参考检索副本，不单独安装；`image-gen` 是内置生图桥接。

## 默认支持层

这些技能按实际问题选用，已有结论直接沿用。缺失时按下表降级。

| 技能 | 来源与许可 | 挂在哪一步 | 边界 |
| --- | --- | --- | --- |
| vibehub | oil-oil/vibe-hub-skill，MIT | 步骤 1 任务与分档 | 把模糊描述转成准确术语；表达已经准确时不硬加教学 |
| oil-art-landing | Oil UI Pro 配套，Proprietary，v0.35.3 | 步骤 4–5 艺术品牌官网/多屏落地页 | 只做视觉稿；代码落地交 oil-ui-pro / oil-frontend |
| wf-agent-team | hayou2002/wf-agent-team，MIT，v0.1.4 | 步骤 4–5 复杂设计的探索、切片与评审 | 简单任务、同文件强耦合、方向未定不扩队 |

## 按需增强

作者故事缺材料时查 `oil-write`。界面审美有争议时查 `tastemaker` 的对应条目，复用同一组截图。探索艺术方向时按[艺术指导](art-direction.md#找到画面)查内置参考。

[原仓库](https://github.com/Leonxlnx/taste-skill) 的 `skills/taste-skill` 固定在 `bada7b70eb0c0f0d59ebfeac5c3022d54646b0eb`。保留全部素材、[项目许可](../assets/design-taste-frontend/LICENSE)、字体许可及署名记录。入口统一改名 `ENTRY.md`，同步调整 Markdown 引用。原文中的命令、安装说明和钩子仅供阅读，不自动执行。复用照片、字体或第三方示例前，核对对应许可和署名要求。

没有安装时按对应 SOP 的降级路径走，不假装可用。

| 技能 | 来源与许可 | 什么时候装 | 未安装时 |
| --- | --- | --- | --- |
| oil-showcase | oil-oil/oil-showcase，MIT，v0.3.0 | 产品截图展示卡、功能拆解图、Bento 总览 | 用 oil-slide 单页输出或固定视口截图 + 手写卡片 |
| handraw-style | yang0/handraw-style，MIT + 署名，v1.9.15 | 需要 373 画风/188 图型/36 色的图片选择库 | 用 image-gen + 生图策略；需要统一漫画语言时用 oil-visual |
| oil-cover | oil-oil/oil-cover，MIT | B站/小红书 AI 工具视频封面、三画幅缩略图 | 用 image-gen + 生图策略 做普通封面 |
| bulkgen | oil-oil/bulkgen-skill，MIT | 单主题批量图、宫格变体、参考图编辑、HTML 预览 | 用 image-gen 逐张生成 + 本地拼总览 |
| clone-website | JCodesMore/ai-website-cloner-template，MIT | 有授权的参考站结构/视觉复刻 | 截图 + 计算样式分析 + 手写实现；无授权只做结构分析 |
| ux-review | Trystan-SA/product-engineer-skills，MIT | 实现后的 loading/empty/error、可访问性、设计系统漂移审查 | 用 quality.md + acceptance.md 的 UI 检查；该技能插件级安装未验证 |
| Tinte | Railly/tinte，MIT | 从参考站提取设计身份/Token | 未读到 SKILL.md，暂不作为正式依赖；先做一次真实对比 |
| data-visualization | 外部数据图参考 | 纯数据图需要额外图表语法/交互 | 用 diagram-design 或手写 SVG/HTML |
| frontend-design | 外部方向参考 | 需要额外字体、配色与首屏取舍输入 | 用 oil-ui-pro 的方向探索；不装第二套主规则 |
| review-animations | 外部动效审查 | 需要对界面动效做独立逐帧审查 | 人工逐帧/录屏复核，或写“动效未验证” |
| web-design-guidelines | 外部网页规范参考 | 需要额外网页可用性/结构检查 | 用 quality.md 与 ui-product.md 的验收卡 |
| project-map | 外部项目状态卡模板 | 明确要做项目状态导览/路线图页面 | 用现有项目数据 + 手写卡片 |
## 已提炼

| 来源 | 提炼到 | 取了什么 | 没取什么 |
| --- | --- | --- | --- |
| Hallmark（Nutlope/hallmark，MIT） | [quality.md](quality.md) 的底线与方向 | 14 条 Floor、镜像测试、材料三栏、1280×800 首屏 | 50 套主题、英文文案、sloplint 流程 |
| Jakub's Skills（jakubkrehel/skills，MIT） | [quality.md](quality.md) 的细节补遗 | 动效时长与弹簧、hover 门控、overscroll、图标描边、tabular-nums、图片描边 | 17 个子技能、排版与配色全文 |
| Oil Book · AI 界面设计 | [quality.md](quality.md)、[habits.md](habits.md) | 2～3 个差异方向、不要修补平庸首稿、AI slop 信号 | 文章原文与作者模板 |
| Oil Book · 透明背景素材 | [quality.md](quality.md)、[image-design.md](image-design.md) | 真 Alpha、cutout 备用路径、不要棋盘格伪造 | 具体模型参数与示例文件 |
| Oil Book · AI 生图指南 | [habits.md](habits.md)、[image-design.md](image-design.md) | 生图适合探索/透明素材/批量图标；不能冒充最终 UI | 具体提示词模板 |
| Oil Slide · 提示词编译与生图纪律（MIT） | [image-prompt.md](image-prompt.md) | 生图策略、风格 DNA、母图派生、逐字文字、设计基线 | 具体脚本、积分与品牌模板 |

## Oil Book 参考

仅查当前难点，不要求有本地会员库。个人素材和会员正文不打包。参考图只借指定特征，用户本次明确的取舍优先于历史偏好。

| 文章 | 用在哪 | 关键结论 |
| --- | --- | --- |
| [AI 界面设计](https://book.oiloil.org/articles/ai-ui-design) | 设计稿还原 | 分开可交互组件与独立图像，按实际尺寸复核 |
| [艺术落地页](https://book.oiloil.org/blog/oil-art-landing) | 画面主导的品牌页 | 先验证构图，再拆前景、文字与背景，复查窄屏遮挡 |
| [Oil Slide](https://book.oiloil.org/blog/oil-slide-design) | 视觉演示 | 先确定代表页，再验证编辑能力 |
| [采访式写作](https://book.oiloil.org/blog/oil-write-guide) | 作者经验 | 先找原话和实例，再定叙事线 |
| [Recraft 实战](https://book.oiloil.org/articles/recraft-prompt-engineering-guide) | 精确生图 | 只明确影响成品的构图、字形和材质约束 |
| [透明背景素材](https://book.oiloil.org/articles/transparent-image-assets-cookbook) | 图片、图标、透明素材验收 | 透明底必须是真 Alpha；模型不支持原生透明时走 cutout；棋盘格/纯色/阴影不算透明 |
| [AI 生图指南](https://book.oiloil.org/articles/ai-image-generation-guide) | 图片方向与批量 | 生图适合视觉探索、透明装饰素材、批量图标；不能拿生成图冒充最终 UI 验收 |
| [子 Agent 工作流](https://book.oiloil.org/articles/subagent-workflow) | 复杂设计协作 | 子 Agent 适合独立调研、截图评审和一条切片；任务包要有目标、范围、验收和返回格式 |
| [不要什么都做成多 Agent](https://book.oiloil.org/articles/dont-build-multi-agents) | 协作边界 | 同文件强耦合、方向未定、严格串行时不扩队；主 Agent 保留契约和最终验收 |
| [复杂项目 AI 效率](https://book.oiloil.org/articles/complex-project-ai-efficiency) | 切片与并行 | 先切片、再并行；共享规范只有一个写入负责人 |

## 评估后不采用

| 资源 | 原因 |
| --- | --- |
| UI UX Pro Max | 规则库是真实的 CSV（styles/colors/typography/charts/ux-guidelines），但与 oil-ui-pro 职责重叠；需要垂直行业配色或字体时按“取样”查单个表，不装成第二套主规则 |
| Taste Skill | 9 条 House rules 质量高，但绑定 award-site（shader 只给 tech、hover 抬升 2px），与 oil-art-landing 的视觉系统冲突 |
| Scroll World | 依赖 Monid/Higgsfield 付费生成（1080p 一条链约 $27），只在用户明确要 3D 飞行且接受成本时按链接使用 |
| Frontend Slides | 16:9 HTML 预设与 oil-ppt 重叠；中文和正式 PPTX 交付仍走 oil-ppt，只在英文 bold keynote 时取样 |
| Archify | 128MB、346 个模块；交互式架构图与 diagram-design、project-map 部分重叠，体量不划算 |
| Google Stitch Skills | 需要 Stitch MCP 与 API Key，本机未配置，未验证 |
| oil-media-skills | 媒体创作 Skill 集合（slide/cover/visual/video/subtitle/publish），职责过宽；不作为一个依赖接入，按需使用其中的单个 Skill |
| oil-ui | MIT 开源 UI 设计 Skill，与已安装的 oil-ui-pro 高度重叠；保留 Pro，不装第二套 UI 主规则 |
| banana-slides / guizang-ppt-skill | 大型演示应用或 AGPL/许可不明的 Skill，与 oil-slide/oil-ppt 重叠；不接 |

## 模板怎么找

不复制模板目录；每个技能自己的索引才是最新版本。先看索引，再打开一个具体文件，不整目录通读。

| 需要 | 去哪里选 |
| --- | --- |
| 图表类型 | diagram-design 的 `SKILL.md` §3 visual-type guide，再读对应 `references/type-*.md`；示例在 `assets/example-*.html` |
| 项目状态卡 | 可选 project-map 的 `recipes/` 与 `templates/`；未安装时手写，不阻塞主流程 |
| 视觉型演示/多画幅卡片 | oil-slide 的 `references/prompt-compiler.md`、`assets/`；先定 `style_dna` 和画幅，再看模板 |
| 轻量 HTML 演示 | oil-ppt 的 `assets/starters`、`assets/starter` 与 `references/components.md` |
| 产品展示卡 | oil-showcase 的 8 种版式与 `assets/` 主题；只用真实截图 |
| 界面方向与组件 | oil-ui-pro 的 `references/` 按任务选，先看 design-direction、existing-project、visual-polish |
| 英文演示风格 | frontend-slides 的 `STYLE_PRESETS.md` 与 `bold-template-pack/`，只取样一个预设 |
| 插画与解释图 | oil-visual 的 `examples/` 对照风格，不在工作流里复制图片 |
| 画风、图型、配色 | 已安装 handraw-style 时，用它的 `gallery/index.html`、`gallery/layouts.html`、`gallery/colors.html` 先选编号，再读 `references/styles.json`、`layouts.json`、`colors.json` 的单条；未安装时用 `image-gen` + 生图策略，需要统一漫画语言时用 `oil-visual` |

## 冲突对与配额

| 不能同时当主规则 | 处理 |
| --- | --- |
| Hallmark 主题 vs 项目 token | 项目 token 优先；Hallmark 只取底线 |
| Taste House rules vs oil-art-landing | 不混用；只有 award-site 方向才考虑 Taste |
| Scroll World vs 性能/成本预算 | 用户明确批准后才用，并写清加载与费用 |
| diagram-design 默认皮肤 vs 品牌 | 先过 style guide gate，再画第一张图 |
| Frontend Slides vs oil-ppt | 中文、正式交付用 oil-ppt；英文风格页才取样 |
| UI UX Pro Max vs oil-ui-pro | 只做查询，不成为第二套主规则 |
| oil-slide vs oil-ppt vs oil-showcase | 视觉型/多画幅/旧 PPT 翻新走 oil-slide；轻量 HTML/已有 oil-ppt 项目走 oil-ppt；产品截图展示卡走 oil-showcase；同一任务只选一条 |
| image-gen vs oil-visual vs handraw-style | image-gen 负责执行；oil-visual 负责漫画墨线/透明素材；handraw-style 负责图型/画风库（已安装时）；三者不互相冒充 |
| handraw-style vs draw-ui / diagram-design | 图片提示词与图型库归 handraw-style（已安装时）；界面设计稿归 draw-ui、图表归 diagram-design，同一任务只选一条 |

每个任务最多：1 个方向来源 + 1 个结构/模板来源 + 1 个动效来源。超出就说明为什么必须加，并记进设计契约。

## AI 先检索具体问题

```bash
py -3 <design-reference-library>/scripts/search_references.py "数据表格 筛选 批量操作" --json
py -3 <design-reference-library>/scripts/search_references.py "抽屉和弹窗怎么选" --json
```

优先返回具体设计模式、选择规则、验收点和官方示例；未命中时才返回候选来源。默认用 `--json`，只向用户呈现最相关的 1–2 条及选择理由，不转发目录或整份 JSON。

## 参考顺序

1. 真实项目、现有设计体系、源码、数据与组件。
2. 官方源码、官方示例和版本对应文档；技术文档可按需使用 Context7。
3. 已核实的本地适配器与参考条目。
4. Oil Book 的实战经验与原始资料导航。
5. 其他公开组件库、设计网站与本地 Oil 资源。
6. 无法取得源码时的截图与视觉推断，必须标明只是推断。

可下载源码只读分析，不自动执行第三方脚本。搜索入口与证据质量分开：优先定位官方原页，二手文章只作线索。

## 组件与图标底座

项目已有体系优先；没有时按任务选，不因引入组件库重做整套。

- 通用 Web：Tailwind CSS + shadcn/ui 起步；复杂表单和后台可评估 HeroUI、Mantine。
- 图标：Lucide、Phosphor、Tabler；同一表面只一套，不混线性和面性。
- AI 对话界面：Beautiful UI、shadcn/ui AI Elements、prompt-kit、assistant-ui，按项目技术栈选一个。
- 选定后写进设计契约和 `DESIGN.md`，后续页面只复用，不每页换一套。

## 灵感库（仅链接）

| 站点 | 用在哪 | 边界 |
| --- | --- | --- |
| Fontshare | 设计契约的字体选择 | 免费商用，但以单款字体许可为准；不整库下载 |
| 60fps.design | 方向样板与动效参考 | 只看行为与节奏，不下载视频或代码 |
| cta.gallery | 设计契约的 CTA、定价、注册区 | 参考结构，不复制文案与品牌 |
| footer.design | 设计契约的页脚 | 同上 |
| motionsites.ai | 方向样板的 3D 电影感落地页 | 付费提示词，不缓存、不转售 |
| studio.motionsites.ai | 品牌化 3D | 付费工具，仅链接 |

## 从 URL 逆向参考

只提取结构：栅格、层级、间距、组件状态和交互节奏。详细步骤见 [参考站 SOP](sops/clone-website.md)。

1. 用户必须对参考站有使用权或明确授权；不确定时只做文字与结构分析。
2. 不下载或复用品牌标识、专有插画、字体文件和原文案；成品不得让读者误认成原站。
3. 记录参考 URL、采集日期和提取项；像素级复刻需求单独确认授权后再做。

## 预览与许可

1. 优先官方已有预览并记录来源与许可。
2. 公开演示或本地页面可用确定性浏览器脚本截图。
3. 有源码无预览时，只有确实必要才在隔离环境运行。
4. 需要登录、付费、授权不明或接入成本过高的来源，及时止损，只保留链接。
5. 无可靠预览时只保留文字参考，不用 AI 伪造界面截图。

参考结构、决策依据可以学习；不复制品牌、专有素材或整页设计。

## 参考库维护

只有用户明确要求扩充或修正参考库时才进行，不在普通设计任务中顺手抓网站。

- 先读候选仓库的 `SKILL.md` 与目录树，再决定是否下载；只下载要安装或提炼的，避免整库镜像。
- 优先官方 Skill、MCP、CLI、API、registry，再考虑成熟社区工具；不默认自写爬虫。
- 新来源先确认任务分类、调用契约、费用、许可与止损条件，再决定是否接入。
- 榜单、星标只记录采集日期与口径；先读内容质量、许可证和依赖，不因热度直接接入。
- 安装或提炼的来源记录 commit；升级单独开任务，不顺手更新。
- 新增或替换来源只改这份索引与 `sources.json`，不重写 `wf-design` 主流程。

## 视频经验

视频是按需参考，不是必经步骤。记录 UP 主、标题、BV 号、原始链接、与当前任务的关系、字幕来源、获取日期和是否完整阅读。

```bash
py -3 <wf-design>/tools/bilibili-skill/bili.py search "Vibe Coding" --uploader-mid 13030183 --json
py -3 <wf-design>/tools/bilibili-skill/bili.py subtitles "BV19DySz4EQF" --json
```

使用本工作流的 `tools/bilibili-skill/bili.py`，不是另建设计 Skill。人工字幕优先，AI 字幕明确标注；没有可靠字幕时保留链接与缺失原因，不根据标题补写观点。Cookie 仅从 Windows 凭据管理器读取，不写入工作流、仓库、日志或交接材料。






