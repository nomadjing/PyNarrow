# PyNarrow 开发与学习进度

协作方式见 [AGENTS.md](../AGENTS.md)。本页记录当前进度，后续按实际验收结果更新。

## 当前状态

2026-12-14，项目骨架和背景文档已完成。当前命令行支持帮助和版本查询，类型检查尚未实现。

- [x] 建立 Python 包、五个模块入口和 [命令行测试](../tests/test_cli.py)。
- [x] 整理 [问题背景与类型格示例](background.md) 和 [提前返回示例](../examples/early_return.py)。
- [x] 约定手动版本管理、编程练习和文档协作方式。
- [x] 用户已初始化 Jujutsu（jj）共用工作区并完成首次提交。
- [x] 实现基础类型、并集表示与递归展平，新增 [类型测试](../tests/test_types.py)。

## 第一轮练习：交集表示与展平

已确定用独立的类型节点区分交集与并集，用不可变集合保存成员。节点保留嵌套结构，展平函数只展开同类节点。暂不处理子类型化简、互斥判断或分配律。

- [x] 用户完成 [IntersectionType](../src/pynarrow/typesys/types.py) 和 [flatten_intersection](../src/pynarrow/typesys/normalize.py)，通过代码审查与测试。
- [ ] 共同整理类型表示与展平规则，下一轮讨论子类型判断。

**验证记录**　运行 `PYTHONPATH=src python3 -m unittest discover -s tests -v`，8 项全部通过，包括交集不可变性、递归展平和交并混合嵌套。本轮验收时使用 unittest。

## 第二轮练习：子类型判定（Subtyping）

- [x] 用户实现 [is_subtype(left, right)](../src/pynarrow/typesys/subtype.py)，用 [子类型测试](../tests/test_subtype.py) 验收。输入限于现有基础类型和非空交并节点。
- 本轮采用名义子类型关系。每个类型都是自身的子类型，object 为顶类型，bool 是 int 的子类型，不引入 int 到 float 的赋值兼容规则。
- 并集作为来源时要覆盖每个成员，交集作为目标时要满足每项要求。证明某个目标并集分支成立或某个来源交集成员足够，也可得出结论。允许递归组合规则。
- 暂不推导互斥交集为空或应用分配律。返回 False 表示本轮规则无法证明。
- 验证命令为 `.venv/bin/python -m pytest -q`。原有 30 项与新增 10 项回归测试全部通过。已单独核对两条存在性规则的四种真假组合。
- [x] 用户补充第 10 条用例 `union-does-not-meet-both`。在临时副本将右侧交集的 all 改为 any 后，单独运行此项得到预期的断言失败。

## 第三轮计划：消除交并类型的冗余成员

- 已将 [类型测试](../tests/test_types.py) 改为 pytest 参数表，使用 union(...) 和 intersection(...) 构造节点。
- 修正展平后，`.venv/bin/python -m pytest -q` 全部 51 项通过。第 10 条用例覆盖重复成员，交集的结构不同但语义等价成员已单独验证，尚未加入回归测试。

从 `bool | int` 和 `bool & int` 开始，用子类型关系决定保留哪个成员，再考虑单成员化简和结构不同但相互为子类型的情况。

## 第四轮练习：底类型与互斥判定

- [x] 用 `PrimitiveType("Never")` 表示底类型，补充子类型规则。底类型没有取值，与只含空值的 None 不同。
- [ ] TODO 1，在 [disjoint.py](../src/pynarrow/typesys/disjoint.py) 实现对称、保守的互斥判定。只处理已定义的基础类型与非空交并节点。
- [ ] TODO 2，在 [normalize.py](../src/pynarrow/typesys/normalize.py) 让含互斥成员对的交集化简为 NEVER。暂不要求判断所有多元空交集。
- [ ] 在 [test_types.py](../tests/test_types.py) 补第 10 条用例，解释混合交并时的规则优先级。
- 初始验证 `.venv/bin/python -m pytest -q`，51 项通过，7 项等待互斥判定，2 项等待交集化简。含用户用例的验收目标为 61 项通过。

## 阶段目标

| 阶段 | 可核对的成果 |
| --- | --- |
| 类型系统 | 覆盖子类型、交并、差集和规范化的测试，说明无法精确表示差集时的处理 |
| 前端与控制流图 | 能看出示例中两次条件判断的真假边和提前返回路径 |
| 期中原型（12 月 17 日 23:59 前） | 推导出最后一行的 `x` 为 `str`，能发现删去空值保护后的风险，至少 15 个端到端用例 |
| 完整检查器 | 支持复合谓词、循环、重赋值、属性失效和 TypeIs，至少 40 个自动化用例 |
| 对比实验与报告 | 在 15～20 个真实函数上与 mypy、Pyright 对比，记录人工判定依据、局限与复现步骤 |
