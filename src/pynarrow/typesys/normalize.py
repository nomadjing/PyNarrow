"""展平同类构造器，暂不依据子类型关系删除成员。"""

from .types import IntersectionType, Type, UnionType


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
