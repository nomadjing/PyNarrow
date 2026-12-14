"""分支收窄与路径汇合使用的二元类型运算。"""

from .normalize import normalize_intersection, normalize_union
from .subtype import is_subtype
from .types import NEVER, IntersectionType, Type, UnionType


def join(left: Type, right: Type) -> Type:
    """返回两条可达路径汇合后的最小上界。"""
    return normalize_union(UnionType(frozenset({left, right})))


def meet(left: Type, right: Type) -> Type:
    """返回同时满足两项约束的最大下界。"""
    return normalize_intersection(IntersectionType(frozenset({left, right})))


def difference(source: Type, excluded: Type) -> Type:
    """排除指定类型。无法精确表达剩余部分时，保守保留它的上界。"""
    if is_subtype(source, excluded):
        return NEVER

    # 差集对左侧的并、交都满足分配律，保留原来的组合方式。
    if isinstance(source, UnionType):
        parts = frozenset(difference(member, excluded) for member in source.members)
        return normalize_union(UnionType(parts))
    if isinstance(source, IntersectionType):
        parts = frozenset(difference(member, excluded) for member in source.members)
        return normalize_intersection(IntersectionType(parts))

    # 右侧被取补，按德摩根律交换并与交。
    if isinstance(excluded, UnionType):
        parts = frozenset(difference(source, member) for member in excluded.members)
        return normalize_intersection(IntersectionType(parts))
    if isinstance(excluded, IntersectionType):
        parts = frozenset(difference(source, member) for member in excluded.members)
        return normalize_union(UnionType(parts))

    # 互斥时原类型就是精确结果；例如 int 排除 bool 时只能保守保留 int。
    return source
