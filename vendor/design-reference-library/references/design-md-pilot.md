# DESIGN.md 视觉系统试点

本试点只覆盖一份官方 DESIGN.md：**Ant Design**。它证明“官方 CLI 获取文档 + 官方 lint + 本地归一化索引 + 可离线校验”的适配方式；组件文档与 Demo 仍由 [Ant Design 试点](ant-design-pilot.md) 负责，本试点不重复。

## 复用优先的获取方式

| 能力 | 官方入口 | 实测结果 |
| --- | --- | --- |
| 文档发现与获取 | `antd design.md --format json` | `{doc}`，Markdown 文本；与官方页面、仓库原文件字节一致 |
| 结构校验 | `designmd lint <file> --format json` | `{findings, summary}`；Ant Design 为 0 error / 19 warning / 1 info |
| token 规则 | `designmd spec --rulesOnly --format json` | lint 规则的 severity 定义 |
| 规范文本 | `designmd spec --format json` | DESIGN.md alpha 规范，8 个规范章节 |
| token 解析探测 | `designmd export <file> --format dtcg` | 官方解析器可读出 token；不用于预览 |
| 版本 | `antd changelog --format json` 与 `npm view` | antd `6.7.2`；DESIGN.md 的 `version: alpha` 是规范版本 |
| 许可证 | 两个仓库的 LICENSE 原文 | 文档 MIT；Google CLI Apache-2.0 |

固定使用 `@ant-design/cli@6.7.2` 与 `@google/design.md@0.4.0`。Windows 上在 subprocess 中显式解析 `npx.cmd`，并使用 `designmd` 二进制别名，避开带点的 `design.md` 命令名。

### 已核对但不采用的官方 Skill

- `google-labs-code/stitch-skills@design-md`（`stitch::design-md`）：从**渲染后的 HTML** 抽取 DESIGN.md，面向生成新文档。
- `stitch::extract-design-md`：从**前端源码**反向抽取 DESIGN.md，产出 Stitch 兼容文档；`allowed-tools` 依赖 `stitch*:*` MCP，需要 Stitch 凭据与连接。

两者都不 lint 已发布的官方 DESIGN.md，也不提供 token 索引、哈希或许可证校验；本试点未安装、未调用它们，只登记链接。无本地 CLI 可复现，故不作为能力声明。

## 缓存与索引

缓存位于 Git 仓库之外：`%LOCALAPPDATA%\codex\design-reference-library\design-md`。

```text
raw/
  antd-design-md.json          # 官方 antd CLI 原始 JSON
  ant-design-DESIGN.md         # 文档原始字节（21175 B）
  ant-design-page-DESIGN.md    # ant.design/design.md 副本
  ant-design-repo-DESIGN.md    # 仓库原始文件副本
  ant-design-LICENSE.txt       # MIT
  google-design-md-LICENSE.txt # Apache-2.0
  designmd-spec.json           # alpha 规范
  designmd-rules.json          # 规则 severity
  lint.json                    # 官方 lint 输出（exit_code 记入 meta）
  export-dtcg.json             # 单次 export 探测
  crosscheck.json              # 页面/仓库字节比对
  npm-*.json                   # npm 元数据
  *.meta.json                  # path / sha256 / bytes / fetched_at / command
index.json                     # 归一化视觉系统索引
```

实测哈希：文档 `ed8ca7e3…f5a9`（21175 字节），与 `https://ant.design/design.md`、仓库 `DESIGN.md` 完全一致。npm 的 `@google/design.md` 元数据没有 `license` 字段，许可证只能取自仓库 LICENSE。

## 归一化范围

索引记录 `identity`（name、description、`spec_version=alpha`）、5 个 token 组（26 colors / 10 typography / 7 rounded / 7 spacing / 22 components）、token 引用数与断链、9 个章节与摘录、规范覆盖情况。

- 规范章节 8 个全部存在；`Customization` 是规范之外的额外章节。
- **Motion** 只在 `Elevation & Depth` 散文中描述（duration 与 cubic-bezier），front-matter 没有 motion token 组，索引标记为覆盖缺口，不把散文改写成 token。
- **Voice/Tone** 没有章节也没有 token，标记为缺口。
- 无障碍没有专门章节；官方 lint 的 `contrast-ratio` 警告是唯一证据。

`version: alpha` 始终按 DESIGN.md 规范版本处理；antd 版本单独来自官方 changelog 与 npm。

## 官方 CLI 契约

- `designmd lint` 即使只有 warning 也返回退出码 0，且缺少 front-matter 也只报 warning。**能否通过必须看 findings 的 severity，不能只看退出码。** 本索引同时保存退出码、自报 summary、按 findings 重算的 summary 与 status：`failed` / `passed_with_warnings` / `passed`。
- `designmd` 没有 HTML 或图片导出器；`export` 只是 token 序列化，不是预览。
- lint、spec 与 export 输出按原始字节缓存，`lint.json.meta.json` 额外记录实际退出码与 stderr。

## 使用方式

```powershell
py -3 scripts\design_md.py sync                  # 官方 CLI 获取文档并跑 lint/export
py -3 scripts\design_md.py sync --from-cache     # 不联网重建索引
py -3 scripts\design_md.py query "按钮的主色和圆角" --json
py -3 scripts\design_md.py verify
py -3 scripts\test_design_md.py                  # 12 条离线回归
```

`query` 返回命中的具体主题、token 原值、官方章节摘录、相关 lint 严重级别和官方链接；`动效缓动时长` 返回 `match_type=gap` 且 `tokens` 为空，`视频播放器` 返回 `none`。

## 已知限制

- 只覆盖 Ant Design 默认浅色主题的官方 DESIGN.md；不覆盖品牌素材、组件 props、二次主题或暗色 token。
- 没有 DESIGN.md 专属官方预览。复用的是既有官方 Table live Demo 截图（Playwright 实测锚点），只能佐证页面真实渲染，不能证明每个 token；索引明确记录 `exists_for_design_md=false`，不生成 token 卡片或截图冒充官方预览。
- `catalog.json` 的摄入级别未因本试点调整；缓存只供 AI 检索，不再分发。
- 文档或站点更新后需重跑 `sync`；`verify` 会因哈希、章节或 lint 计数变化而失败。