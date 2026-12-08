# wf-design 环境清单

> 由 wf-maker 生成，请勿手改；要改就改 `sources.json` 后重跑 `wf.py env`。

更新时间：2026-12-08

## 开工前自检

第一次用，先跑一次全量探测；以后不用每次扫，真正用到时再按需补：

- 首次使用：`py -3 scripts/check_deps.py --bootstrap`；缺的会提醒，确认后安装（要直接自动装加 `--yes`）。
- 后续使用：不主动全量检查；某个步骤真正用到某依赖却发现没有时，跑 `py -3 scripts/check_deps.py --need 依赖名`。
- 只有 wf-maker 时，把上面的 `check_deps.py` 换成 `wf.py deps <工作流>`。
- 分享给其他人前跑一次 `deps --portable`，确保没有「来源缺失」。

## 技能依赖

| 技能 | 版本 | 关系 | 来源 | 安装方式 | 用途 |
| --- | --- | --- | --- | --- | --- |
| animate | f2a50de0df80 | 引用 | GitHub emilkowalski/skills › skills/animate | npx --yes skills add emilkowalski/skills --skill animate | 阶段 6：界面微交互先判断该不该动，再按项目规范实现；不用于视频 |
| beautify-github-readme | — | 引用 | GitHub oil-oil/beautify-github-readme › skills/beautify-github-readme | npx --yes skills add oil-oil/beautify-github-readme --skill beautify-github-readme | 阶段 6：README 配图、徽章与项目原生 SVG 视觉素材；公开展示投稿必须另行明确授权 |
| bilibili-skill | — | 只写步骤 | GitHub justinzm/bilibili_skill | npx --yes skills add justinzm/bilibili_skill | 阶段 2：按需检索 B 站视频、限定 UP 主并读取有权访问的字幕；只向用户呈现最相关资料 |
| clone-website | 14085f8ba2a1 | 引用 | GitHub JCodesMore/ai-website-cloner-template › .agents/skills/clone-website | npx --yes skills add JCodesMore/ai-website-cloner-template --skill clone-website | 阶段 2：有授权的参考站拆解与本地重建 |
| data-visualization | 93a4bd1e3f6d | 引用 | GitHub anthropics/knowledge-work-plugins › data/skills/data-visualization | npx --yes skills add anthropics/knowledge-work-plugins --skill data-visualization | 阶段 2-5：数据图表选型与制作；与 oil-visual 的解释插画分开 |
| design-reference-library | 0.2.0 | 内置 | 内置副本 | 随工作流内置（vendor/design-reference-library） | 阶段 2：优先现成官方接口；仅四个本地适配器已验收，在线库按需读取选中条目，未核实来源只留链接 |
| diagram-design | 2.6 | 引用 | GitHub cathrynlavery/diagram-design › skills/diagram-design | npx --yes skills add cathrynlavery/diagram-design --skill diagram-design | 阶段 3-5：架构图、流程图、时序、ER、桑基等 54 类 HTML/SVG 图表 |
| draw-ui | — | 引用 | GitHub oil-oil/draw-ui | npx --yes skills add oil-oil/draw-ui | 阶段 4、6：成图设计稿（App、后台、游戏界面、完整落地页）与按设计稿/截图还原 HTML·CSS·小程序 |
| frontend-design | — | 引用 | GitHub anthropics/skills | npx --yes skills add anthropics/skills | 阶段 3-4：避免模板化的视觉方向、字体与首屏取舍（方向输入） |
| handraw-style | 1.9.15 | 引用 | GitHub yang0/handraw-style › . | npx --yes skills add yang0/handraw-style --skill handraw-style | 阶段 3-6：图片交付的图型、画风与主题色选择，以及封面/配图/海报/社媒卡/IP/电商/人像摄影的提示词与出图；命中后读子技能全文，接入口径见 references/image-design.md |
| image-gen | — | 内置 | 内置副本 | 随工作流内置（vendor/image-gen） | 阶段 3-4：图片与视觉素材的本机生图/改图通道 |
| kdocs | — | 只写步骤 | 插件 kdocs | 安装插件 kdocs | 阶段 4-5：在线协作文档制作与交付；由插件提供 |
| oil-art-landing | 0.34.5 | 引用 | https://ui.oiloil.org | npx github:oil-oil/oil-cli install oil-ui-pro | 阶段 2-4：艺术官网参考与首屏视觉样板；确认后交 oil-ui-pro 还原 |
| oil-frontend | — | 引用 | GitHub oil-oil/oil-frontend | npx --yes skills add oil-oil/oil-frontend | 阶段 5-6：把已确认方向落成前端代码——组件与归属、Token/样式工程、数据流与异步竞态、弹层定位、动效性能、最小测试门禁 |
| oil-html | — | 引用 | GitHub oil-oil/oil-html | npx --yes skills add oil-oil/oil-html | 阶段 3-4：用户点名 oil-html 风格时制作 HTML 分享文档 |
| oil-icon | — | 引用 | GitHub oil-oil/oil-icon | npx --yes skills add oil-oil/oil-icon | 阶段 3-5：成套图标的样板、完整制作与一致性检查 |
| oil-motion | e89f2344c6f5 | 引用 | GitHub oil-oil/oil-motion | npx --yes skills add oil-oil/oil-motion | 阶段 3-5：连续镜头与视频素材，以及素材的网页交互接入；不用于独立成片剪辑 |
| oil-ppt | — | 引用 | GitHub oil-oil/oil-ppt › oil-ppt | npx --yes skills add oil-oil/oil-ppt --skill oil-ppt | 阶段 3-4：16:9 HTML 演示的关键页样板与完整制作 |
| oil-showcase | 0.3.0 | 引用 | GitHub oil-oil/oil-showcase › skills/oil-showcase | npx --yes skills add oil-oil/oil-showcase --skill oil-showcase | 阶段 6：用确定性本地脚本截取真实页面或组件，生成展示卡与离线总览 |
| oil-tone | — | 引用 | GitHub oil-oil/oil-tone › skills/oil-tone | npx --yes skills add oil-oil/oil-tone --skill oil-tone | 阶段 1-5：面向读者的内容表达与交付前文案检查 |
| oil-ui-pro | 0.34.9 | 引用 | https://ui.oiloil.org | npx github:oil-oil/oil-cli install oil-ui-pro | 阶段 3-4：设计契约、视觉方向与关键样板的主责技能 |
| oil-visual | — | 引用 | GitHub oil-oil/oil-visual | npx --yes skills add oil-oil/oil-visual | 阶段 3-5：解释图与透明插画的样板、完整制作与视觉检查 |
| project-map | 0.2.0 | 引用 | GitHub hayou2002/project-map | npx --yes skills add hayou2002/project-map | 阶段 5：按需将页面地图和结构化项目状态渲染为可更新的项目导览 |
| review-animations | f2a50de0df80 | 引用 | GitHub emilkowalski/skills › skills/review-animations | npx --yes skills add emilkowalski/skills --skill review-animations | 阶段 7：存在界面动效时显式调用，输出问题、修复建议与通过或阻断结论 |
| vibehub | — | 引用 | GitHub oil-oil/vibe-hub-skill › skills/vibehub | npx --yes skills add oil-oil/vibe-hub-skill --skill vibehub | 阶段 1-2：把模糊需求转成专业、可验收的表达，提供术语解释与 VibeHub 导航 |
| web-design-guidelines | 1.0.0 | 引用 | GitHub oil-oil/agent-skills › skills/web-design-guidelines | npx --yes skills add oil-oil/agent-skills --skill web-design-guidelines | 车道 ① 验收：可读性、可访问性与网页通用规范 |
| wf-agent-team | 0.0.1 | 引用 | GitHub hayou2002/wf-agent-team | npx --yes skills add hayou2002/wf-agent-team | 可选小队：中文阶段沟通、探索与设计分工、单切片执行、审查与长任务交接；每批获准后派遣 |

