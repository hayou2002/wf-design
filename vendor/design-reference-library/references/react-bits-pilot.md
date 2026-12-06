# React Bits 微交互试点

本试点给参考库补第三类来源：**视觉/微交互**，与组件 API（Ant Design）和无障碍行为契约（WAI-ARIA APG）区分开。只覆盖 `BellToggle`、`FuseButton`、`CodeSlots` 三条具体交互，用来验证“发现 → 元数据 → 归一化 → 真实预览 → 校验”的链路，而不是接入整个 React Bits 库。

`catalog.json`、`patterns.json`、Ant Design 与 APG 适配器、wf-design、wf-agent-team 均未修改。

## 官方输入

| 能力 | 官方入口 | 实测结果（2026-11-25） |
| --- | --- | --- |
| 目录发现 | `https://reactbits.dev/llms.txt` | 五个分类（含 `## Micro`），Micro 章节 34 条；每条含标题、演示 URL、英文描述与 CLI 标识 |
| 元数据 | `https://reactbits.dev/r/registry.json` | shadcn 兼容 registry 索引：1286 个条目，`name/title/description/type/dependencies/registryDependencies/files[path,target,type]`；**不含源码** |
| Schema 抽样 | `https://reactbits.dev/r/BellToggle-TS-TW.json` | 单个 registry 项，含 `files[].content`；只取一次用于验证 schema 与依赖一致性 |
| 许可证 | `https://raw.githubusercontent.com/DavidHDev/react-bits/main/LICENSE.md` | `MIT + Commons Clause License Condition v1.0`，Copyright (c) 2026 David Haz |
| 演示页 | `https://www.reactbits.dev/micro/<slug>` | JS 渲染；HTTP 200；组件区在 `.preview-stage > .demo-container` |

`llms.txt` 自身写 “Everything on reactbits.dev is free and open source”，但它不是许可证文本；本试点以 `LICENSE.md` 为许可结论，并把这个措辞差异写进索引的 `license_metadata`。

## 许可证边界

组件源码是 **MIT + Commons Clause**，source-available，不是普通 MIT：

- 可以放进自己的应用、网站或产品（含商用）；
- **不得**单独、打包或移植后再分发组件本身，也不得把组件或类似副本作为托管服务出售。

因此本试点把“源码许可”和“本地参考用途”分开登记：

| 对象 | 处理方式 |
| --- | --- |
| 组件源码 | 不进入 Git、不进入索引、不进入可复用目录；抽样项的文件内容替换为 SHA-256 与字符数 |
| registry 索引 | 只缓存元数据；`sync` 一旦发现官方开始内嵌 `files[].content` 就**停止**并报错，不落盘 |
| 许可证 | 缓存全文 + 标题、Commons Clause 段、再分发限制原文、SHA-256 与 notice |
| 演示截图 | 公开演示页的即时画面，仅作内部设计参考；不重分发组件或素材 |

## 发现、归一化与查询

`scripts/react_bits.py sync` 的步骤：

1. 解析官方 `llms.txt` 的 `## Micro` 章节，按 CLI 标识取出三条试点条目；不硬编码整份目录，Pro 章节不进入索引。
2. 用官方 registry 索引补齐元数据：四个变体（`-JS-CSS`、`-JS-TW`、`-TS-CSS`、`-TS-TW`）、依赖、文件路径、安装命令；四个变体依赖不一致会直接报错。
3. 取单个 registry 项验证 schema 与依赖，并写入脱敏副本。
4. 解析 `LICENSE.md`，构建 `code_license`（源码许可）与 `reference_use`（本地参考用途）两段边界。
5. 归一化三条具体参考（`react-bits-bell-toggle`、`react-bits-code-slots`、`react-bits-fuse-button`）：中英文别名、决策规则、验收点、官方演示链接、DOM 选择器、依赖与安装命令。
6. 写 `index.json` 并记录每份官方响应的 SHA-256、字节数、URL 与抓取时间。

查询示例：

```bash
py -3 scripts/react_bits.py query "铃铛 通知 开关" --json
py -3 scripts/react_bits.py query "撤销 燃烧 引线" --json
py -3 scripts/react_bits.py query "验证码 输入 自动填充" --json
py -3 scripts/react_bits.py query "视频 字幕 时间轴" --json   # match_type=none
```

返回的是具体交互参考（官方演示、DOM 结构、依赖、预览证据、许可证边界），不是“React Bits”这个库名。

## 真实预览与状态证据

`scripts/react_bits_preview.py` 用本机 Python Playwright（1.56.0）+ Chromium，匿名上下文、视口 1440×900、`deviceScaleFactor=2`，对 `.preview-stage` 元素截图（1512×802）。每条先关闭官方站点的 “React Bits Pro November Update” 公告弹窗（`announcement-modal-close`），再操作组件。

