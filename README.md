# wf-design

> 当前版本：`0.1.5`（2026-12-15）

![wf-design 工作流示意:选择参考,确认样板,再完整制作](assets/readme/hero.svg)

不懂设计也能参与设计：先明确任务与设计契约，用少量方向样板确认，再按产物进入分支 SOP 制作和真实验收。工作流只负责组织判断、交接和确认点，具体方法留在各技能本体。

## 怎么走

基础六步：任务与分档 → 事实与参考 → 设计契约 → 方向样板 → 分支制作 → 验收交付。

- 小改只检查受影响区域，不重做整套。
- 简单设计做 2～3 个差异明显的方向样板，确认后再制作。
- 复杂设计增加页面地图、真实垂直切片、分批制作和逐片审查。
- 界面操作流程还没定时，先用 `oil-ux` 定流程方案（什么算办成、最少决定、确认时机、中断恢复），写进设计契约，再交给界面实现。
- 方向选定后沉淀项目 `DESIGN.md`，后续页面只引用这份规范。
- 已有产品先沿用现有设计体系；只有用户要比较或明确要更有辨识度时才增加候选。

## 分支 SOP

基础流程只保留所有设计任务共用的判断；不同产物进入独立 SOP，避免“什么都写一点、每样都不深”。

分支覆盖：网页/App/后台/落地页、成图与按图还原、图片与摄影、图表与架构图、视觉型演示与轻量 HTML 演示、产品展示卡、交互动效与视频素材、成套图标、HTML 分享文档、有授权的参考站复刻。

主路径按产物走：界面是 `oil-ux`（流程未定时）→ `oil-ui-pro` → `oil-frontend`；成图/按图还原是 `draw-ui`；图片是 `image-gen` + 六段 Brief，统一漫画墨线/透明素材再加 `oil-visual`；图表是 `diagram-design`；视觉型演示/多画幅卡片是 `oil-slide`，轻量 HTML 演示是 `oil-ppt`，产品展示卡是 `oil-showcase`；动效是 `oil-motion-effect` / `oil-motion`；图标是 `oil-icon`；HTML 分享是 `oil-html`。

具体路由、降级方式与验收见 [SOP 索引](references/sops/index.md)；主文件不再重复整张表。

## 三层技能

- **生产核心（13 个）**：`oil-ui-pro`、`oil-ux`、`oil-frontend`、`draw-ui`、`image-gen`、`oil-visual`、`diagram-design`、`oil-ppt`、`oil-slide`、`oil-icon`、`oil-motion-effect`、`oil-motion`、`oil-html`。每个分支只选一条主路径。
- **界面体验三核心**：`oil-ui-pro` 管界面（视觉、版式、组件），`oil-ux` 管交互与流程（完成条件、最少决定、确认时机、中断恢复），`oil-motion-effect` 管动效反馈（状态切换、弹层转场、手感）；三者按任务叠加，不互相替代。
- **默认支持层（4 个）**：`oil-tone` 统一面向读者的表达；`vibehub` 把模糊描述转成专业术语并解释；`oil-art-landing` 做艺术品牌官网/多屏落地页视觉稿；`wf-agent-team` 负责复杂设计的探索、切片与评审交接。它们挂在基础六步的固定节点，不各自新增一条生产线。
- **按需增强**：`oil-showcase`、`handraw-style`、`oil-cover`、`bulkgen`、`clone-website`、`ux-review`。只在对应产物出现时加载；未安装时按 SOP 降级，不假装可用。

## 质量门

- 底线按 [quality.md](references/quality.md) 逐条过，任何一条失败即阻断。
- 方向看一个记忆点、镜像测试和真实材料三栏；例外写理由。
- 细节问题在切片内修完，不留给“后续优化”。
- 网页用真实浏览器打开，图片真打开，演示真播放，动效真实操作；没看就写“视觉未验证”。
- 有流程方案的界面任务，确认放在后果之前，中断后能接着办，界面说出口的结果逐条核实。
- L2/L3 或视觉大改做一次无上下文截图复审；低于 9 分先修，最多 2 轮。
- 生成图不能冒充真实产品截图、客户案例或数据；透明素材必须是真 Alpha。
- 图片提示词按 [六段 Brief](references/image-prompt.md) 写；不要把所有形容词堆在一起。

## 交付前自检

```bash
py -3 scripts/design_check.py check <路径>
```

检查标题、占位文字、图片路径、本机路径、SVG 和透明 PNG。退出码 1 表示有阻断项，先改再交。

## 安装

```bash
npx skills add hayou2002/wf-design
```

## 依赖

技能按需安装，一个不装也能走底座（只是产出靠通用能力）。主路径缺失时按 SOP 的降级路径走，不假装可用：

- 图片：`image-gen` + 六段 Brief；统一插画/透明素材再用 `oil-visual`；`handraw-style` 未安装不影响默认路径。
- 图表：`diagram-design` 未安装时手写 SVG/HTML，仍按图表 SOP 自检。
- 动效：`oil-motion-effect` 未安装时按原生 CSS/JS 和动效细则执行。
- 演示：`oil-slide` 缺失时用 `oil-ppt` 或 HTML/CSS；`oil-ppt` 缺失时用 HTML/CSS。
- 文案：`oil-tone` 未安装时用通用写作能力；`vibehub` 用于把模糊描述转成准确术语，不替代设计判断。
- 流程：`oil-ux` 未安装时按通用流程判断补上完成条件、最少决定、确认时机和中断恢复，写进契约。
- 艺术落地页：`oil-art-landing` 未安装时用 `oil-ui-pro` 的方向探索 + `oil-frontend` 落地。
- 协作：`wf-agent-team` 未安装时保留主 Agent + 一次性子 Agent，不升级固定小队。
- 参考站：`clone-website` 未安装时用截图 + 计算样式分析 + 手写实现。

## 同系列

- [wf-maker](https://github.com/hayou2002/wf-maker):把流程做成工作流 Skill
- [wf-github-ops](https://github.com/hayou2002/wf-github-ops):本地 Git 整理与 GitHub 上传
- [wf-vibecode](https://github.com/hayou2002/wf-vibecode):日常 Vibe Coding
- [wf-hana-app](https://github.com/hayou2002/wf-hana-app):Hana 扩展应用开发
- [wf-office](https://github.com/hayou2002/wf-office):办公文档排版与验收

## 许可

MIT
