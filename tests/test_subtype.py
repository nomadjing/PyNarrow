import pytest

from pynarrow.typesys.subtype import is_subtype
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

INT_OR_STR = UnionType(frozenset({INT, STR}))
BOOL_OR_STR = UnionType(frozenset({BOOL, STR}))
INT_AND_BOOL = IntersectionType(frozenset({INT, BOOL}))


@pytest.mark.parametrize(
    "left, right, expected",
    [
        (PrimitiveType("int"), INT, True),
        (BOOL, INT, True),
        (INT, BOOL, False),
        (NONE, OBJECT, True),
        (OBJECT, STR, False),
        (INT, FLOAT, False),
        (STR, INT, False),
    ],
)
def test_primitives(left: Type, right: Type, expected: bool):
    assert is_subtype(left, right) is expected


@pytest.mark.parametrize(
    "left, right, expected",
    [
        (INT, INT_OR_STR, True),
        (BOOL, INT_OR_STR, True),
        (NONE, INT_OR_STR, False),
        (INT_OR_STR, OBJECT, True),
        (INT_OR_STR, INT, False),
        (BOOL_OR_STR, INT_OR_STR, True),
        (INT_OR_STR, BOOL_OR_STR, False),
        (UnionType(frozenset({BOOL, INT})), INT, True),
    ],
)
def test_unions(left: Type, right: Type, expected: bool):
    assert is_subtype(left, right) is expected


@pytest.mark.parametrize(
    "left, right, expected",
    [
        (INT_AND_BOOL, BOOL, True),
        (INT_AND_BOOL, STR, False),
        (BOOL, INT_AND_BOOL, True),
        (INT, INT_AND_BOOL, False),
        (IntersectionType(frozenset({INT_OR_STR, INT})), INT, True),
        (BOOL, IntersectionType(frozenset({INT_OR_STR, INT})), True),
        (UnionType(frozenset({INT_AND_BOOL, STR})), INT_OR_STR, True),
    ],
)
def test_intersections(left: Type, right: Type, expected: bool):
    assert is_subtype(left, right) is expected


INT_AND_OBJECT = IntersectionType(frozenset({INT, OBJECT}))
BOOL_AND_OBJECT = IntersectionType(frozenset({BOOL, OBJECT}))
UNION_AND_OBJECT = IntersectionType(frozenset({INT_OR_STR, OBJECT}))
OVERLAP = IntersectionType(frozenset({INT_OR_STR, UnionType(frozenset({INT, NONE}))}))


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
            UnionType(frozenset({OVERLAP, FLOAT})),
            True,
            id="only-right-proves",
        ),
        pytest.param(INT_AND_BOOL, INT_OR_STR, True, id="both-prove"),
        pytest.param(
            INT_AND_BOOL, UnionType(frozenset({STR, NONE})), False, id="neither-proves"
        ),
        pytest.param(
            UnionType(frozenset({BOOL, INT})),
            INT_AND_OBJECT,
            True,
            id="union-meets-both",
        ),
        pytest.param(
            UnionType(frozenset({INT, BOOL})),
            INT_AND_BOOL,
            False,
            id="union-does-not-meet-both",
        ),
    ],
)
def test_compound_rules(left: Type, right: Type, expected: bool):
    assert is_subtype(left, right) is expected