| 参考 | 操作 | 观察到的状态变化 | 截图 |
| --- | --- | --- | --- |
| `react-bits-bell-toggle` | 点击 `.bell-toggle__button` | `.bell-toggle[data-on]` `false → true`；`aria-pressed` `false → true`；药丸 `--bt-clip` `43px → 0px`（展开）；badge 仍为 `0` | `bell-toggle-initial.png` / `bell-toggle-active.png` |
| `react-bits-code-slots` | 点击 `.code-slots__row` 后键入 `123456` | `.code-slots__row[data-status]` `idle → success`；6 个槽位填满（`idle` 填满态仅持续约 0.2–0.4s）；`input.readOnly` `false → true`；live region 变为 `Code accepted` | `code-slots-initial.png` / `code-slots-filled.png`（六格填满）/ `code-slots-success.png`（洗白后的成功态） |
| `react-bits-fuse-button` | 点击 `.fuse-button__idle`，再点击 `.fuse-button__undo` | `.fuse-button[data-phase]` `idle → armed`（Undo 面可见、标签 “Archive” 变 “Undo / Archived”，`aria-keyshortcuts=Escape`），撤销后回到 `idle` | `fuse-button-initial.png` / `fuse-button-armed.png` / `fuse-button-undone.png` |

- 证据文件：`preview.json`（同份写入缓存 `raw/preview.json`），含每张截图的路径、SHA-256、尺寸与 stddev、DOM 前后状态、断言结果、控制台错误。
- `CodeSlots` 的官方 UI 只在第六位数字落入后、`success` 洗白层展开前约 0.2–0.4s 内显示六个数字槽位；之后整行被白色成功药丸覆盖，DOM 断言仍通过，但画面不再包含槽位。因此：截图前轮询 `.code-slots__row` 的 `data-status`、六个 `.code-slots__fill` 的落定状态和洗白层 `clip-path`，命中“`idle` + 六格 + 洗白层未展开”才立即截图，不靠固定 sleep；success 态另存 `code-slots-success.png`，其 DOM 状态由 `data-status` 变化时的 MutationObserver 记录，避免快速复位后丢失证据。
- 六槽视觉校验：截图保存后直接测量像素——每个槽位框内必须同时有亮底（≥50%）与深色字形（≥2%），槽位带必须分解成 6 个槽宽亮区；成功药丸会形成 1 个超宽亮区而被拒绝。未通过时会等待演示自行复位、最多重试 3 次，并把被拒画面存成 `code-slots-filled-rejected-<n>.png`；`verify` 会用同一份 `visual_guard` 槽位坐标重新分析 `after_screenshot`，不只信 `passed` 字段。
- 本次三条均 `status=verified`；若断言不成立会保留现场截图并标 `preview_unverified`，`verify` 会把它列为预览问题而不是通过。
- `CodeSlots` 的真实输入缓冲区是隐藏的 `<input>`（值始终为空，数字渲染在槽位里）；直接点击 `.code-slots__input` 不会让组件进入输入态，必须点击槽位行 `.code-slots__row`。这一点由两次实测确认，已写入索引的动作说明。

已知页面噪声：本地网络拦截了 Google Tag Manager 与 Pro 公告视频 CDN（`ERR_CONNECTION_CLOSED` / 403），与组件区交互无关；未绕过任何访问限制。

## 缓存与索引位置

```text
%LOCALAPPDATA%\codex\design-reference-library\react-bits\
  raw\llms.txt(+.meta.json)              # 官方目录
  raw\registry.json(+.meta.json)         # 元数据索引（无源码）
  raw\registry-item\BellToggle-TS-TW.sanitized.json  # schema 抽样（源码已替换为哈希）
  raw\LICENSE.md(+.meta.json)
  raw\preview.json                       # 预览证据副本
  index.json                             # 归一化索引
```

缓存位于 Git 仓库之外；`verify` 会检查哈希、许可证字段、registry 与索引一致性、查询行为、缓存内是否出现源码或凭据，以及预览证据与截图完整性。

## 校验

```bash
py -3 scripts/react_bits.py sync
py -3 scripts/react_bits.py sync --from-cache   # 离线重建，逐份校验哈希
py -3 scripts/react_bits.py verify
py -3 scripts/react_bits_preview.py
py -3 -m unittest discover -s scripts -p "test_react_bits.py" -v
py -3 scripts/check_catalog.py --json
```

离线测试（26 项）覆盖：`llms.txt` 解析与 Pro 章节排除、许可证必须含 Commons Clause、registry 内嵌源码时停止、脱敏保留哈希、内容哈希稳定、预览断言的布尔/字符串语义、截图缺失/哈希不符/未验证原因/无状态变化的上报、六槽像素校验接受填满画面并拒绝成功态洗白层、填满状态就绪条件排除 success/未落定/洗白层已展开、`verify` 重新分析 `after_screenshot`、缓存位置与源码/凭据扫描。

## 限制

- **Pro 为付费注册表**，安装需要 license key；本试点只用免费 registry 索引，不做付费内容过滤之外的推断。
- **许可证解释不是法律意见**：Commons Clause 的“再分发组件本身”边界需按实际使用场景判断。
- 每条参考只验证了**一次指针操作**；未验证键盘操作、读屏播报、reduced-motion、移动端布局或错误态。
- 演示页由站点自行控制，选择器与 DOM 结构可能随更新变化；`verify` 会因 `dom_observed` 不再是当天而要求重新核对。
- `CodeSlots` 的六格填满画面是约 0.2–0.4s 的瞬态，截取依赖官方动画窗口；错过时像素校验会拒绝并在复位后重试（最多 3 次），仍失败则标 `preview_unverified`，不会用成功态或过渡态画面冒充填满态。`code-slots-success.png` 是另存的成功态，不作为 `after_screenshot`。
- 预览只截取组件区，不含整页；截图不写入 Cookie、登录态或个人数据。
- registry 索引是移动目标（当前 1286 项），示例数量变化会被发现但不会自动跟随调整试点范围。