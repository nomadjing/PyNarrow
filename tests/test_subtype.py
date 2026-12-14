import pytest

from pynarrow.typesys.subtype import is_subtype
from pynarrow.typesys.types import (
    BOOL,
    FLOAT,
    INT,
    NEVER,
    NONE,
    OBJECT,
    STR,
    PrimitiveType,
    Type,
)

from .type_nodes import intersection, union

INT_OR_STR = union(INT, STR)
BOOL_OR_STR = union(BOOL, STR)
INT_AND_BOOL = intersection(INT, BOOL)


@pytest.mark.parametrize(
    "left, right, expected",
    [
        pytest.param(NEVER, NONE, True, id="bottom-below-none"),
        pytest.param(NONE, NEVER, False, id="none-above-bottom"),
        pytest.param(PrimitiveType("int"), INT, True, id="equal-by-name"),
        pytest.param(BOOL, INT, True, id="bool-is-int"),
        pytest.param(INT, BOOL, False, id="int-not-bool"),
        pytest.param(NONE, OBJECT, True, id="none-is-object"),
        pytest.param(OBJECT, STR, False, id="object-not-str"),
        pytest.param(INT, FLOAT, False, id="no-numeric-promotion"),
        pytest.param(STR, INT, False, id="unrelated-primitives"),
    ],
)
def test_primitives(left: Type, right: Type, expected: bool) -> None:
    assert is_subtype(left, right) is expected


@pytest.mark.parametrize(
    "left, right, expected",
    [
        pytest.param(NEVER, union(INT, STR), True, id="bottom-below-union"),
        pytest.param(INT, INT_OR_STR, True, id="member-of-union"),
        pytest.param(BOOL, INT_OR_STR, True, id="subtype-of-member"),
        pytest.param(NONE, INT_OR_STR, False, id="outside-union"),
        pytest.param(INT_OR_STR, OBJECT, True, id="union-below-object"),
        pytest.param(INT_OR_STR, INT, False, id="not-all-members"),
        pytest.param(BOOL_OR_STR, INT_OR_STR, True, id="union-inclusion"),
        pytest.param(INT_OR_STR, BOOL_OR_STR, False, id="union-not-included"),
        pytest.param(union(BOOL, INT), INT, True, id="redundant-member"),
    ],
)
def test_unions(left: Type, right: Type, expected: bool) -> None:
    assert is_subtype(left, right) is expected


@pytest.mark.parametrize(
    "left, right, expected",
    [
        pytest.param(INT_AND_BOOL, BOOL, True, id="below-member"),
        pytest.param(INT_AND_BOOL, STR, False, id="unrelated-target"),
        pytest.param(BOOL, INT_AND_BOOL, True, id="meets-both"),
        pytest.param(INT, INT_AND_BOOL, False, id="misses-bool"),
        pytest.param(intersection(INT_OR_STR, INT), INT, True, id="nested-source"),
        pytest.param(BOOL, intersection(INT_OR_STR, INT), True, id="nested-target"),
        pytest.param(
            union(INT_AND_BOOL, STR), INT_OR_STR, True, id="union-of-intersection"
        ),
    ],
)
def test_intersections(left: Type, right: Type, expected: bool) -> None:
    assert is_subtype(left, right) is expected


INT_AND_OBJECT = intersection(INT, OBJECT)
BOOL_AND_OBJECT = intersection(BOOL, OBJECT)
UNION_AND_OBJECT = intersection(INT_OR_STR, OBJECT)
OVERLAP = intersection(INT_OR_STR, union(INT, NONE))


@pytest.mark.parametrize(
    "left, right, expected",
    [
        pytest.param(INT_OR_STR, INT_OR_STR, True, id="union-reflexive"),
        pytest.param(OVERLAP, OVERLAP, True, id="nested-intersection-reflexive"),
        pytest.param(
            INT_AND_OBJECT, BOOL_AND_OBJECT, False, id="shared-top-insufficient"
        ),
        pytest.param(BOOL_AND_OBJECT, INT_AND_BOOL, True, id="one-meets-both"),
        pytest.param(UNION_AND_OBJECT, INT_OR_STR, True, id="only-left-proves"),
        pytest.param(
            OVERLAP,
            union(OVERLAP, FLOAT),
            True,
            id="only-right-proves",
        ),
        pytest.param(INT_AND_BOOL, INT_OR_STR, True, id="both-prove"),
        pytest.param(INT_AND_BOOL, union(STR, NONE), False, id="neither-proves"),
        pytest.param(
            union(BOOL, INT),
            INT_AND_OBJECT,
            True,
            id="union-meets-both",
        ),
        pytest.param(
            union(INT, BOOL),
            INT_AND_BOOL,
            False,
            id="union-does-not-meet-both",
        ),
    ],
)
def test_compound_rules(left: Type, right: Type, expected: bool) -> None:
    assert is_subtype(left, right) is expected
