# PyNarrow 的问题背景

## Python 的类型注解约定

PyNarrow 关注 Python 静态类型系统中的一个问题：当变量有多种可能的类型时，如何判断某一行代码对它执行的操作是否安全？

Python 允许给参数、返回值和变量添加类型注解。解释器通常不会在调用函数时强制检查这些注解。静态类型检查器可以在程序运行前读取注解，检查调用方提供的值和函数体中的操作是否符合约定。详见 [Python 类型注解文档](https://docs.python.org/zh-cn/3/library/typing.html)。

先看本项目用到的几条规则。

| 规则 | 写法 | 含义 |
| --- | --- | --- |
| 函数签名 | `def f(x: str) -> int` | 调用方应传入字符串，函数正常返回时应产生整数 |
| 子类型 | `Dog` 继承 `Animal` | 接受 `Animal` 的参数也可以接收 `Dog` 实例 |
| 并集类型 | `int \| str` | 值可以是整数，也可以是字符串 |
| 可空类型 | `str \| None` | 值可以是字符串或空值，等价于 `Optional[str]` |
| 容器类型 | `dict[str, int]` | 字典的键是字符串，值是整数 |

对并集类型执行操作时，检查器要考虑当前位置仍然可能出现的每一种类型。例如，字符串和列表都支持 `len`，所以对 `str | list[int]` 调用 `len` 是安全的。换成 `str | int` 就需要先排除整数。

## 实际应用：读取可选的配置项

假设服务从配置字典读取日志级别。用户可以省略这一项，也可以填写带空格的小写字符串。程序需要在缺省时使用默认值，在有值时统一格式。

```python
def log_level(config: dict[str, str]) -> str:
    level = config.get("LOG_LEVEL")
    if level is None:
        return "INFO"
    return level.strip().upper()
```

传入 `{}` 时，`get` 找不到键，返回 `None`，函数使用默认值 `"INFO"`。传入 `{"LOG_LEVEL": " debug "}` 时，函数返回 `"DEBUG"`。

这里有两个容易混淆的类型。字典中**已存储的值**是 `str`，但一次**查询的结果**是 `str | None`。类型注解把缺少配置项的可能性传递给了后面的代码。

## 静态检查难在哪里？

考虑对上面函数的两种分析方式。

- 如果始终把 `level` 看成 `str | None`，检查器会在 `strip()` 处报警。实际上空值路径已经返回，这是一条误报。
- 如果只根据字典的值类型认定 `level` 是 `str`，即使删掉空值判断，检查器也会放行。此时传入空字典就会触发 `AttributeError`，这是一次漏报。

要区分这两种情况，检查器需要跟踪条件排除了哪些值、哪些路径能够继续执行，以及后续操作是否会让先前的判断失效。随着条件嵌套、分支汇合和对象属性修改，这些问题会相互影响。

## 已有工具怎样处理这些问题？

[mypy](https://mypy.readthedocs.io/en/stable/type_narrowing.html) 和 [Pyright](https://github.com/microsoft/pyright/blob/main/docs/type-concepts-advanced.md#type-narrowing) 都支持根据条件和控制流缩小变量的可能类型，这个过程称为**类型收窄**（type narrowing）。上面的空值判断和提前返回就是常见用法。

- mypy 的文档用 `isinstance`、`return` 和 `raise` 等例子说明，一条路径结束后，检查器如何利用剩余路径上的信息。
- Pyright 的文档列出了可参与收窄的表达式和条件，包括局部变量、成员访问和部分下标表达式。

PyNarrow 选择较小的 Python 子集，把推导过程展示出来。给定一段函数，读者应当能从控制流图上看出每个分支排除了什么、汇合时保留了什么，以及一次调用为何可能撤销收窄。后续实验将用相同的函数对比三个工具的诊断。

下面换一个有三种输入类型的函数，逐步推导每条路径上的类型。

## 程序示例 

假设一个函数接收整数、字符串或空值。传入整数时将它加一，传入字符串时返回长度，传入空值时返回零。

[示例程序](../examples/early_return.py)只有六行。

```python
def process(x: int | str | None) -> int:
    if x is None:
        return 0
    if isinstance(x, int):
        return x + 1
    return len(x)
```

只看参数注解，`len(x)` 似乎有风险。整数和 `None` 都没有长度。可如果把三种输入分别代入，就能看出为什么最后一行是安全的。

| 输入 | 第一次判断 | 第二次判断 | 实际执行的返回语句 | 结果 |
| --- | --- | --- | --- | --- |
| `None` | 成立 | 未执行 | `return 0` | `0` |
| `7` | 不成立 | 成立 | `return x + 1` | `8` |
| `"abc"` | 不成立 | 不成立 | `return len(x)` | `3` |

只有字符串能走到最后一行。现在把第一个 `return 0` 换成 `pass`，再传入 `None`。两个条件仍会按各自的规则判断，但这次执行会继续到 `len(None)`，触发 `TypeError`。

这两版程序的参数注解完全相同。要区分它们，检查器需要回答一个更具体的问题：**沿着所有能到达当前语句的路径，变量还可能取哪些值？**

## 同一个变量在不同位置具有不同类型

把原函数画成控制流图（CFG），在每条分支上标出已知的类型信息。

```text
                   x : int | str | None
                            │
                            ▼
                        x is None
                     ┌──────┴──────┐
                   True          False
                     │             │
                     ▼             ▼
                 x : None     x : int | str
                 return 0          │
                                   ▼
                           isinstance(x, int)
                          ┌────────┴────────┐
                        True              False
                          │                 │
                          ▼                 ▼
                       x : int           x : str
                     return x + 1      return len(x)
```

图中用 `None` 简写只包含值 `None` 的类型。每个 `return` 都结束当前函数的执行，因此左边两条返回路径不会汇入最后一行。

整个函数没有给 `x` 重新赋值。变化的是检查器掌握的信息。根据程序位置区分变量类型，称为**流敏感分析**（flow-sensitive analysis）。根据条件判定的结果，为变量在不同位置的出现推导更精确的类型，是 **Occurrence Typing**（出现类型）的核心思路。

例如，检查器可以用类型环境 $Γ$ 记录某个位置上每个变量的类型。沿着输入 `"abc"` 所走的路径，环境依次变化如下。

```text
函数入口                     Γ₀ = { x ↦ int | str | None }
排除 None 后                 Γ₁ = { x ↦ int | str }
排除 int 后                  Γ₂ = { x ↦ str }
```

## 用类型格表示可能范围

在 PyNarrow 的静态类型模型中，可以把类型理解成一组可能的值。如果类型 A 的每个值都属于类型 B，就称 A 是 B 的子类型，记作 $A <: B$。例如，任何字符串都属于 `int | str`，所以 `str` 是这个并集的子类型。

下图从上到下表示从宽到窄的子类型关系。沿连线向下读，类型越来越具体。为了看清前面两次判断，只画出与示例有关的节点，省略了其他并集和中间层次。

```text
                     object
                        │
                 int | str | None
               ┌────────┴────────┐
           int | str             │
         ┌─────┴─────┐           │
        int         str         None
         │           │           │
        bool         │           │
         └───────────┼───────────┘
                   Never
```

- `object` 是这里的顶类型，范围最宽。`Any` 允许动态类型兼容，单独处理。
- `Never` 是底类型，表示空集。若一条分支要求同一个值既是 `int` 又是 `str`，这个条件在模型中无法成立。
- `bool` 位于 `int` 下方。因此 `process(True)` 会进入整数分支，返回 `2`。这也说明 `isinstance(x, int)` 和 `type(x) is int` 对子类的判断有区别。

沿图向下可以追踪前面两次收窄。第一次从三种可能缩小到 `int | str`，第二次从中排除整数，得到 `str`。沿图向上则可以找到容纳多个分支结果的公共类型。

## 条件分叉时收窄，路径汇合时合并

考虑第二个条件 `isinstance(x, int)`。此时已知类型为 $T = \mathrm{int} \cup \mathrm{str}$，判断所测试的类型为 $S = \mathrm{int}$。

| 条件结果 | 需要保留的值 | 类型运算 | 推导结果 |
| --- | --- | --- | --- |
| 真 | 同时属于 T 和 S 的值 | 交集 $T \cap S$ | `int` |
| 假 | 属于 T 但不属于 S 的值 | 差集 $T \setminus S$ | `str` |

交集表示同时满足两种类型要求的值，在类型格中对应最大下界（Meet）。PyNarrow 在内部用交集计算收窄结果。例如 `bool` 已经是 `int` 的子类型，两者的交集就是 `bool`。

差集则有表达能力上的限制。例如从 `object` 中排除所有整数后，很难用有限个已有类型列出剩余可能。此时保守地保留 `object` 会损失精度，但仍覆盖所有可能的值。

再看一个两个分支都会继续执行的例子。

```python
def measure(flag: bool) -> int:
    y: int | str
    if flag:
        y = 42
    else:
        y = "abc"
    return len(y)
```

```text
                    flag
             ┌───────┴───────┐
           True            False
             │               │
             ▼               ▼
           y = 42        y = "abc"
          y : int         y : str
             │               │
             └───────┬───────┘
                     ▼
                y : int | str
                     │
                     ▼
                return len(y)
```

汇合点必须保留两条路径的可能结果。能同时容纳 `int` 和 `str` 的最小类型是 `int | str`，这就是最小上界（Join）。此时检查器应当报告 `len(y)` 可能出错，传入 `True` 就能复现。

对比两个例子，关键在于**哪些路径能到达调用点**。在 `process` 中，整数路径已经返回。在 `measure` 中，整数路径仍然到达 `len`。

## 已经得到的类型信息能保留多久？

局部变量可以被重新赋值，对象属性还可能通过另一个引用被修改。

```python
class Box:
    value: str | None

def clear(box: Box) -> None:
    box.value = None

def size(box: Box) -> int:
    if box.value is None:
        return 0
    clear(box)
    return len(box.value)
```

假设调用 `size` 时 `box.value` 为 `"abc"`。通过空值检查后，属性的类型收窄为 `str`。随后 `clear` 把它改成了 `None`，先前的结论已经失效。

PyNarrow 计划以单个函数为分析单位。仅凭 `clear(box: Box) -> None` 这个签名，检查器无法判断调用是否修改属性。若在可能修改对象的调用后恢复属性的声明类型 `str | None`，就能发现这里的风险。若被调用的函数实际上只读取属性，同一策略也可能产生误报。这是项目计划通过严格模式和宽松模式对比的原因。

## PyNarrow 希望验证什么？

项目聚焦带类型注解的 Python 核心子集。计划用标准库 AST 解析函数，用 CFG 表示可达路径，再通过工作表算法传播类型环境。遇到循环时，检查器需要反复合并循环入口和回边的信息，直到环境稳定。

前面的例子给出了可以直接检验的目标。

| 场景 | 预期分析结果 |
| --- | --- |
| 原始 `process` | 最后一行推导出 `x: str`，允许调用 `len` |
| 把 `return 0` 换成 `pass` | 最后一行仍可能出现 `None`，报告风险 |
| `measure` 的两条路径汇合 | 保留整数路径，报告 `len(y)` 的风险 |
| `size` 在检查属性后调用 `clear` | 严格模式撤销属性收窄，报告风险 |

这些是设计目标。后续将用自动化测试和真实函数验证，并与 mypy、pyright 的诊断对比，分析各自出现误报和漏报的原因。
