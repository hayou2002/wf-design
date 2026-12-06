# Ant Design 单源试点

本试点只覆盖 `Table`、`Drawer`、`Form` 三个组件，用来证明“先复用官方工具，再建本地索引”的适配方式。完整目录检索仍由 `scripts/search_references.py` 负责；本文件只记录试点契约与实测结论。

## 复用优先的获取方式

| 能力 | 官方入口 | 实测结果 |
| --- | --- | --- |
| 组件发现 | `antd list --format json` | 72 个组件，含 `name`、`nameZh`、`descriptionZh`、`category` |
| 中文文档 | `antd doc <组件> --lang zh --format json` | `{name, doc}`，Markdown，含 `<code src="./demo/*.tsx">中文标题</code>` 列表 |
| Demo 列表 | `antd demo <组件> --format json` | `{component, demos:[{name,title,description}]}`，元数据为英文 |
| Demo 源码 | `antd demo <组件> <demo> --format json` | `{component, demo, title, description, code}` |
| 设计语言 | `antd design.md --format json` | `{doc}`，DESIGN.md 文本，`version` 为规范版本而非 antd 版本 |
| 版本 | `antd changelog --format json` | `latest[0].version` 给出 antd 版本，当前为 `6.7.2` |
| 许可证 | `npm view @ant-design/cli@6.7.2 license version repository.url --json` | MIT，仓库为 `ant-design/ant-design-cli` |

固定使用 `@ant-design/cli@6.7.2`，设置 `NO_UPDATE_CHECK=1` 与 `ANTD_NO_AUTO_REPORT=1`。Windows 上在 Python `subprocess` 中显式解析 `npx.cmd`；不要依赖 Git Bash 的 `/tmp` 或 `which` 结果。任何环节都不抓取 HTML。

实测中 `--lang zh` 不改变 Demo 列表与 Demo 元数据的语言；中文 Demo 标题只能从官方 Markdown 文档的 `<code>` 清单解析。

## 本地缓存与索引

缓存位于 Git 仓库之外：`%LOCALAPPDATA%\codex\design-reference-library\ant-design`。

```text
raw/
  cli-version.txt              # 6.7.2
  npm-meta.json                # license / version / repository.url
  list.json                    # 组件发现
  changelog.json               # antd 版本来源
  design-md.json               # DESIGN.md 文本
  doc/<slug>-zh.json           # 中文文档
  demos/<slug>.json            # Demo 列表
  demo/<slug>-<demo>.json      # Demo 源码
  page-anchors.json            # Playwright 验证过的页面锚点
  *.meta.json                  # path / sha256 / bytes / fetched_at / command
index.json                     # 归一化索引
```

每个 CLI 输出按原始字节写入，元数据记录实际执行的命令与 SHA-256。`index.json` 为每个条目记录：

- `source`：adapter、包与版本、antd 版本、仓库、许可证与来源、中文文档与 Demo URL、锚点验证时间、缓存文件哈希、文档文本哈希、Demo 源码哈希；
- `content`：中文文档摘要、标题、选中 Demo 的中英文标题、描述、行数、哈希，以及全部可用 Demo 名称、中文标题与 URL；
- `references`：官方中文文档与官方 Demo 深链，许可证为 MIT；
- `status`、`last_verified`：条目的核对状态与日期。

## 页面 URL 结构

必须打开页面确认，不能按统一模板拼接。实测同一站点的锚点命名并不一致：

| 组件 | 文档页 | Demo 锚点 |
| --- | --- | --- |
| Table | `https://ant.design/components/table-cn` | `#table-demo-row-selection-and-operation` |
| Drawer | `https://ant.design/components/drawer-cn` | `#components-drawer-demo-basic-right` |
| Form | `https://ant.design/components/form-cn` | `#form-demo-basic` |

`page-anchors.json` 由 `scripts/ant_design_preview.py` 用 Playwright 实测写入；`sync` 优先使用实测锚点，未验证时才退回名称模板，并在条目中标记 `demo_anchor_source=pattern_unverified`。索引里其余 Demo 的 URL 沿用同页已确认的前缀，但没有逐个打开。

## 使用方式

```powershell
py -3 scripts\ant_design_preview.py      # 先验证页面锚点并生成真实预览
py -3 scripts\ant_design.py sync         # 调用官方 CLI，写入缓存与索引
py -3 scripts\ant_design.py sync --from-cache   # 不联网重建索引
py -3 scripts\ant_design.py sync --components Table   # 只刷新 Table，保留其余试点条目
py -3 scripts\ant_design.py query "表格 批量操作" --json
py -3 scripts\ant_design.py verify
py -3 scripts\test_ant_design.py         # 同步语义的离线回归测试
```

`sync` 默认重建全部三个试点组件。`--components` 是**增量刷新**，不是缩小索引：本次同步的组件用官方 CLI（或 `--from-cache` 的缓存）重建，其余试点条目原样保留；只有在缓存文件缺失或哈希变化、或版本与本次索引头不一致时才丢弃，并在输出的 `dropped` 里写明原因，同时把实际覆盖情况写进 `coverage`/`retained`。因此组件级 sync 之后索引仍覆盖试点全集，`verify` 继续通过。反之，若索引确实缺少试点组件（例如缓存已损坏或被删），`sync` 输出 `warnings`，`verify` 按试点契约报错——这是显式失败，不会静默通过。

`query` 返回具体条目、官方文档链接与 Demo 深链，不返回库名清单。`verify` 检查索引结构、版本与许可证元数据、缓存文件与哈希、锚点一致性、疑似凭据内容和 5 条中英文查询（含一条应无结果的查询）。查询行为是验收的一部分：`表格 批量操作`、`抽屉 表单`、`表单 校验`、`row selection` 分别应命中对应组件，`视频播放器` 应为空。

`scripts/ant_design_preview.py` 使用本机 Python Playwright。页面是懒渲染的 SPA：必须等 `networkidle`，滚动到锚点出现后再截图；过早截图会得到空白 PNG。当前保存的预览是 Table `row-selection-and-operation` 的官方 live Demo 区块元素截图，视口 1440×900、2× 缩放，输出到工作区 `outputs/ant-design-pilot`。

## 后续来源的接入顺序

- **WAI-ARIA APG**：先读官方模式索引与页面，保留 W3C Software and Document License 与 URI；没有 CLI 时只登记具体模式链接，不批量镜像。
- **DESIGN.md**：优先官方发布的原始文件，保留项目署名、许可证与获取日期；`antd design.md` 是同类官方出口，本试点只在缓存保存，不进入 Git。
- **Storybook**：优先公开实例的 `/index.json`、官方文档页与现有测试工具；不要为抽取 stories 另写爬虫。
- **Carbon / Primer**：优先官方 `llms.txt`、单页 Markdown 或仓库原文，遵守各自的再分发与训练限制。

新增来源时沿用同一契约：官方/社区工具优先、缓存出库、记录来源与许可证、原始字节哈希、查询返回具体条目、验证包含行为断言。不要因为本试点把目录、patterns 或来源摄入级别一起改写。

## 已知限制

- `catalog.json` 中 Ant Design 仍标记为 `reference_only`；本地缓存只供 AI 检索，不对外再分发。是否调整来源摄入级别由维护者决定。
- 一个组件只取一个代表性 Demo 源码；其余 Demo 只有官方列表元数据。
- 预览证明该页面与 Demo 区块真实存在，不等于逐项操作过全部交互，也不替代项目自身版本的回归检查。
- 页面结构与锚点可能随站点更新变化；`preview.json` 与 `page-anchors.json` 都有时间戳，过期后应重跑。