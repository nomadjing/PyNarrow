"""直接构造原始节点，避免用待测的类型运算生成预期结果。"""

from pynarrow.typesys.types import IntersectionType, Type, UnionType


def union(*members: Type) -> UnionType:
    return UnionType(frozenset(members))


def intersection(*members: Type) -> IntersectionType:
    return IntersectionType(frozenset(members))
