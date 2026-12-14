# PyNarrow 类型系统

## 1. 类型语法

PyNarrow 的核心类型语言由基础类型、有限并集类型（union type）和有限交集类型（intersection type）构成。设 $P$ 表示基础类型，$T$ 表示任意类型。抽象语法定义如下。

$$
\begin{aligned}
P &::= \mathrm{bool} \mid \mathrm{int} \mid \mathrm{str} \mid \mathrm{float}
       \mid \mathrm{None} \mid \top \mid \bot \\
T &::= P \mid T \cup T \mid T \cap T
\end{aligned}
$$

$\top$ 表示顶类型 `object`，$\bot$ 表示底类型 `Never`。下文用 $A,B,C$ 表示任意类型，用 $P,Q$ 表示基础类型。$\bigcup_i A_i$ 和 $\bigcap_i A_i$ 的下标均取自有限非空集合。

[types.py](../src/pynarrow/typesys/types.py) 使用冻结的数据类表示类型节点。语法中的二元构造器在实现中推广为多元构造器。

| 语法 | 节点 | 字段 |
|---|---|---|
| $P$ | `PrimitiveType` | `name: str` |
| $\bigcup_i A_i$ | `UnionType` | `members: frozenset[Type]` |
| $\bigcap_i A_i$ | `IntersectionType` | `members: frozenset[Type]` |

`UnionType` 与 `IntersectionType` 是检查器的内部表示。本文的交集符号不涉及 Python 源码中的按位与操作。

## 2. 集合语义

### 2.1 类型解释

设 $V$ 为值域，$\mathcal{T}$ 为所有有限类型树的集合。类型解释函数 $\mathcal{V} : \mathcal{T} \to \mathcal{P}(V)$ 将类型映射为其允许的值集合。

$$
\begin{aligned}
\mathcal{V}(\top) &= V \\
\mathcal{V}(\bot) &= \varnothing \\
\mathcal{V}(\mathrm{None}) &= \{\mathtt{None}\} \\
\mathcal{V}(A \cup B) &= \mathcal{V}(A) \cup \mathcal{V}(B) \\
\mathcal{V}(A \cap B) &= \mathcal{V}(A) \cap \mathcal{V}(B)
\end{aligned}
$$

其余基础类型按单继承名义类型模型解释。布尔值属于整数，`int`、`str`、`float` 和 `None` 的值集两两不交。当前模型不包含整数向浮点数的赋值兼容规则。

### 2.2 子类型、等价与互斥

分别用 $\leq$、$\equiv$ 和 $\perp$ 表示语义子类型、类型等价和类型互斥。

$$
\begin{aligned}
A \leq B &\iff \mathcal{V}(A) \subseteq \mathcal{V}(B) \\
A \equiv B &\iff A \leq B \land B \leq A \\
A \perp B &\iff \mathcal{V}(A) \cap \mathcal{V}(B) = \varnothing
\end{aligned}
$$

子类型关系在语法节点上构成预序，按语义等价取商后形成偏序。该偏序具有顶、底、二元并和二元交，构成有界格（bounded lattice）。以下为基础类型之间的偏序，越靠下的类型取值范围越小。

```text
                  object
          ┌─────┬────┴───┬─────┐
         int   str     float  None
          │     │        │     │
         bool   │        │     │
          └─────┴────┬───┴─────┘
                   Never
```

结构相等由节点类别及字段决定。语义等价允许不同的节点结构，因此结构相等是语义等价的充分条件。

## 3. 子类型判定

记 $\vdash A <: B$ 为 [is_subtype](../src/pynarrow/typesys/subtype.py) 能够推导出 $A$ 是 $B$ 的子类型。推导规则的横线上方为前提，下方为结论。无前提的规则为公理。

### 3.1 基础规则

$$
\frac{}{\vdash P <: P}\;(\mathrm{S\!-\!Refl})
\qquad
\frac{}{\vdash \bot <: A}\;(\mathrm{S\!-\!Bot})
$$

$$
\frac{}{\vdash P <: \top}\;(\mathrm{S\!-\!Top})
\qquad
\frac{}{\vdash \mathrm{bool} <: \mathrm{int}}\;(\mathrm{S\!-\!Bool})
$$

自反性与顶类型规则在基础节点上直接判定，复合类型通过下述结构规则递归判定。语义子类型具有传递性，算法不搜索任意中间类型。

