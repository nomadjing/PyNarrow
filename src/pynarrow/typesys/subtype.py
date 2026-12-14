"""基础类型与非空交并类型的子类型判定。"""

from .types import Type, PrimitiveType, UnionType, IntersectionType
from .normalize import flatten_union, flatten_intersection


def is_subtype(left: Type, right: Type) -> bool:
    if(isinstance(right,IntersectionType)):
        return all(is_subtype(left,member) for member in flatten_intersection(right))
    if(isinstance(left,UnionType)):
        return all(is_subtype(member,right) for member in flatten_union(left))
    if(isinstance(left,IntersectionType)):
        if(any(is_subtype(member,right) for member in flatten_intersection(left))):
            return True
    if(isinstance(right,UnionType)):
        if(any(is_subtype(left,member) for member in flatten_union(right))):
            return True
    if(isinstance(left,PrimitiveType) and isinstance(right,PrimitiveType)):
        if(right.name=="object"):
            return True
        elif(left.name==right.name):
            return True
        elif(left.name=="bool" and right.name=="int"):
            return True
    return False

