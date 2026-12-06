---
name: design-reference-library
description: "需要查找设计参考时使用：AI 按用户的具体问题检索组件、交互模式、设计系统或视觉方向，返回少量有相关度的具体示例、适用规则和待验收状态。用于组件对比、后台界面模式和参考库维护；不向用户展示整个目录，不替代项目现有设计体系或 oil-ui-pro 的设计判断。"
license: MIT
metadata:
  version: "0.2.0"
---

# Design Reference Library

这是 AI 的检索工具，不是交给用户浏览的素材网站。

用户只应看到与当前任务最相关的少量参考、选择理由和必要的真实预览；不要转交库名列表、整份 JSON 或目录页。

## 检索

先把用户的话保留为一个具体问题，再运行：

```bash
py -3 <skill-root>/scripts/search_references.py "抽屉和弹窗怎么选" --json --limit 2
py -3 <skill-root>/scripts/search_references.py "数据表格 筛选 批量操作" --json
```

先按 `category`、`kind` 等已知条件过滤，再按关键词匹配；只有关键词没有命中时，才尝试 `catalog.json` 的来源索引。不要因为来源索引存在就绕过一个明确命中的具体模式。输出分为：

- `match_type=pattern`：具体设计模式，含选择规则、验收点和对应的官方参考；
- `match_type=source`：只找到候选来源，AI 还需进入该来源检索具体内容；
- `match_type=none`：没有可靠匹配，不编造结果；可换用用户任务、组件英文名或交互状态再查。

可使用 `--kind`、`--category`、`--status` 过滤。`--limit` 默认 3；不要为了“全面”把不相关结果交给用户。

## 从结果到回答

1. 结合用户场景选择最相关的 1–2 条，不机械展示全部分数或所有别名。
2. 打开选中参考的官方示例或文档，核实与当前问题有关的部分；需要实际画面时，使用真实截图，而不是 AI 编造。
3. 用用户语言回答“推荐什么、为什么、需要验证什么”，并给具体参考链接。
4. 没有核实的页面、交互、数据或预览，明确标为未验证。结构性建议不能冒充已验证的事实。
5. 项目已有设计体系时，先沿用；本库只补足未知模式或提供对比，不引发无关换肤。

例如用户问“表格怎么做批量操作”，不应只回答“参考 Ant Design”。应返回表格筛选、选择范围、批量动作、执行中与部分失败等关键点，以及对应的具体示例。

## 使用边界

- 参考结构和决策依据，不复制品牌、专有素材或整页设计。
- 许可证不明或标记 `reference_only` 的内容，只阅读并链接，不批量抓取或镜像。
- 具体模式优先于来源目录；官方示例与无障碍规范优先于二手文章。
- 视觉灵感、项目导览、B 站经验和多 Agent 派遣不属于本检索契约，分别由对应工作流处理。

## 扩充索引

新增具体问题时，编辑 `patterns.json`：记录问题、别名、选择规则、验收点、具体参考、许可证和核对日期。来源发现入口才放入 `catalog.json`。

新增来源时先查官方/社区的 CLI、Skill、MCP、API、机器可读文档和成熟开源库，再决定是否只写薄适配器。不要默认自己写爬虫。适配器登记在 `adapters.json`；已完成 Ant Design 单源试点见 [Ant Design 试点](references/ant-design-pilot.md)。

```bash
py -3 <skill-root>/scripts/ant_design.py sync --from-cache
py -3 <skill-root>/scripts/ant_design.py query "表格 批量操作" --json
py -3 <skill-root>/scripts/ant_design.py verify
```

字段与更新方式见 [目录字段](references/catalog-schema.md)，来源限制见 [来源与边界](references/sources.md)，获取方式见 [适配指南](references/adapters.md)。

```bash
py -3 <skill-root>/scripts/check_catalog.py --json
```

校验通过后，用一条真实用户问题验证：结果必须是具体参考，而不是泛泛的库名。
