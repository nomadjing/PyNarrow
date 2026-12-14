"""不可变的类型节点。构造节点时保留原有嵌套结构。"""

from dataclasses import dataclass


class Type:
    """被分析程序中的类型。"""


@dataclass(frozen=True)
class PrimitiveType(Type):
    name: str


INT = PrimitiveType("int")
STR = PrimitiveType("str")
FLOAT = PrimitiveType("float")
BOOL = PrimitiveType("bool")
NONE = PrimitiveType("None")
OBJECT = PrimitiveType("object")
NEVER = PrimitiveType("Never")


@dataclass(frozen=True)
class UnionType(Type):
    members: frozenset[Type]


@dataclass(frozen=True)
class IntersectionType(Type):
    members: frozenset[Type]