## 自定义配置

第一次用到下面这些技能或工作流时,先问用户一次,再把结果记到对应位置;不改技能文件,不记密钥值。

- 暂无登记。需要用户本人配置时,用 `wf.py config <工作流> --needs "要定什么" --where "记在哪"`(工作流级)或 `wf.py link ... --config ...`(技能级)登记。

## 凭据与配置

本清单不记录任何密钥值。需要你自行准备的项目：

- bilibili-skill：扫码登录；Cookie 与刷新令牌仅存 Windows 凭据管理器 codex/bilibili-research/session，不写入仓库或日志

## 内置副本

- `vendor/design-reference-library`（入口 ENTRY.md）：排除 0 个凭据文件，改写 0 处本机绝对路径
- `vendor/image-gen`（入口 ENTRY.md）：排除 0 个凭据文件，改写 2 处本机绝对路径

## 恢复步骤

1. 先跑自检：`py -3 scripts/check_deps.py`（若存在）或 `wf.py deps <工作流>`。
2. 缺的按上表安装；可自动补装的用 `wf.py deps <工作流> --fix`，逐项确认后执行。
3. 用 `wf.py check <工作流>` 核对每个技能的版本是否和登记时一致。
4. 按「自定义配置」逐项确认；待配置的先问用户，不要替用户选。
5. 凭据按「凭据与配置」一节自行准备，不要写进本目录。
