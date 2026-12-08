# 参考资源索引

只在阶段 2 确实需要外部参考时读取。按真实任务选来源，不全量浏览；参考检索不是每个设计任务的必经步骤。

## 四种处置

| 处置 | 含义 | 约束 |
| --- | --- | --- |
| 安装 | 技能在本机，可被触发，由 `sources.json` 登记哈希 | 有明确的单一职责，不与 oil-* 抢同一件事 |
| 提炼 | 只把规则或数值写进本工作流，原仓库作溯源 | 不复制主题包、模板和整段文案 |
| 取样 | 不常驻；需要时读上游的单个文件或条目 | 一次最多取样 2 个，不整库下载 |
| 仅链接 | 付费、受限、未验证或体量过大 | 只记入口、条件和许可，不假装可用 |

先本地 oil-*，再外部；同一职责只留一个主用。选路结果写进设计简报。

## 已安装

| 技能 | 来源与许可 | 用在哪 | 边界 |
| --- | --- | --- | --- |
| diagram-design | cathrynlavery/diagram-design，MIT，commit `8a6398c` | 阶段 3–5：架构图、流程图、时序、ER、桑基、甘特等 54 类 HTML/SVG 图表 | 新项目首次使用要过 style guide gate；Windows 用 `py -3` 跑 `scripts/self_check.py` |
| handraw-style | yang0/handraw-style，MIT + 署名要求，v1.9.15 | 阶段 3–6：封面、按篇配图、海报、社媒卡、信息图、IP、电商图与人像摄影的图型、画风、配色与出图 | 373 画风 / 188 图型 / 36 色，整库不 vendor；每任务 1 图型 + 1 画风 + 1–3 色，先选编号再读单条 |
| clone-website | JCodesMore/ai-website-cloner-template，MIT，commit `14085f8` | 阶段 2：有授权的参考站拆解与本地重建 | 只装方法，不装 Next.js 模板工程；不复制品牌素材、文案和整站代码 |

## 已提炼

| 来源 | 提炼到 | 取了什么 | 没取什么 |
| --- | --- | --- | --- |
| Hallmark（Nutlope/hallmark，MIT） | [quality.md](quality.md) 的底线与方向 | 14 条 Floor、镜像测试、材料三栏、1280×800 首屏 | 50 套主题、英文文案、sloplint 流程 |
| Jakub's Skills（jakubkrehel/skills，MIT） | [quality.md](quality.md) 的细节补遗 | 动效时长与弹簧、hover 门控、overscroll、图标描边、tabular-nums、图片描边 | 17 个子技能、排版与配色全文 |

## 评估后不采用

| 资源 | 原因 |
| --- | --- |
| UI UX Pro Max | 规则库是真实的 CSV（styles/colors/typography/charts/ux-guidelines），但与 oil-ui-pro 职责重叠；需要垂直行业配色或字体时按“取样”查单个表，不装成第二套主规则 |
| Taste Skill | 9 条 House rules 质量高，但绑定 award-site（shader 只给 tech、hover 抬升 2px），与 oil-art-landing 的视觉系统冲突 |
| Scroll World | 依赖 Monid/Higgsfield 付费生成（1080p 一条链约 $27），只在用户明确要 3D 飞行且接受成本时按链接使用 |
| Frontend Slides | 16:9 HTML 预设与 oil-ppt 重叠；中文和正式 PPTX 交付仍走 oil-ppt，只在英文 bold keynote 时取样 |
| Archify | 128MB、346 个模块；交互式架构图与 diagram-design、project-map 部分重叠，体量不划算 |
| Google Stitch Skills | 需要 Stitch MCP 与 API Key，本机未配置，未验证 |

## 模板怎么找

不复制模板目录；每个技能自己的索引才是最新版本。先看索引，再打开一个具体文件，不整目录通读。

| 需要 | 去哪里选 |
| --- | --- |
| 图表类型 | diagram-design 的 `SKILL.md` §3 visual-type guide，再读对应 `references/type-*.md`；示例在 `assets/example-*.html` |
| 项目状态卡 | project-map 的 `recipes/` 选配方，再用 `templates/` 对应 HTML |
| 演示页 | oil-ppt 的 `assets/starters`、`assets/starter` 与 `references/components.md` |
| 界面方向与组件 | oil-ui-pro 的 `references/` 按任务选，先看 design-direction、existing-project、visual-polish |
| 英文演示风格 | frontend-slides 的 `STYLE_PRESETS.md` 与 `bold-template-pack/`，只取样一个预设 |
| 插画与解释图 | oil-visual 的 `examples/` 对照风格，不在工作流里复制图片 |
| 画风、图型、配色 | handraw-style 的 `gallery/index.html`、`gallery/layouts.html`、`gallery/colors.html` 先选编号，再读 `references/styles.json`、`layouts.json`、`colors.json` 的单条 |

## 冲突对与配额

| 不能同时当主规则 | 处理 |
| --- | --- |
| Hallmark 主题 vs 项目 token | 项目 token 优先；Hallmark 只取底线 |
| Taste House rules vs oil-art-landing | 不混用；只有 award-site 方向才考虑 Taste |
| Scroll World vs 性能/成本预算 | 用户明确批准后才用，并写清加载与费用 |
| diagram-design 默认皮肤 vs 品牌 | 先过 style guide gate，再画第一张图 |
| Frontend Slides vs oil-ppt | 中文、正式交付用 oil-ppt；英文风格页才取样 |
| UI UX Pro Max vs oil-ui-pro | 只做查询，不成为第二套主规则 |
| handraw-style vs draw-ui / oil-visual / diagram-design | 图片提示词与出图归 handraw-style；界面设计稿归 draw-ui、解释漫画归 oil-visual、图表归 diagram-design，同一任务只选一条 |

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

## 灵感库（仅链接）

| 站点 | 用在哪 | 边界 |
| --- | --- | --- |
| Fontshare | 阶段 3 字体选择 | 免费商用，但以单款字体许可为准；不整库下载 |
| 60fps.design | 阶段 4、6 微交互参考 | 只看行为与节奏，不下载视频或代码 |
| cta.gallery | 阶段 3 CTA、定价、注册区 | 参考结构，不复制文案与品牌 |
| footer.design | 阶段 3 页脚 | 同上 |
| motionsites.ai | 阶段 4 3D 电影感落地页 | 付费提示词，不缓存、不转售 |
| studio.motionsites.ai | 阶段 4 品牌化 3D | 付费工具，仅链接 |

## 从 URL 逆向参考

只提取结构：栅格、层级、间距、组件状态和交互节奏。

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
