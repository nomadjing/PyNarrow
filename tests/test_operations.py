import pytest

from pynarrow.typesys.operations import difference, join, meet
from pynarrow.typesys.types import (
    BOOL,
    FLOAT,
    INT,
    NEVER,
    NONE,
    OBJECT,
    STR,
    IntersectionType,
    Type,
    UnionType,
)

from .type_nodes import intersection, union

INT_OR_STR = union(INT, STR)
INPUT = union(INT, STR, NONE)
OVERLAP = intersection(INT_OR_STR, union(INT, NONE))


@pytest.mark.parametrize(
    "left, right, expected",
    [
        pytest.param(INT, STR, INT_OR_STR, id="merge-paths"),
        pytest.param(INT_OR_STR, NONE, INPUT, id="flatten-composite"),
        pytest.param(BOOL, INT, INT, id="merge-subtype"),
        pytest.param(NEVER, INT_OR_STR, INT_OR_STR, id="unreachable-path"),
    ],
)
def test_join(left: Type, right: Type, expected: Type) -> None:
    assert join(left, right) == expected
    assert join(right, left) == expected


@pytest.mark.parametrize(
    "left, right, expected",
    [
        pytest.param(INT_OR_STR, INT, INT, id="isinstance-true"),
        pytest.param(BOOL, INT, BOOL, id="narrower-subtype"),
        pytest.param(INT_OR_STR, NONE, NEVER, id="impossible-branch"),
    ],
)
def test_meet(left: Type, right: Type, expected: Type) -> None:
    assert meet(left, right) == expected
    assert meet(right, left) == expected


def test_overlapping_unions() -> None:
    overlap = meet(INT_OR_STR, join(INT, NONE))
    assert overlap != NEVER
    assert meet(overlap, INT) == INT


@pytest.mark.parametrize(
    "source, excluded, expected",
    [
        pytest.param(INPUT, NONE, INT_OR_STR, id="exclude-none"),
        pytest.param(INPUT, INT_OR_STR, NONE, id="exclude-union"),
        pytest.param(
            INPUT,
            OVERLAP,
            union(STR, NONE),
            id="exclude-overlap",
        ),
        pytest.param(INT, BOOL, INT, id="exclude-proper-subtype"),
        pytest.param(NEVER, INPUT, NEVER, id="empty-source"),
        pytest.param(INT_OR_STR, INT, STR, id="isinstance-false"),
        pytest.param(OBJECT, INT, OBJECT, id="conservative-remainder"),
        pytest.param(INT, OBJECT, NEVER, id="exclude-supertype"),
        pytest.param(INT_OR_STR, OBJECT, NEVER, id="remove-all-members"),
        pytest.param(
            union(INT_OR_STR, NONE),
            INT,
            union(STR, NONE),
            id="nested-source",
        ),
    ],
)
def test_difference(source: Type, excluded: Type, expected: Type) -> None:
    assert difference(source, excluded) == expected


# 运算性质：用独立的有限值域检查类型运算。
# 每个标签代表一类值，区分布尔值与其余整数，以及其他 object 实例。
UNIVERSE = {"bool", "other-int", "float", "str", "none", "other-object"}
VALUES = {
    NEVER: set(),
    BOOL: {"bool"},
    INT: {"bool", "other-int"},
    FLOAT: {"float"},
    STR: {"str"},
    NONE: {"none"},
    OBJECT: UNIVERSE,
}


def values(t: Type) -> set[str]:
    if isinstance(t, UnionType):
        return set().union(*(values(member) for member in t.members))
    if isinstance(t, IntersectionType):
        return UNIVERSE.intersection(*(values(member) for member in t.members))
    return VALUES[t]


@pytest.mark.parametrize(
    "left, right",
    [
        pytest.param(BOOL, INT, id="subtype"),
        pytest.param(INT, FLOAT, id="disjoint"),
        pytest.param(NEVER, OBJECT, id="bottom-and-top"),
        pytest.param(BOOL, INT_OR_STR, id="primitive-union"),
        pytest.param(BOOL, OVERLAP, id="primitive-intersection"),
        pytest.param(INT_OR_STR, INT, id="union-primitive"),
        pytest.param(INT_OR_STR, INT_OR_STR, id="union-idempotent"),
        pytest.param(INT_OR_STR, union(STR, NONE), id="partial-overlap"),
        pytest.param(INT_OR_STR, OVERLAP, id="union-intersection"),
        pytest.param(OVERLAP, INT, id="intersection-primitive"),
        pytest.param(OVERLAP, INT_OR_STR, id="intersection-union"),
        pytest.param(OVERLAP, OVERLAP, id="intersection-idempotent"),
        pytest.param(union(INT), union(NEVER, BOOL, INT), id="singleton-and-redundant"),
    ],
)
def test_join_and_meet_values(left: Type, right: Type) -> None:
    assert values(join(left, right)) == values(left) | values(right)
    assert values(meet(left, right)) == values(left) & values(right)


@pytest.mark.parametrize(
    "source, excluded",
    [
        pytest.param(NEVER, NONE, id="empty-source"),
        pytest.param(NONE, NEVER, id="empty-exclusion"),
        pytest.param(BOOL, INT, id="subtype-removed"),
        pytest.param(INT, BOOL, id="non-bool-integers"),
        pytest.param(OBJECT, INT, id="object-remainder"),
        pytest.param(STR, FLOAT, id="disjoint-primitives"),
        pytest.param(INT, INT_OR_STR, id="primitive-minus-union"),
        pytest.param(INT, OVERLAP, id="primitive-minus-intersection"),
        pytest.param(union(INT, BOOL, NEVER), INT, id="remove-redundant-union"),
        pytest.param(union(INT_OR_STR, NONE), INT, id="nested-source"),
        pytest.param(INT_OR_STR, union(STR, NONE), id="partially-overlapping-unions"),
        pytest.param(INT_OR_STR, OVERLAP, id="union-minus-intersection"),
        pytest.param(intersection(INT, BOOL), STR, id="raw-intersection"),
        pytest.param(OVERLAP, NEVER, id="preserve-overlap"),
        pytest.param(OVERLAP, BOOL, id="overlap-minus-subtype"),
        pytest.param(OVERLAP, union(STR, NONE), id="intersection-minus-union"),
        pytest.param(OVERLAP, OVERLAP, id="subtract-self"),
        pytest.param(union(OVERLAP, NONE), INT_OR_STR, id="nested-intersection"),
    ],
)
def test_difference_values(source: Type, excluded: Type) -> None:
    before = values(source)
    exact = before - values(excluded)
    result = difference(source, excluded)
    actual = values(result)
    assert exact <= actual <= before

    # 这些用例中只有以下两类余集无法精确表示。
    if "other-object" in exact:
        assert actual == UNIVERSE
    elif "other-int" in exact:
        assert actual == exact | {"bool"}
    else:
        assert actual == exact
    if not exact:
        assert result == NEVER
