![wf-design：让一个想法，拥有不同的可能。橘猫把一尾小鱼从草稿画到屏幕外。](assets/readme/hero.webp)

# wf-design

**给 AI 助手用的设计工作流，从梳理功能到交付作品。**

你可以带着一个想法、一张草图或一个已有产品开始。`wf-design` 帮你明确谁会用它、要解决什么问题，再把设计方向落实为功能规则、交互方案、视觉作品或可操作的页面。

[快速安装](#快速安装) · [使用示例](#使用示例) · [方法索引](references/capabilities.md) · [下载最新版](https://github.com/hayou2002/wf-design/releases/latest)

## 核心特性

- **功能与美术都能独立设计。** 可以只推敲一条退款规则，也可以专注于一张插画的构图、色彩与气氛。
- **按场景选择方法。** 改造已有产品时沿用品牌规范和组件；探索新方向时，用同一份真实内容比较不同方案。需要专项能力时，直接参考原作者的完整方法。
- **从样板到交付。** 多页面项目先做一个有代表性的页面，确认方向再扩展。交给开发时，保留关键状态、设计决定和验收条件。
- **按实际用途验收。** 网页检查关键操作，图片核对文字和透明边缘，业务规则检查异常与恢复路径。未实测的部分单独说明。

## 设计能力

| 领域 | 可以交付什么 |
| --- | --- |
| [功能设计](references/function-design.md) | 业务规则、角色权限、状态变化与异常处理方案 |
| [产品界面](references/sops/ui-product.md)与[网站](references/sops/web-design.md) | App、后台、品牌官网、作品集的设计稿或可运行页面 |
| [交互与动效](references/sops/motion.md) | 操作反馈、页面转场、滚动叙事与连续镜头编排 |
| [视觉创作](references/sops/image.md)与[图标](references/sops/icon.md) | 插画、海报、品牌标志、成套图标与可编辑素材 |
| [信息图表](references/sops/diagram.md)与[演示](references/sops/presentation.md) | 架构图、流程图、产品展示卡与演示文稿 |

## 工作流程

**明确目标 → 调研取证 → 约定设计要求 → 探索方向 → 制作或交接 → 验收交付**

小改可以合并步骤。复杂项目则用一份[设计契约](references/templates/design-contract.md)记录必须保留的内容、可探索的方向和完成标准，方便设计与开发协作。

[六步执行手册](references/playbook.md) · [专项设计手册](references/sops/index.md) · [交付验收清单](references/acceptance.md)

## 快速安装

使用 Skills CLI：

```bash
npx skills add hayou2002/wf-design --skill wf-design
```

也可以在 [Releases](https://github.com/hayou2002/wf-design/releases/latest) 下载 `wf-design-版本号.zip`，解压后将包含 `SKILL.md` 的 `wf-design/` 文件夹导入助手的技能目录。

工作流可单独安装。生图、视频处理等专项能力需要相应工具或服务，按需查看[可选技能与安装来源](references/environment.md)。使用 Magpie 时，可以将原技能放进公共库，再链接给多个助手。

## 使用示例

安装后，直接把目标和手头的材料告诉助手：

> 用 wf-design 帮我梳理会员续费规则。提前续费和到期后续费分别怎么算？先给规则和例外，不画页面。

> 这是现有后台的截图。保留导航和品牌色，重新设计订单页，让客服能更快找到退款失败的原因。

> 给独立书店做一张春季夜读海报。先用文字给我两个构图方向，选定后再出图。

## 方法索引与能力来源

[完整方法索引](references/capabilities.md)按设计问题组织，列出不同方法适合的材料、场景与交付形式。

| 来源 | 代表方法 |
| --- | --- |
| [Oil UI](https://ui.oiloil.org) · [Oil 系列](https://github.com/oil-oil) | `oil-ux` 梳理操作流程，`oil-ui-pro` 设计界面，`oil-motion-effect` 打磨反馈，[oil-motion](https://github.com/oil-oil/oil-motion) 编排连续镜头，[oil-showcase](https://github.com/oil-oil/oil-showcase) 制作产品展示卡。 |
| [雷师傅](https://github.com/leishifu666) · [LeiBox](https://leibox.pantoria.cn) | [网站设计与参考分析](https://github.com/leishifu666/lsf-website-design)、创意交互组件、[标志几何规整](https://github.com/leishifu666/lsf-logo-geometry-system)、字体搭配与粗笔露白插画。 |
| [Taste 参考库与艺术指导](references/art-direction.md) | 从版式、视觉语言和细节案例中寻找方向，结合项目内容判断风格是否合适。 |
| [其他专业技能](references/environment.md) | `draw-ui` 处理设计稿与截图还原，`diagram-design` 绘制关系图，`tastemaker` 提供独立设计评审。 |

## 配置设计助手

想让一个助手长期负责设计，可以从 [AGENTS.md 模板](references/templates/AGENTS.md) 开始，把需要的职责与协作方式合并到现有角色说明中。安装工作流不会自动改写你的助手配置。

## 相关项目与致谢

[wf-maker](https://github.com/hayou2002/wf-maker) · [wf-vibecode](https://github.com/hayou2002/wf-vibecode) · [wf-office](https://github.com/hayou2002/wf-office) · [wf-github-ops](https://github.com/hayou2002/wf-github-ops) · [wf-hana-app](https://github.com/hayou2002/wf-hana-app)

感谢 Oil、雷师傅、Taste 及其他创作者分享设计方法和工具。项目采用 [MIT 许可](LICENSE)，第三方技能、素材与字体遵循各自的授权条款。