### 3.2 并集规则

$$
\frac{\forall i \in I,\ \vdash A_i <: B}
     {\vdash \bigcup_{i\in I} A_i <: B}
\;(\mathrm{S\!-\!UnionL})
$$

$$
\frac{j \in J \qquad \vdash A <: B_j}
     {\vdash A <: \bigcup_{j\in J} B_j}
\;(\mathrm{S\!-\!UnionR})
$$

左侧并集要求所有来源都满足目标约束。右侧并集允许选择一个能够覆盖来源的目标成员。

### 3.3 交集规则

$$
\frac{i \in I \qquad \vdash A_i <: B}
     {\vdash \bigcap_{i\in I} A_i <: B}
\;(\mathrm{S\!-\!InterL})
$$

$$
\frac{\forall j \in J,\ \vdash A <: B_j}
     {\vdash A <: \bigcap_{j\in J} B_j}
\;(\mathrm{S\!-\!InterR})
$$

左侧交集的任一约束足以推出目标时，整个交集满足目标。右侧交集要求来源满足每项约束。

### 3.4 证明搜索顺序

实现优先处理右侧交集与左侧并集，对应 `all`。两个基础类型并集之间的判定由此得到如下量词顺序。

$$
\forall i \in I,\ \exists j \in J,\ \vdash A_i <: B_j
$$

左侧交集与右侧并集对应 `any`。两者同时适用时，任一推导成功即可返回 `True`。第一条路径失败后仍需尝试另一条路径。

每次递归至少将一个操作数替换为严格子节点，因此有限类型树上的判定终止。算法返回 `False` 表示当前规则未能建立推导。实现尚未通过完整的分配律化简判定所有语义包含关系。

## 4. 类型互斥判定

