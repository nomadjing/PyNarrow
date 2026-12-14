from dataclasses import FrozenInstanceError

import pytest

from pynarrow.typesys.normalize import (
    flatten_intersection,
    flatten_union,
    normalize_intersection,
    normalize_union,
)
from pynarrow.typesys.types import (
    BOOL,
    FLOAT,
    INT,
    NONE,
    OBJECT,
    STR,
    IntersectionType,
    PrimitiveType,
    Type,
    UnionType,
)


# 只构造原始节点，保留嵌套，方便单独测试展平和规范化。
def union(*members: Type) -> UnionType:
    return UnionType(frozenset(members))


def intersection(*members: Type) -> IntersectionType:
    return IntersectionType(frozenset(members))


@pytest.mark.parametrize("make", [union, intersection])
def test_representation(make):
    node = make(INT, STR, PrimitiveType("int"))
    assert isinstance(node, (UnionType, IntersectionType))
    assert node.members == frozenset({INT, STR})
    assert node == make(STR, INT)
    with pytest.raises(FrozenInstanceError):
        setattr(node, "members", frozenset())  # noqa: B010 - 测试冻结字段的运行时保护


def test_different_constructors():
    assert union(INT, BOOL) != intersection(INT, BOOL)


@pytest.mark.parametrize(
    "node, expected",
    [
        (union(union(INT, union(STR, NONE)), STR), {INT, STR, NONE}),
        (union(BOOL, INT), {BOOL, INT}),
        (union(intersection(INT, BOOL), NONE), {intersection(INT, BOOL), NONE}),
    ],
)
def test_flatten_union(node: UnionType, expected: set[Type]):
    before = node.members
    result = flatten_union(node)
    assert isinstance(result, frozenset)
    assert result == expected
    assert node.members == before


@pytest.mark.parametrize(
    "node, expected",
    [
        (
            intersection(intersection(intersection(INT, BOOL), FLOAT), INT),
            {INT, BOOL, FLOAT},
        ),
        (intersection(union(STR, INT), BOOL), {union(STR, INT), BOOL}),
    ],
)
def test_flatten_intersection(node, expected):
    result = flatten_intersection(node)
    assert isinstance(result, frozenset)
    assert result == expected


@pytest.mark.parametrize(
    "node, expected",
    [
        (union(BOOL, INT, STR), union(INT, STR)),
        (union(BOOL, INT), INT),
        (union(STR, OBJECT, BOOL), OBJECT),
        (union(INT, union(STR, NONE)), union(INT, STR, NONE)),
    ],
)
def test_normalize_union(node, expected):
    assert normalize_union(node) == expected


def test_normalize_union_keeps_one_equivalent_member():
    # 两个成员相互为子类型，遍历顺序不应导致二者都被删除。
    equivalent = intersection(INT, OBJECT)
    assert normalize_union(union(INT, equivalent)) in (INT, equivalent)


@pytest.mark.parametrize(
    "node, expected",
    [
        (intersection(BOOL, INT), BOOL),
        (intersection(STR, OBJECT), STR),
        (intersection(OBJECT, intersection(INT, BOOL)), BOOL),
        (
            intersection(union(INT, STR), union(INT, NONE)),
            intersection(union(INT, STR), union(INT, NONE)),
        ),
        (
            intersection(INT, STR, INT),
            intersection(INT, STR),
        ),
    ],
)
def test_normalize_intersection(node, expected):
    assert normalize_intersection(node) == expected
