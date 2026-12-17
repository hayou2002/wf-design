# 设计工作流 · SOP 索引

SOP 是工作流内置的做法，不是独立技能。`SKILL.md` 与 `playbook.md` 只保留所有设计任务共用的基础六步；场景 SOP 只补“这类产物怎么做深、怎么验收”。先按产物选一条主路径，再读命中的 SOP，不要把整个目录读完。

## 先分流

| 类型 | 典型输入 | 默认产出 | 主路径 | SOP | 状态 |
| --- | --- | --- | --- | --- | --- |
| 官网、落地页、作品集与展示网站 | 访客问题、品牌材料 | 原型或展示站 | 信息架构 → 阅读样板 → 视觉与实现 | [web-design](web-design.md) | 待真实项目验证 |
| 任务型 Web、App、后台与局部组件 | 任务、数据、存量页面 | 能操作的界面 | `oil-ux` → `oil-ui-pro` → `oil-frontend` | [ui-product](ui-product.md) | 已编写，待任务验证 |
| 成图设计稿、按截图/设计稿还原、小程序高保真 | 需求、参考图、截图 | 设计稿与还原基线 | `draw-ui` | [ui-product](ui-product.md) | 已编写，待任务验证 |
| 封面、插画、海报、社媒卡、信息图、IP、电商图、摄影 | 主题、文案、画幅、品牌资产 | 成品图或提示词 | `image-gen` + [生图策略](../image-prompt.md)；统一漫画墨线/透明素材用 `oil-visual` | [image](image.md) | 已编写，待任务验证 |
| 图表、架构图、流程图、时序、ER、桑基、数据图 | 数据、系统关系、读者问题 | 单文件 HTML/SVG/PNG | `diagram-design` | [diagram](diagram.md) | 已编写，待任务验证 |
| 视觉型演示、发布会、旧 PPT 翻新、3:4/9:16/1:1 图文卡片 | 内容、数据、场合、时长 | 可播放演示或组图 | `oil-slide` | [presentation](presentation.md) | 已编写，待任务验证 |
| 轻量 16:9 HTML 演示、已有 oil-ppt 项目 | 内容、页数、交付格式 | 可播放 HTML/PPTX | `oil-ppt` | [presentation](presentation.md) | 已编写，待任务验证 |
| 产品截图展示卡、功能拆解图、Bento 总览 | 真实截图、产品信息、画幅 | 展示卡或离线总览 | `oil-showcase`（按需） | [presentation](presentation.md) | 已编写，待任务验证 |
| 交互动效、连续镜头、AI 视频素材 | 动效目的、分镜、素材、性能预算 | 可运行动效或视频素材 | `oil-motion-effect`（界面）/ `oil-motion`（视频） | [motion](motion.md) | 已编写，待任务验证 |
| 成套功能图标、栏目图标、品牌图标 | 图标清单、尺寸、品牌规范 | SVG + 透明 PNG | `oil-icon` | [icon](icon.md) | 已编写，待任务验证 |
| 用户点名的 HTML 分享文档 | 内容、素材、发布方式 | 单页滚动 HTML | `oil-html` | [html-share](html-share.md) | 已编写，待任务验证 |
| 有授权的参考站复刻、逆向 | URL、授权、范围 | 重建页面 + 结构分析 | `clone-website`（按需安装） | [clone-website](clone-website.md) | 已编写，待任务验证 |

技能分三层。**生产核心**是每个分支的主技能：`oil-tone`、`oil-ui-pro`、`oil-ux`、`oil-frontend`、`draw-ui`、`image-gen`、`oil-visual`、`diagram-design`、`oil-ppt`、`oil-slide`、`oil-icon`、`oil-motion-effect`、`oil-motion`、`oil-html`。界面体验四核心按需使用。`oil-ui-pro` 管视觉，`oil-ux` 管交互，`oil-motion-effect` 管反馈，`oil-tone` 管文案。

**默认支持层**不单独占分支，只在对应步骤挂载：`vibehub` 管术语澄清，`oil-art-landing` 管艺术落地页视觉稿，`wf-agent-team` 管复杂协作。

**按需增强**只在对应产物出现时加载：`oil-showcase`、`handraw-style`、`oil-cover`、`bulkgen`、`clone-website`、`ux-review`。

## 不在本工作流

| 类型 | 去向 |
| --- | --- |
| 知识笔记、普通文档整理、正式 Word/PDF/公文 | `wf-office` |
| 学习材料、教程精加工 | `learning-material-design` / `wf-study` |
| 只改文案、一个颜色或间距 | 直接在项目里改，不启动设计工作流 |
| 完整开发、部署、发布 | 原开发/运维流程；设计工作流只负责设计判断与视觉验收 |

## 通用停点

- 目标不唯一：列出候选，等用户选。
- 方向未定且无代选授权时，在批量制作前确认。
- 要覆盖、删除、移动已有内容：先问。
- 要动真实数据、权限、线上配置、费用或发布：按原业务工作流停点确认。
- 参考站没有授权：只做结构与文字分析，不做像素级复刻。

## 新 SOP 怎么加

1. 复制 [_template.md](_template.md)，文件名用“类型-动作”的英文短横线写法。
2. 八节都要有内容；没有把握的先写“待验证”，不要编步骤。
3. 在索引表加一行，状态先写“已编写，待任务验证”。
4. 用一个真实任务完整跑一遍，记录卡点和回退办法。
5. 跑通后把状态改成“已验证”，写清验证日期、任务和结果；不追加泛泛的过程日志。

新增 SOP 不改 `sources.json`，它属于工作流自有内容；只有引入新的外部技能时，才用 `wf.py link` 或 `wf.py bundle` 登记。

