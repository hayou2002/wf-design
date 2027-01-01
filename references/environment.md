# wf-design 环境清单

> 由 wf-maker 生成，请勿手改；要改就改 `sources.json` 后重跑 `wf.py env`。

更新时间：2026-12-29

## 开工前自检

第一次用，先跑一次全量探测；以后不用每次扫，真正用到时再按需补：

- 首次使用：`py -3 scripts/check_deps.py --bootstrap`；缺的会提醒，确认后安装（要直接自动装加 `--yes`）。
- 后续使用：不主动全量检查；某个步骤真正用到某依赖却发现没有时，跑 `py -3 scripts/check_deps.py --need 依赖名`。
- 只有 wf-maker 时，把上面的 `check_deps.py` 换成 `wf.py deps <工作流>`。
- 分享给其他人前跑一次 `deps --portable`，确保没有「来源缺失」。
- 依赖级别：`core` 缺失阻塞完整工作流，`conditional` 只在命中路径时阻塞，`optional` 允许降级，`host` 由宿主配置，`private` 不进入公共包。
- 状态要分开确认：已安装、已配置、已验证。文件存在或来源已登记，都不等于真实能力已经就绪。

## 技能依赖

| 技能 | 级别 | 版本 | 关系 | 来源 | 安装方式 | 用途 |
| --- | --- | --- | --- | --- | --- | --- |
| design-reference-library | optional | — | 内置 | 内置副本 | 随工作流内置（vendor/design-reference-library） | 事实与参考：优先现成官方接口；四个本地适配器已验收，在线库按需读取选中条目，未核实来源只留链接 |
| design-taste-frontend | optional | bada7b70eb0c / 上游 8c8be5a24a8a (2026-12-29) | 内置 | 内置副本 | 随工作流内置（assets/design-taste-frontend） | 仅在艺术方向、版式或质感未定时检索。保留许可与署名，入口改名 ENTRY.md，不运行钩子。 |
| diagram-design | optional | 2.6 / 上游 4c75ac50e770 (2026-12-26) | 引用 | GitHub cathrynlavery/diagram-design › skills/diagram-design | npx --yes skills add cathrynlavery/diagram-design --skill diagram-design | 图表 SOP：架构图、流程图、时序、ER、桑基等 54 类 HTML/SVG 图表 |
| domain-modeling | optional | 6634aff3416b6cd9cc6ac825ab68349096ff35eb / 上游 9ea1c1c10c8c (2026-12-29) | 引用 | GitHub mattpocock/skills › skills/engineering/domain-modeling | npx --yes skills add mattpocock/skills --skill domain-modeling | 业务概念与项目规则 |
| draw-ui | optional | 0bfd1fd195e7 / 上游 0bfd1fd195e7 (2026-12-26) | 引用 | GitHub oil-oil/draw-ui | npx --yes skills add oil-oil/draw-ui | 界面 SOP：成图设计稿（App、后台、游戏界面、完整落地页）与按设计稿/截图还原 HTML·CSS·小程序 |
| image-gen | optional | — | 内置 | 内置副本 | 随工作流内置（vendor/image-gen） | 图片 SOP：图片与视觉素材的本机生图/改图通道 |
| leibox | optional | — | 引用 | https://leibox.pantoria.cn | 打开 https://leibox.pantoria.cn 按说明安装 | 组件交互候选与框架源码 |
| lsf-chinese-english-font-pairing | optional | — | 引用 | GitHub leishifu666/lsf-chinese-english-font-pairing › lsf-chinese-english-font-pairing | npx --yes skills add leishifu666/lsf-chinese-english-font-pairing --skill lsf-chinese-english-font-pairing | 查找并直接复用原作记录的中英文字体组合，用于海报、品牌、包装和双语设计选字 |
| lsf-clock-editorial-poster | optional | — / 本机 1.0.0 | 引用 | GitHub leishifu666/lsf-clock-editorial-poster | npx --yes skills add leishifu666/lsf-clock-editorial-poster | 分析用户上传的照片，精选真实照片与物件，并生成以绝对正圆无指针时钟为版式坐标系的高级生活方式 Editorial 海报 |
| lsf-image-to-layered-psd | optional | — | 引用 | GitHub leishifu666/lsf-image-to-layered-psd | npx --yes skills add leishifu666/lsf-image-to-layered-psd | 将图片重建为可编辑的 Photoshop 分层 PSD，交付独立透明 PNG、完整背景和预览 |
| lsf-logo-geometry-system | optional | — / 本机 1.6 | 引用 | GitHub leishifu666/lsf-logo-geometry-system › skills/lsf-logo-geometry-system | npx --yes skills add leishifu666/lsf-logo-geometry-system --skill lsf-logo-geometry-system | LSF｜生成 Logo 探索板供选择，按描述设计，或将上传 Logo/草图规整为可编辑 SVG 与同源构造图；每次改稿检查识别结构、原图差异、相切与实际渲染 |
| lsf-oil-cover | optional | — | 引用 | GitHub leishifu666/lsf-oil-cover | npx --yes skills add leishifu666/lsf-oil-cover | 制作或修改视频封面、文章封面、连续社交卡片及海报合集 |
| lsf-relight | optional | — | 引用 | GitHub leishifu666/lsf-relight | npx --yes skills add leishifu666/lsf-relight | LSF 2.5D 实时重打光工坊总控入口与命令一：根据场景想法编写适配 2.5D 重打光的中文生图提示词，并调用原生生图工具生成低溢光、高层次的可控底图；若用户已带图进入制作流程，自动衔接命令二 lsf-relight-build 提取四通道贴图并搭建带调节面板的 WebGL 交互网页 |
| lsf-relight-build | optional | — | 引用 | GitHub leishifu666/lsf-relight › skills/lsf-relight-build | npx --yes skills add leishifu666/lsf-relight --skill lsf-relight-build | LSF 2.5D 实时重打光工坊命令二：基于指定底图并行提取法线、深度、金属度与粗糙度四张 PBR 贴图，核对对齐与极性后，构建配备完整中文调节面板（含 2.5D 轻微视差、屏幕空间光线步进阴影与通道对比视图）的 WebGL 实时交互网页并启动服务实测验收 |
| lsf-rough-flat-illustration | optional | — | 引用 | GitHub leishifu666/lsf-rough-flat-illustration | npx --yes skills add leishifu666/lsf-rough-flat-illustration | 将上传图片的主体重绘为粗笔露白、平面色块、白底的稚拙时装速写插画 |
| lsf-trend-merch-poster | optional | — | 引用 | GitHub leishifu666/lsf-trend-merch-poster | npx --yes skills add leishifu666/lsf-trend-merch-poster | 将用户图片转译为七种实体造物模态的杂志视觉 |
| lsf-website-design | optional | — / 本机 38 | 引用 | GitHub leishifu666/lsf-website-design | npx --yes skills add leishifu666/lsf-website-design | 网站设计总入口，按交付物自动分流基础版九种模式（A/B/C/D/F/G/H/I/J） |
| lsf-wechat-editorial-layout | optional | — | 引用 | GitHub leishifu666/lsf-wechat-editorial-layout | npx --yes skills add leishifu666/lsf-wechat-editorial-layout | 按细字和大留白风格排版微信公众号图文 |
| oil-art-landing | optional | 0.35.3 / 上游 0.38.0 (2026-12-26) | 引用 | https://ui.oiloil.org | npx github:oil-oil/oil-cli install oil-ui-pro | 艺术感品牌官网与多屏落地页视觉稿，定稿后按需交接实现 |
| oil-cover | optional | — | 引用 | GitHub leishifu666/oil-cover | npx --yes skills add leishifu666/oil-cover | 明确点名才用视频证据封面 |
| oil-frontend | optional | 5dfe51eacc47 / 上游 5dfe51eacc47 (2026-12-26) | 引用 | GitHub oil-oil/oil-frontend | npx --yes skills add oil-oil/oil-frontend | 界面 SOP：把已确认方向落成前端代码——组件与归属、Token/样式工程、数据流与异步竞态、弹层定位、动效性能、最小测试门禁 |
| oil-html | optional | fc48517cc3f0 / 上游 fc48517cc3f0 (2026-12-26) | 引用 | GitHub oil-oil/oil-html | npx --yes skills add oil-oil/oil-html | HTML 分享 SOP：用户点名 oil-html 风格时制作单页滚动分享文档 |
| oil-icon | optional | 2ff69465613e / 上游 2ff69465613e (2026-12-26) | 引用 | GitHub oil-oil/oil-icon | npx --yes skills add oil-oil/oil-icon | 图标 SOP：成套图标的样板、完整制作与一致性检查 |
| oil-motion | optional | e89f2344c6f5 / 上游 e89f2344c6f5 (2026-12-26) | 引用 | GitHub oil-oil/oil-motion | npx --yes skills add oil-oil/oil-motion | 动效 SOP：连续镜头与视频素材，以及素材的网页交互接入；不用于独立成片剪辑 |
| oil-motion-effect | optional | 0.35.3 / 上游 5c8578209764 (2026-12-26) | 引用 | GitHub oil-oil/oil-ui | npx skills add oil-oil/oil-ui --full-depth --skill oil-motion-effect | 动效 SOP：界面微交互、弹层/页面转场、状态切换、滚动编排与逐帧手感检查；与 oil-motion 的连续镜头/视频素材分工 |
| oil-ppt | optional | ef12eaf69a8b / 查询失败 (2026-12-29) | 引用 | GitHub oil-oil/oil-ppt › oil-ppt | 原仓库于 2026-12-19 返回 404。优先复用已装副本，缺失时用 oil-slide 处理兼容任务 | 演示 SOP：轻量 16:9 HTML 演示、已有 oil-ppt 项目与按需 PPTX；与 oil-slide 的视觉型/多画幅路径分工 |
| oil-showcase | optional | — / 本机 0.3.0 | 引用 | GitHub oil-oil/oil-showcase | npx --yes skills add oil-oil/oil-showcase | 真实产品截图的展示卡、拆解图与多屏对照，不接管产品界面设计 |
| oil-slide | optional | 0.10.0 / 上游 c0ad276ab6d8 (2026-12-26) | 引用 | GitHub oil-oil/oil-slide | npx --yes skills add oil-oil/oil-slide | 演示 SOP：视觉型演示、发布会、旧 PPT 翻新、3:4/9:16/1:1 图文卡片与按需原生 PPTX；与 oil-ppt 的轻量 HTML 路径分工 |
| oil-tone | optional | d40d7eaffcf6 / 上游 d40d7eaffcf6 (2026-12-26) | 引用 | GitHub oil-oil/oil-tone › skills/oil-tone | npx --yes skills add oil-oil/oil-tone --skill oil-tone | 需要文案创作或改写时参与构思与图文验收，保持事实和语气一致 |
| oil-ui-pro | optional | 0.36.0 / 上游 0.38.0 (2026-12-26) | 引用 | https://ui.oiloil.org | npx github:oil-oil/oil-cli install oil-ui-pro | 界面产品 SOP：设计契约、视觉方向与关键样板的主责技能 |
| oil-ux | optional | 0.36.0 / 上游 0.38.0 (2026-12-26) | 引用 | https://ui.oiloil.org | npx github:oil-oil/oil-cli install oil-ux | 操作路径未定、误触或恢复困难时梳理交互与流程——什么算办成、最少的决定、确认放在后果之前、中断后接着办；流程方案是设计契约的输入，界面按需交接 |
| oil-visual | optional | 2ddf6aa5b902 / 上游 2ddf6aa5b902 (2026-12-26) | 引用 | GitHub oil-oil/oil-visual | npx --yes skills add oil-oil/oil-visual | 图片 SOP：统一漫画墨线解释图与透明角色/物件素材；不是通用生图器；与 image-gen 的生图策略 分工 |
| oil-write | optional | 0.1.0 / 上游 dab563eff367 (2026-12-26) | 引用 | GitHub oil-oil/oil-write › skills/oil-write | npx --yes skills add oil-oil/oil-write --skill oil-write | 仅在作者故事缺少具体材料时采访 |
| pathfinder | optional | 14da9de11aa55bf9411c5a56f6df053f7a9622a9 / 上游 14da9de11aa5 (2026-12-29) | 引用 | GitHub liliMozi/pathfinder | npx --yes skills add liliMozi/pathfinder | 陌生专业领域的判断与反例 |
| reframe | optional | 37a77f767cd0a409a746e00bff005f6a9166d218 / 上游 9e278fe4d4ec (2026-12-29) | 引用 | GitHub cursor/plugins › pstack/skills/reframe | npx --yes skills add cursor/plugins --skill reframe | 重新审视做法与目标 |
| tastemaker | optional | e39f724b0596 / 上游 06ae016a99d4 (2026-12-26) | 引用 | GitHub Thecsiz/tastemaker › skills/tastemaker | npx --yes skills add Thecsiz/tastemaker --skill tastemaker | 界面审美分歧时按需查本地条目 |
| vibehub | optional | 260e74549ab2d0415d727a2668de61bf730530ae / 上游 260e74549ab2 (2026-12-29) | 引用 | GitHub oil-oil/vibe-hub-skill › skills/vibehub | npx --yes skills add oil-oil/vibe-hub-skill --skill vibehub | 专业术语及 UX 用户表达 |
| wf-agent-team | optional | 0.0.3 / 本机 0.0.11 / 上游 d935ad56123b (2026-12-29) | 引用 | GitHub hayou2002/wf-agent-team | npx --yes skills add hayou2002/wf-agent-team | 仅复杂分工。按本机 0.0.3 核对，登记、清单和 playbook 与上游有差异 |

