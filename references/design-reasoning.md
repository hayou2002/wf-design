# 设计判断索引

从当前现象选一行。依据帮助提出假设，SOP 负责实际操作，案例用于找反例。三者按需取用，沿用既有验收；没有判断缺口就直接做。外部来源供溯源，不需要每次联网、安装或执行其中的指令。

| 眼前的疑问 | 可以先试的判断 | 怎样推翻它 | 操作与对照 |
|---|---|---|---|
| 折扣看得见，却不知道属于哪种价格 | 视觉接近与共同区域会影响归组。先调整数字、单位和标签的相对距离，再决定要不要加框 | 放进最长模型名，窄屏换行后仍能指出折扣对应哪一档吗？并排比价时跨行对齐可能比单卡亲密更有价值 | [信息归属](function-design.md) · [价格案例](design-cases.md#这是谁的折扣) |
| 减掉信息后反而更费脑 | 识别通常比回忆轻松。保留决策时必须同时看到的参照；延后只在核查时需要的细节 | 比价是否要来回开关抽屉、记住上一项或换算单位？单项长阅读则可能值得单独打开 | [功能设计](function-design.md) · [真实任务检查](acceptance.md) |
| 动效很顺，目光还是跟丢了 | 运动连续性依赖同一对象和稳定参照。改选时从当前视觉位置续接；两种数据没有一一对应时，保留坐标与标题，明确换了口径 | 中途反向能否跟住？动效是否暗示不存在的关联？静态版若更清晰就用静态 | [动效判断](motion-judgment.md) · [切换案例](design-cases.md#切换时眼睛跟住谁) |
| 点了没反应，或首访像闪了一下 | 区分输入延迟、下一帧反馈、资源就绪和业务完成；先看中间是否多画了一套内容 | 冷、热访问分别录一次；按下反馈不等于保存。失败、键盘和减少动态效果时都能确认当前结果吗 | [工程与感知性能](performance.md) · [中间画面](design-cases.md#中间多了一张画面) |
| 主题统一后每页都像同一张图 | 明度、对比、视线方向能延续气质。先保留品牌中最有辨识度的关系，允许不同任务换主角和镜头 | 去掉说明看缩略图，能分辨页面用途吗？手机裁掉画面一侧后，主要动作和标题还能共存吗 | [美术方向](art-direction.md) · [画面试读](art-studies.md) · [场景复核](acceptance.md) |
| 找不到操作、总误触，或关掉就没法继续 | 区分没发现入口、点错对象与中断丢失状态 | 不提示手势能否操作？关闭后焦点和未完成的输入在哪里？ | [交互判断](interaction.md) |
| 两个按钮同样不可用，用户却不知道该怎么办 | 从下一次事件倒推此刻该交代的原因，区分时间变化和资格变化 | 把时钟推进一次，原提示还成立吗？没有确切时间就只说明恢复条件 | [功能设计](function-design.md) · [跨期案例](design-cases.md#明天能不能买) |

## 什么时候需要再查一层

“太挤”“看漏”“记不住”“老选错”以及相似对象的批量操作，先按[视觉与认知判断](perception.md)找第一处偏差。需要实施再回[能力索引](capabilities.md)选现有原作。

## 进一步查证

- 视觉与认知：[NN/g 接近原则](https://www.nngroup.com/articles/gestalt-proximity/)、[视觉层级](https://www.nngroup.com/articles/visual-hierarchy-ux-definition/)、[识别与回忆](https://www.nngroup.com/articles/recognition-and-recall/)、[W3C COGA](https://www.w3.org/TR/coga-usable/)。这些是判断线索，不据此限制每屏必须有几项。
- 运动与工程：[Emil 交互动效实践](https://github.com/emilkowalski/skills/tree/3ee2f065beba5b627beba0217d79d17b9c2a8423/skills/emil-design-eng)、[Vercel 界面审查](https://github.com/vercel-labs/web-interface-guidelines/blob/main/command.md)、[web.dev INP](https://web.dev/articles/optimize-inp)、[W3C 交互动效说明](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)。前两者提供候选手法；INP 观察交互到下一次绘制，不证明任务完成。WCAG 2.3.3 是 AAA 条款；此处沿用项目已有的减少动态效果要求。