记 $\vdash A \mathrel{\#} B$ 为 [is_disjoint](../src/pynarrow/typesys/disjoint.py) 能够证明 $A \perp B$。互斥判定具有对称性。以下各规则均包含交换左右操作数后的对称形式。

### 4.1 底类型与基础类型

$$
\frac{}{\vdash \bot \mathrel{\#} A}
\;(\mathrm{D\!-\!Bot})
$$

$$
\frac{P,Q \ne \bot \qquad P \not\leq Q \qquad Q \not\leq P}
     {\vdash P \mathrel{\#} Q}
\;(\mathrm{D\!-\!Prim})
$$

第二条规则依赖于非空基础类型的单继承模型。对一般复合类型，双向均无包含关系不能推出互斥。底类型与自身互斥，`None` 与自身有共同值。

### 4.2 复合类型

$$
\frac{\forall i \in I,\ \vdash A_i \mathrel{\#} B}
     {\vdash \bigcup_{i\in I} A_i \mathrel{\#} B}
\;(\mathrm{D\!-\!Union})
$$

$$
\frac{i \in I \qquad \vdash A_i \mathrel{\#} B}
     {\vdash \bigcap_{i\in I} A_i \mathrel{\#} B}
\;(\mathrm{D\!-\!Inter})
$$

算法优先展开并集，使不同的并集成员可以分别使用不同的互斥证据。交集规则给出充分条件。证明失败时，调用方应保留该路径的可达可能性。

## 5. 规范化

[normalize.py](../src/pynarrow/typesys/normalize.py) 对非空成员集合执行同类展平、冗余消除和单成员化简。记 $N_{\cup}(S)$、$N_{\cap}(S)$ 为两个规范化函数，要求它们保持输入的值集合。

### 5.1 结构规则

对 $\circ \in \{\cup,\cap\}$，以下等式按语义等价理解。

$$
\begin{aligned}
A \circ B &\equiv B \circ A \\
A \circ A &\equiv A \\
A \circ (B \circ C) &\equiv (A \circ B) \circ C
\end{aligned}
$$

`frozenset` 实现成员无序和结构去重。`flatten_union` 与 `flatten_intersection` 依据结合律递归展开相同构造器，保留异类子树。展平函数返回成员集合，规范化函数返回类型节点。

### 5.2 化简规则

$$
\frac{\vdash A <: B}{A \cup B \rightsquigarrow B}
\;(\mathrm{N\!-\!Union})
\qquad
\frac{\vdash A <: B}{A \cap B \rightsquigarrow A}
\;(\mathrm{N\!-\!Inter})
$$

$$
\frac{\vdash A \mathrel{\#} B}{A \cap B \rightsquigarrow \bot}
\;(\mathrm{N\!-\!Empty})
\qquad
\frac{}{N_{\circ}(\{A\}) \rightsquigarrow A}
\;(\mathrm{N\!-\!Single})
$$

对于多元节点，规则作用于成员对。已删除的成员不再作为删除其他成员的依据，避免相互为子类型的节点被全部删除。保留的代表可能随遍历顺序变化，因此当前规范化不保证语义等价的类型具有唯一结构。

互斥成员对足以证明交集为空，但所有成员两两相交仍不能保证整个交集非空。当前实现未进行完整的析取范式（disjunctive normal form，DNF）转换。

## 6. 类型格运算与保守差集

### 6.1 最小上界与最大下界

[operations.py](../src/pynarrow/typesys/operations.py) 中的 `join` 和 `meet` 分别实现最小上界（least upper bound）和最大下界（greatest lower bound）。

$$
\begin{aligned}
A \sqcup B &= N_{\cup}(\{A,B\}) \\
A \sqcap B &= N_{\cap}(\{A,B\})
\end{aligned}
$$

这两个运算在语义偏序上满足以下刻画。

$$
\begin{aligned}
A \sqcup B \leq C &\iff A \leq C \land B \leq C \\
C \leq A \sqcap B &\iff C \leq A \land C \leq B
\end{aligned}
$$

### 6.2 差集的近似条件

记 $D(A,B)$ 为 `difference(A, B)` 的返回类型。类型语言尚未引入一般否定类型，差集运算采用保守上近似，目标约束如下。

$$
\mathcal{V}(A) \setminus \mathcal{V}(B)
\subseteq \mathcal{V}(D(A,B))
\subseteq \mathcal{V}(A)
$$

左侧包含关系保证保留所有满足否定条件的值，右侧包含关系保证结果不扩大来源的取值范围。

### 6.3 差集的递归定义

优先应用完全排除规则。

$$
\frac{\vdash A <: B}{D(A,B)=\bot}
\;(\mathrm{Diff\!-\!Sub})
$$

若无法建立该推导，按以下顺序匹配。左侧复合类型保持构造器，右侧复合类型依据德摩根律交换构造器。

$$
\begin{aligned}
D\left(\bigcup_i A_i,B\right) &= N_{\cup}(\{D(A_i,B)\mid i\in I\}) \\
D\left(\bigcap_i A_i,B\right) &= N_{\cap}(\{D(A_i,B)\mid i\in I\}) \\
D\left(A,\bigcup_j B_j\right) &= N_{\cap}(\{D(A,B_j)\mid j\in J\}) \\
D\left(A,\bigcap_j B_j\right) &= N_{\cup}(\{D(A,B_j)\mid j\in J\})
\end{aligned}
$$

双方均为基础类型且完全排除规则不适用时，$D(P,Q)=P$。若两者互斥，该结果精确。若 $Q$ 是 $P$ 的真子类型，保留 $P$ 可能引入额外取值。

## 7. 流敏感分析的接口

设 $\Gamma$ 为变量到类型的映射，$\Gamma[x\mapsto A]$ 表示仅更新变量 $x$ 的类型。对于测试变量是否属于类型 $T$ 的条件，正负分支的预期环境如下。

$$
\begin{aligned}
\Gamma^{+} &= \Gamma[x\mapsto \Gamma(x)\sqcap T] \\
\Gamma^{-} &= \Gamma[x\mapsto D(\Gamma(x),T)]
\end{aligned}
$$

对定义域相同的两个可达环境，汇合按变量逐点计算。

$$
(\Gamma_1 \sqcup \Gamma_2)(x) = \Gamma_1(x)\sqcup\Gamma_2(x)
$$

以上公式是后续控制流分析的接口约定。

## 8. 验证范围

| 测试文件 | 验证内容 |
|---|---|
| [test_types.py](../tests/test_types.py) | 类型表示、展平、冗余消除、互斥判定与对称性 |
| [test_subtype.py](../tests/test_subtype.py) | 基础规则、交并组合、量词顺序与证明路径 |
| [test_operations.py](../tests/test_operations.py) | 格运算、差集边界、独立有限值域上的语义检查 |
