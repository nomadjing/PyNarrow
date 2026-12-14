"""交并类型的展平与规范化。"""

from .disjoint import is_disjoint
from .subtype import is_subtype
from .types import NEVER, IntersectionType, Type, UnionType


def flatten_union(t: UnionType) -> frozenset[Type]:
    members: set[Type] = set()
    for member in t.members:
        if isinstance(member, UnionType):
            members.update(flatten_union(member))
        else:
            members.add(member)
    return frozenset(members)


def flatten_intersection(t: IntersectionType) -> frozenset[Type]:
    members: set[Type] = set()
    for member in t.members:
        if isinstance(member, IntersectionType):
            members.update(flatten_intersection(member))
        else:
            members.add(member)
    return frozenset(members)


def normalize_union(t: UnionType) -> Type:
    members = flatten_union(t)
    removed_members = set()
    for member in members:
        for other_member in members:
            if other_member in removed_members:
                continue
            if member != other_member and is_subtype(member, other_member):
                removed_members.add(member)
    normalized_members = members - removed_members
    if len(normalized_members) == 1:
        return next(iter(normalized_members))
    return UnionType(normalized_members)


def normalize_intersection(t: IntersectionType) -> Type:
    members = flatten_intersection(t)
    # TODO 2：若能证明成员中存在互斥的一对，整个交集应化简为 NEVER。
    removed_members = set()
    for member in members:
        for other_member in members:
            if other_member in removed_members:
                continue
            if is_disjoint(member, other_member):
                return NEVER
            if member != other_member and is_subtype(other_member, member):
                removed_members.add(member)
    normalized_members = members - removed_members
    if len(normalized_members) == 1:
        return next(iter(normalized_members))
    return IntersectionType(normalized_members)
