from collections.abc import Callable
from dataclasses import FrozenInstanceError

import pytest

from pynarrow.typesys.disjoint import is_disjoint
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
    NEVER,
    NONE,
    OBJECT,
    STR,
    IntersectionType,
    PrimitiveType,
    Type,
    UnionType,
)

from .type_nodes import intersection, union


@pytest.mark.parametrize(
    "make",
    [pytest.param(union, id="union"), pytest.param(intersection, id="intersection")],
)
def test_representation(make: Callable[..., UnionType | IntersectionType]) -> None:
    node = make(INT, STR, PrimitiveType("int"))
    assert isinstance(node, (UnionType, IntersectionType))
    assert node.members == frozenset({INT, STR})
    assert node == make(STR, INT)
    with pytest.raises(FrozenInstanceError):
        setattr(node, "members", frozenset())  # noqa: B010 - 测试冻结字段的运行时保护


def test_different_constructors() -> None:
    assert union(INT, BOOL) != intersection(INT, BOOL)


@pytest.mark.parametrize(
    "node, expected",
    [
        pytest.param(
            union(union(INT, union(STR, NONE)), STR),
            {INT, STR, NONE},
            id="nested-duplicate",
        ),
        pytest.param(union(BOOL, INT), {BOOL, INT}, id="preserve-subtypes"),
        pytest.param(
            union(intersection(INT, BOOL), NONE),
            {intersection(INT, BOOL), NONE},
            id="preserve-intersection",
        ),
    ],
)
def test_flatten_union(node: UnionType, expected: set[Type]) -> None:
    before = node.members
    result = flatten_union(node)
    assert isinstance(result, frozenset)
    assert result == expected
    assert node.members == before


@pytest.mark.parametrize(
    "node, expected",
    [
        pytest.param(
            intersection(intersection(intersection(INT, BOOL), FLOAT), INT),
            {INT, BOOL, FLOAT},
            id="nested-duplicate",
        ),
        pytest.param(
            intersection(union(STR, INT), BOOL),
            {union(STR, INT), BOOL},
            id="preserve-union",
        ),
    ],
)
def test_flatten_intersection(node: IntersectionType, expected: set[Type]) -> None:
    result = flatten_intersection(node)
    assert isinstance(result, frozenset)
    assert result == expected


@pytest.mark.parametrize(
    "node, expected",
    [
        pytest.param(union(INT, NEVER), INT, id="bottom"),
        pytest.param(union(BOOL, INT, STR), union(INT, STR), id="remove-subtype"),
        pytest.param(union(BOOL, INT), INT, id="collapse-singleton"),
        pytest.param(union(STR, OBJECT, BOOL), OBJECT, id="top-absorbs"),
        pytest.param(
            union(INT, union(STR, NONE)), union(INT, STR, NONE), id="flatten-nested"
        ),
    ],
)
def test_normalize_union(node: UnionType, expected: Type) -> None:
    assert normalize_union(node) == expected


def test_normalize_union_keeps_one_equivalent_member() -> None:
    # 两个成员相互为子类型，遍历顺序不应导致二者都被删除。
    equivalent = intersection(INT, OBJECT)
    assert normalize_union(union(INT, equivalent)) in (INT, equivalent)


@pytest.mark.parametrize(
    "node, expected",
    [
        pytest.param(intersection(INT, NEVER), NEVER, id="bottom"),
        pytest.param(intersection(BOOL, INT), BOOL, id="keep-subtype"),
        pytest.param(intersection(STR, OBJECT), STR, id="remove-top"),
        pytest.param(
            intersection(OBJECT, intersection(INT, BOOL)),
            BOOL,
            id="flatten-before-pruning",
        ),
        pytest.param(
            intersection(union(INT, STR), union(INT, NONE)),
            intersection(union(INT, STR), union(INT, NONE)),
            id="preserve-overlap",
        ),
        pytest.param(intersection(INT, STR, INT), NEVER, id="disjoint-with-duplicate"),
    ],
)
def test_normalize_intersection(node: IntersectionType, expected: Type) -> None:
    assert normalize_intersection(node) == expected


@pytest.mark.parametrize(
    "left, right, expected",
    [
        pytest.param(NONE, OBJECT, False, id="none-is-an-object"),
        pytest.param(NONE, NONE, False, id="none-self"),
        pytest.param(NEVER, INT, True, id="empty-vs-int"),
        pytest.param(NEVER, OBJECT, True, id="empty-vs-object"),
        pytest.param(union(INT, NONE), union(STR, NONE), False, id="shared-none"),
        pytest.param(
            intersection(union(INT, STR), union(INT, NONE)),
            union(STR, NONE),
            True,
            id="union-before-intersection",
        ),
        pytest.param(NEVER, NEVER, True, id="empty-self"),
        pytest.param(NEVER, NONE, True, id="empty-vs-none"),
        pytest.param(INT, STR, True, id="unrelated-primitives"),
        pytest.param(BOOL, INT, False, id="subtype-overlap"),
        pytest.param(union(INT, STR), union(INT, NONE), False, id="shared-int"),
        pytest.param(union(INT, STR), NONE, True, id="all-disjoint"),
        pytest.param(intersection(OBJECT, INT), STR, True, id="one-disjoint"),
        pytest.param(
            intersection(union(INT, STR), union(INT, NONE)),
            union(INT, STR),
            False,
            id="intersection-of-unions",
        ),
    ],
)
def test_disjoint(left: Type, right: Type, expected: bool) -> None:
    assert is_disjoint(left, right) is expected
    assert is_disjoint(right, left) is expected


def test_normalize_disjoint_pair() -> None:
    assert normalize_intersection(intersection(OBJECT, union(INT, STR), NONE)) == NEVER


def test_normalize_intersection_keeps_one_equivalent_member() -> None:
    equivalent = union(INT, BOOL)
    assert normalize_intersection(intersection(INT, equivalent)) in (INT, equivalent)
