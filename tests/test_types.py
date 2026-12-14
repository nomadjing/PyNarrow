import unittest
from dataclasses import FrozenInstanceError

from pynarrow.typesys.normalize import flatten_intersection, flatten_union
from pynarrow.typesys.types import (
    BOOL, FLOAT, INT, NONE, STR, IntersectionType, PrimitiveType, Type, UnionType,
)


class TestUnion(unittest.TestCase):
    def test_value_equality_and_order(self):
        self.assertEqual(
            UnionType(frozenset([INT, STR, PrimitiveType("int")])),
            UnionType(frozenset([STR, INT])),
        )

    def test_immutable(self):
        node = UnionType(frozenset({INT}))
        with self.assertRaises(FrozenInstanceError):
            node.members = frozenset()

    def test_recursive_flatten(self):
        inner = UnionType(frozenset({STR, NONE}))
        middle = UnionType(frozenset({INT, inner}))
        outer = UnionType(frozenset({middle, STR}))
        result = flatten_union(outer)
        self.assertIsInstance(result, frozenset)
        self.assertEqual(result, frozenset({INT, STR, NONE}))
        self.assertIn(middle, outer.members)

    def test_no_subtype_simplification_yet(self):
        self.assertEqual(flatten_union(UnionType(frozenset({BOOL, INT}))), {BOOL, INT})


class TestIntersection(unittest.TestCase):
    def test_representation(self):
        members = frozenset({INT, BOOL})
        node = IntersectionType(members)
        self.assertIsInstance(node, Type)
        self.assertEqual(node.members, members)
        self.assertEqual(node, IntersectionType(members))
        self.assertNotEqual(node, UnionType(members))
        with self.assertRaises(FrozenInstanceError):
            node.members = frozenset()

    def test_recursive_flatten(self):
        inner = IntersectionType(frozenset({INT, BOOL}))
        middle = IntersectionType(frozenset({inner, FLOAT}))
        result = flatten_intersection(IntersectionType(frozenset({middle, INT})))
        self.assertIsInstance(result, frozenset)
        self.assertEqual(result, {INT, BOOL, FLOAT})

    def test_mixed_constructors(self):
        union = UnionType(frozenset({STR, INT}))
        intersection = IntersectionType(frozenset({union, BOOL}))
        self.assertEqual(flatten_intersection(intersection), {union, BOOL})
        outer = UnionType(frozenset({intersection, NONE}))
        self.assertEqual(flatten_union(outer), {intersection, NONE})
