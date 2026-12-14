"""类型互斥判定。"""

from .subtype import is_subtype
from .types import NEVER, IntersectionType, PrimitiveType, Type, UnionType


def is_disjoint(left: Type, right: Type) -> bool:
    """仅在能证明两者没有共同取值时返回 True。交换参数不应改变结果。"""
    # TODO 1：处理底类型、基础类型和非空交并类型。
    if left == NEVER or right == NEVER:
        return True

    if isinstance(left, PrimitiveType) and isinstance(right, PrimitiveType):
        return is_subtype(left, right) is False and is_subtype(right, left) is False

    if isinstance(left, UnionType):
        return all(is_disjoint(member, right) for member in left.members)

    if isinstance(right, UnionType):
        return all(is_disjoint(left, member) for member in right.members)

    if isinstance(left, IntersectionType) and any(
        is_disjoint(member, right) for member in left.members
    ):
        return True

    return isinstance(right, IntersectionType) and any(
        is_disjoint(left, member) for member in right.members
    )
