# WAI-ARIA APG 行为契约试点

本试点只覆盖 **Dialog (Modal)**、**Combobox**、**Grid** 三个模式，用来证明 APG 可以作为“无障碍/行为契约”来源进入参考库，而不是再做一个组件 API 抓取器。`catalog.json`、`patterns.json` 与 Ant Design 适配器均未修改。

## 官方输入与许可证

| 能力 | 官方入口 | 实测结果 |
| --- | --- | --- |
| 模式发现 | `https://w3c.github.io/aria-practices/redirects.js` | 40 个条目，含模式名、目标 URL 与别名 |
| 角色/属性交叉索引 | `.../f14b2490a6728cda85fd7feafbd148b3c3eaf038/content/index/index.html` | 47 个角色、36 个属性/状态（示例交叉索引） |
| 固定版本 | `w3c/aria-practices@f14b2490a6728cda85fd7feafbd148b3c3eaf038` | 与 `redirects.js` 当前目标一致 |
| 内容许可证 | `LICENSE.md` + `W3C Software and Document License` | 不使用 `package.json` 的 MIT 字段 |
| 预览地址 | `https://www.w3.org/WAI/ARIA/apg/patterns/<pattern>/examples/<example>/` | 发布页，不抓取导航或跟随其他链接 |

索引保留完整 notice、许可证正文、commit、抓取时间与每个 raw 文件的 SHA-256。许可正文来自 `https://www.w3.org/Consortium/Legal/copyright-software`，短 notice 来自 2023 版官方页面；版权年份从 APG 首页读取（本次为 2026）。

## 获取方式

只读取模式页 `Examples` 章节明确列出的官方示例，不遍历站点：

```text
raw/redirects.js
raw/index.html
raw/LICENSE.md
raw/license/copyright-software.html
raw/license/software-license-short-notice.html
raw/apg-home.html
raw/aria-vocabulary.json
raw/patterns/<pattern>/pattern.html
raw/patterns/<pattern>/examples/<example>.html
raw/examples-availability.json      # 预览后生成
raw/page-preview.json               # 预览后生成
index.json
```

- 模式 raw 路径由 `redirects.js` 的目标 slug 推导为 `content/patterns/<slug>/<slug>-pattern.html`。
- 示例 raw 路径由模式页 `Examples` 章节的 `examples/<name>.html` 推导。
- 缓存位于 `%LOCALAPPDATA%\codex\design-reference-library\apg`，在 Git 仓库之外。
- HTML 归一化使用 `markdownify 1.2.4` + `BeautifulSoup 4.15.0`；ARIA 词汇校验使用 `aria-query 5.3.2`（Apache-2.0，仅作工具，不作为内容许可）。

## 归一化规则

`scripts/apg.py sync` 把每个模式归一化为：

- **About/selection rules**：`about_markdown` 与顶层 `<li>` 选择规则；保留原始段落，不把“适用场景”压成一句库名。
- **Keyboard Interaction**：按官方结构保留分组。
  - Dialog：`keyboard_interaction` + 其 `Note`（初始焦点说明）。
  - Combobox：`keyboard_interaction` 下的 5 个 h3 分组（Combobox / Listbox / Grid / Tree / Dialog Popup）。
  - Grid：`dataGrid`、`layoutGrid`、`gridNav` 下的键盘小节，不要求存在一个扁平的 `keyboard_interaction`。
- **ARIA**：角色与 `aria-*` 状态/属性，保留官方 roles 章节 Markdown；同时记录官方交叉索引的缺项（该索引只覆盖示例，不是完整 ARIA 词汇）。
- **官方示例链接**：标题、描述、发布 URL、raw 路径与哈希。
- **差异保留**：h3 分组、嵌套 section、`Note` 与 Grid 的四段结构都进入索引；未识别的结构会让 sync/verify 报错，而不是静默丢弃。

原 `#role` 锚点、相对模式链接、练习页与示例链接会转换为 APG 发布地址；图片、脚本、iframe 与导航不进入正文 Markdown。

## 命令与实测结果

```bash
py -3 scripts/apg.py sync
py -3 scripts/apg.py sync --from-cache
py -3 scripts/apg.py query "对话框 焦点" --json
py -3 scripts/apg.py verify
py -3 scripts/apg_preview.py
```

本次实际结果：

- `sync`：3 个条目，11 个官方示例，`warnings: []`。
- `sync --from-cache`：同一结果，完全离线重建。
- `verify`：`ok: true`；3 个条目、11 个示例、18 个缓存文件、35 个哈希、5 个查询检查通过。
- 查询：`对话框 焦点`、`组合框 键盘`、`网格 键盘导航`、`dialog focus trap` 均命中对应模式；`视频播放器` 返回 `none`。
- 离线测试：`scripts/test_apg.py` 11 项通过，覆盖发现、h3/Grid 结构保留、链接绝对化、许可证 notice、查询行为、缓存哈希损坏与 PNG 非空判定。
- 预览：**`preview_unverified`**。连续 Playwright 请求触发 W3C HTTP 429（`Just a moment...`），停止刷新，未生成 Dialog PNG。更早一次成功探测观察到 `Add Delivery Address` 按钮打开 1 个可见 `role=dialog`（`aria-modal=true`），但未保存截图，因此不把 Escape、焦点循环或其他示例键盘行为标为已验证。

预览证据在 `D:\AI\OH-Workspace\2026-11-25\design-reference-research\outputs\apg-pilot`：

- `verification-report.json`：核心验证通过，`preview.status = preview_unverified`。
- `preview-unverified.json`：限流原因、早先探测记录、未证明项。
- `query-samples.json`：三条查询的实际返回。
- 没有 `dialog-example-open.png`；只有真实截取成功后才应补上并更新 `page-preview.json`。

## 适配器登记

`adapters.json` 中登记为 `id=apg`、`type=official_static_source`、`priority=20`，入口为 `py -3 scripts/apg.py`。登记内容包括 commit、redirects/index URL、许可证来源、能力、缓存位置、预览脚本与限制。

## 限制

- 只覆盖三个模式；不扩展到其他 APG 模式，也不新增 React Bits、DESIGN.md、Storybook 等来源。
- 官方 `index.html` 是“示例按角色/属性”的交叉索引，不等于完整 ARIA 词汇；完整校验使用 `aria-query`。
- 索引证明缓存、文案、链接与哈希，不证明所有官方示例的键盘行为已在项目版本逐项操作。
- `preview_unverified` 是明确状态，不是通过；重试预览时沿用脚本内的 7 秒节奏与 15/35/60 秒退避，不绕过限流。