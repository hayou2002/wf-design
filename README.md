![wf-design：让一个想法，拥有不同的可能。橘猫把一尾小鱼从草稿画到屏幕外。](assets/readme/hero.webp)

# wf-design

给 AI 助手用的设计工作流。你可以让它推敲一条没有界面的业务规则，画一张海报，或把一个产品从功能设计做到可操作的页面。

**工作流负责选路，原技能保留完整方法。** 它先看真实内容、要解决的问题和交付范围，再读相应技能的原文、示例与验收要求。只问建议就停在建议，不把每次小修改都做成完整项目。

[安装](#安装) · [场景能力索引](references/capabilities.md) · [设计助手模板](references/templates/AGENTS.md) · [分支手册](references/sops/index.md) · v0.2.23

[六步工作流](references/playbook.md)：明确任务与范围 → 查真实材料 → 约定成功条件 → 用样板选方向 → 制作或交接 → 验收交付。小改合并步骤，业务规则用状态和反例验收，不要求画页面。

## 同一句「点开看详情」，怎么设计？

| 使用情境 | 首选做法 | 验收时看什么 |
| --- | --- | --- |
| 比较三档套餐 | 让多张卡片原位展开，价格留在原处 | 展开第二张后，第一张的额度和选择还在吗？ |
| 仔细阅读单项条款 | 从当前卡片进入详情，关闭后回到入口 | 用键盘退出，焦点和滚动位置能回来吗？ |
| 讲述产品如何工作 | 随阅读进度逐层揭示证据 | 倒着看或关闭动效，关键信息还完整吗？ |
| 后台隐藏高级参数 | 复用已有折叠控件 | 折起后再打开，输入还在、错误找得到吗？ |

这四种都叫渐进式披露。决定用哪一种，先看人需要比较、专注，还是跟着故事往下读。

## 安装

```bash
npx skills add hayou2002/wf-design --skill wf-design
```

可选技能需要另装。使用 Magpie 的团队可以先把原技能装进公共库，再链接到各助手。安装工作流不会自动修改已有助手。需要独立设计角色时，参考 [AGENTS.md 模板](references/templates/AGENTS.md)。

## 试着这样提需求

| 你可以这样说 | 工作流会关注什么 |
| --- | --- |
| 用户续费前总问还剩几天，帮我看看现有页面。 | [功能设计](references/function-design.md)先核对续费规则，检查确认页能否直接展示新到期日。 |
| 画一只雨后捞月亮的猫，爪尖碰到水时，月光变成小鱼。 | [艺术指导](references/art-direction.md)抓住爪尖触水的瞬间，给构图和画风留出空间。 |
| 做一个洗衣进度页，关掉再打开也知道还要等多久。 | [界面设计](references/sops/ui-product.md)同时考虑进度恢复、剩余时间的视觉层级、更新反馈和断网提示。 |

## 按任务选方法

| 你想做什么 | 从哪里开始 |
| --- | --- |
| 设计一条业务规则 | [功能设计](references/function-design.md)：对照现有能力，确认默认值、权限、状态与失败恢复。 |
| 做网站或产品界面 | [展示网站](references/sops/web-design.md) · [产品界面](references/sops/ui-product.md) · [交互动效](references/sops/motion.md) |
| 探索画面、品牌与排版 | [艺术指导与 Taste 参考库](references/art-direction.md) · [图片](references/sops/image.md) · [图标](references/sops/icon.md) |
| 把设计交给开发 | [设计契约](references/templates/design-contract.md) · [项目治理](references/design-governance.md) · [验收卡](references/acceptance.md) |

### 同领域也值得保留不同做法

`wf-design` 保留自己的六步工作流和统一验收。Oil、雷师傅、LeiBox、Taste 以及其他专业技能都是可按场景调度的能力来源。工作流先判断当前缺口，再读取命中的原技能，完成后回到当前阶段，不按作者、排列顺序或安装时间偏置。查看[场景能力索引](references/capabilities.md)和[来源与依赖](references/environment.md)。第三方技能、素材和字体的授权以各自来源为准。

### 方法与来源

| 当前难点 | 可选原件与边界 |
| --- | --- |
| 流程还是画面？ | [Oil UI](https://ui.oiloil.org) 的 `oil-ux` 处理操作与恢复，`oil-ui-pro` 处理视觉层级；已有设计稿需还原则看 `draw-ui`。 |
| 同样是动效 | 找组件看 [LeiBox](https://leibox.pantoria.cn)，研究参考时序看[雷师傅的网站设计](https://github.com/leishifu666/lsf-website-design)，反馈打磨看 `oil-motion-effect`，连续素材看 [oil-motion](https://github.com/oil-oil/oil-motion)。 |
| 画面缺少方向 | [Taste 参考与艺术指导](references/art-direction.md) 用于寻找视觉语言；[Oil](https://github.com/oil-oil) 的 `oil-visual` 和[雷师傅](https://github.com/leishifu666)的 `lsf-rough-flat-illustration` 分别适合漫画墨线和粗笔露白。 |
| 已有真实截图 | [oil-showcase](https://github.com/oil-oil/oil-showcase) 制作展示卡，不改产品本身。 |

## 怎样判断做完了

小改只核对受影响的部分。大改先用真实内容验证一个代表样，再推广到其他页面。网页要在浏览器里走一遍，动效要能打断，图片要看原尺寸和缩略图，后台规则要测正常路径和关键反例。不能实测就说明缺口。

## 交付前自检

```bash
py -3 scripts/design_check.py check <路径>
```

检查标题、占位文字、图片路径、本机路径、SVG 和透明 PNG。退出码 1 表示有阻断项，先改再交。

## 同系列

- [wf-maker](https://github.com/hayou2002/wf-maker):把流程做成工作流 Skill
- [wf-github-ops](https://github.com/hayou2002/wf-github-ops):本地 Git 整理与 GitHub 上传
- [wf-vibecode](https://github.com/hayou2002/wf-vibecode):日常 Vibe Coding
- [wf-hana-app](https://github.com/hayou2002/wf-hana-app):Hana 扩展应用开发
- [wf-office](https://github.com/hayou2002/wf-office):办公文档排版与验收

项目治理模板：[设计项目治理](references/design-governance.md) · [项目记录](references/templates/design-project.md)

## 许可

MIT
