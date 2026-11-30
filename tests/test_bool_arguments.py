import unittest

from igraph import Graph, is_graphical
from igraph._igraph import _intersection, _union

from .utils import BadBool

try:
    import numpy as np
except ImportError:
    np = None


class BooleanArgumentTests(unittest.TestCase):
    """Tests for the conversion of boolean arguments in the C extension."""

    def setUp(self):
        self.g = Graph.Ring(5)

    def testTruthyValuesAreAccepted(self):
        # Boolean arguments accept any object, using Python's truth testing
        g = self.g
        self.assertEqual(g.degree(loops=0), g.degree(loops=False))
        self.assertTrue(Graph.Ring(5, directed=1).is_directed())
        self.assertTrue(Graph.Ring(5, directed="yes").is_directed())
        self.assertFalse(Graph.Ring(5, directed=[]).is_directed())
        self.assertFalse(Graph.Ring(5, directed=None).is_directed())

    def testConversionErrorsArePropagated(self):
        # Errors raised while converting an argument to a boolean must be
        # propagated as they are
        g = self.g
        bad = BadBool()
        self.assertRaises(ValueError, g.degree, loops=bad)
        self.assertRaises(ValueError, g.copy().simplify, multiple=bad)
        self.assertRaises(ValueError, g.betweenness, directed=bad)
        self.assertRaises(ValueError, g.closeness, normalized=bad)
        self.assertRaises(ValueError, Graph.Ring, 5, directed=bad)
        self.assertRaises(ValueError, Graph.Erdos_Renyi, 5, 0.5, loops=bad)
        self.assertRaises(ValueError, is_graphical, [1, 1], loops=bad)

    def testUnionIntersectionEdgemaps(self):
        g = self.g
        self.assertEqual(_union([g, g], False).ecount(), 5)
        self.assertEqual(_intersection([g, g], False).ecount(), 5)
        # The edgemaps argument is optional
        self.assertEqual(_union([g, g]).ecount(), 5)
        self.assertEqual(_intersection([g, g]).ecount(), 5)
        self.assertRaises(ValueError, _union, [g, g], BadBool())
        self.assertRaises(ValueError, _intersection, [g, g], BadBool())

    @unittest.skipIf(np is None, "test case depends on NumPy")
    def testNumPyArrayArgument(self):
        # Multi-element NumPy arrays do not have a truth value
        flags = np.array([True, False])
        self.assertRaises(ValueError, self.g.degree, loops=flags)
        self.assertRaises(ValueError, self.g.copy().simplify, multiple=flags)
        # Single-element arrays and NumPy scalars do
        self.assertEqual(self.g.degree(loops=np.bool_(True)), [2] * 5)
        self.assertEqual(self.g.degree(loops=np.array([True])), [2] * 5)


def suite():
    return unittest.defaultTestLoader.loadTestsFromTestCase(BooleanArgumentTests)


def test():
    runner = unittest.TextTestRunner()
    runner.run(suite())


if __name__ == "__main__":
    test()
