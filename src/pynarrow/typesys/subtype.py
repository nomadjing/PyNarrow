"""基础类型与非空交并类型的子类型判定。"""

from .types import NEVER, IntersectionType, PrimitiveType, Type, UnionType


def is_subtype(left: Type, right: Type) -> bool:
    if left == NEVER:
        return True
    if isinstance(right, IntersectionType):
        return all(is_subtype(left, member) for member in right.members)
    if isinstance(left, UnionType):
        return all(is_subtype(member, right) for member in left.members)
    if isinstance(left, IntersectionType) and any(
        is_subtype(member, right) for member in left.members
    ):
        return True
    if isinstance(right, UnionType) and any(
        is_subtype(left, member) for member in right.members
    ):
        return True
    return bool(
        isinstance(left, PrimitiveType)
        and isinstance(right, PrimitiveType)
        and (
            right.name == "object"
            or left.name == right.name
            or left.name == "bool"
            and right.name == "int"
        )
    )