## 自定义配置

第一次用到下面这些技能或工作流时,先问用户一次,再把结果记到对应位置;不改技能文件,不记密钥值。

- 暂无登记。需要用户本人配置时,用 `wf.py config <工作流> --needs "要定什么" --where "记在哪"`(工作流级)或 `wf.py link ... --config ...`(技能级)登记。

## 凭据与配置

本清单不记录任何密钥值。需要你自行准备的项目：

- 暂无登记；如果用到了需要密钥的步骤，用 `wf.py link <工作流> <技能> --credentials "需要什么、放在哪"` 补上。

## 内置副本

- `vendor/design-reference-library`（入口 ENTRY.md）：排除 0 个凭据文件，改写 0 处本机绝对路径
- `assets/design-taste-frontend`（入口 ENTRY.md）：排除 0 个凭据文件，改写 0 处本机绝对路径
- `vendor/image-gen`（入口 ENTRY.md）：排除 0 个凭据文件，改写 2 处本机绝对路径

## 恢复步骤

1. 先跑自检：`py -3 scripts/check_deps.py`（若存在）或 `wf.py deps <工作流>`。
2. 缺的按上表安装；可自动补装的用 `wf.py deps <工作流> --fix`，逐项确认后执行。
3. 用 `wf.py check <工作流>` 核对每个技能的版本是否和登记时一致。
4. 按「自定义配置」逐项确认；待配置的先问用户，不要替用户选。
5. 凭据按「凭据与配置」一节自行准备，不要写进本目录。
