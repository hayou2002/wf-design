# 索引字段

两份 JSON 都供 AI 检索，不是给用户看的页面。每次修改后运行 `scripts/check_catalog.py --json`，再用真实问题验证排序。

## `patterns.json`：优先检索的具体问题

| 字段 | 用途 |
| --- | --- |
| `id`、`title`、`kind` | 稳定标识、可读名称、模式类型 |
| `categories` | `forms`、`navigation`、`feedback`、`data-display`、`overlay` 等过滤分类 |
| `aliases` | 用户可能使用的中英文名称、旧称和近义词 |
| `problem` | 这个参考解决的具体设计问题 |
| `decision_rules` | 供 AI 结合场景判断的规则，不是普遍强制答案 |
| `verify` | 落地后必须检查的交互、响应式、数据与无障碍状态 |
| `references` | 具体的官方示例、规范或跨系统对比，不是库首页 |
| `status`、`last_verified` | 索引状态与最近核对日期 |

每条 `reference` 至少包含 `name`、`url`、`role`、`focus`；可添加 `license` 和 `verified_at`。

- `implementation_example`：真实组件或交互示例；
- `accessibility_contract`：键盘、焦点、读屏等规范；
- `cross_system_comparison`：不同设计系统的案例对比；
- `source_discovery`：只用于发现更多资料的入口。

不要把未看过的页面写成已验证事实。`verified` 表示条目与链接已核对，不代表其中所有交互已逐一操作。

## `catalog.json`：来源发现索引

保留 `id`、`name`、`kind`、`categories`、`tasks`、`access`、`ingest`、`license`、`homepage`、`source`、`preview`、`status`、`last_verified`、`notes`；`aliases` 可选。

- 只在需要发现新来源、具体模式尚未覆盖时使用；
- `Unknown` 许可证不得猜成开源；
- `caution` 或 `pending_license` 的来源不批量抓取；
- 失效来源标为 `unavailable`，不继续作为推荐依据。

新增模式优先补充 `patterns.json`，不要只增加一个库名。
