# vim:ts=4 sw=4 sts=4:
import unittest
from igraph import Graph, InternalError


class GraphAdjacencyMatrixLikeIndexingTests(unittest.TestCase):
    def testSingleEdgeRetrieval(self):
        g = Graph.Famous("krackhardt_kite")
        for v1, v2 in g.get_edgelist():
            self.assertEqual(g[v1, v2], 1)
            self.assertEqual(g[v2, v1], 1)
        for v1 in range(g.vcount()):
            for v2 in set(range(g.vcount())) - set(g.neighbors(v1)):
                self.assertEqual(g[v1, v2], 0)
                self.assertEqual(g[v2, v1], 0)

        g.add_edge(1, 1)
        self.assertEqual(g[1, 1], 1)

    def testSingleEdgeRetrievalWeights(self):
        g = Graph.Famous("krackhardt_kite")
        g.es["weight"] = list(range(g.ecount()))
        for idx, (v1, v2) in enumerate(g.get_edgelist()):
            self.assertEqual(g[v1, v2], idx)
            self.assertEqual(g[v2, v1], idx)
        for v1 in range(g.vcount()):
            for v2 in set(range(g.vcount())) - set(g.neighbors(v1)):
                self.assertEqual(g[v1, v2], 0)
                self.assertEqual(g[v2, v1], 0)

    def testSingleEdgeRetrievalAttrName(self):
        g = Graph.Famous("krackhardt_kite")
        g.es["value"] = list(range(20, g.ecount() + 20))
        for idx, (v1, v2) in enumerate(g.get_edgelist()):
            self.assertEqual(g[v1, v2, "value"], idx + 20)
            self.assertEqual(g[v2, v1, "value"], idx + 20)
        for v1 in range(g.vcount()):
            for v2 in set(range(g.vcount())) - set(g.neighbors(v1)):
                self.assertEqual(g[v1, v2, "value"], 0)
                self.assertEqual(g[v2, v1, "value"], 0)

    def testRowAssignmentWithWeights(self):
        # Adding and deleting edges used to write the attribute values of
        # the new edges into a freed attribute list
        g = Graph(3, [(1, 2)])
        g.es["weight"] = [1]
        g[0, :] = 5
        self.assertEqual([(1, 2), (0, 0), (0, 1), (0, 2)], g.get_edgelist())
        self.assertEqual([1, 5, 5, 5], g.es["weight"])

        g = Graph(3, [(1, 2)])
        g.es["weight"] = [1]
        g[0, :] = [0, 5, 7]
        self.assertEqual([(1, 2), (0, 1), (0, 2)], g.get_edgelist())
        self.assertEqual([1, 5, 7], g.es["weight"])

    def testRowAndColumnAssignmentWithDeletion(self):
        g = Graph(5, [(1, 2), (3, 4)])
        g.es["weight"] = [1, 2]
        g[0, :] = 5
        g[:, 4] = [0, 1, 2, 3, 0]
        g[0, :, "w"] = [0, 1, 0, 2, 0]
        self.assertEqual(
            [(1, 2), (3, 4), (0, 1), (0, 3), (1, 4), (2, 4)], g.get_edgelist()
        )
        self.assertEqual([1, 3, 5, 5, 1, 2], g.es["weight"])
        self.assertEqual([None, None, 1, 2, None, None], g.es["w"])

    def testSubmatrixAssignment(self):
        g = Graph(4, [(0, 2)])
        g.es["weight"] = [1]
        g[[0, 1], [2, 3]] = 5
        self.assertEqual([(0, 2), (0, 3), (1, 2), (1, 3)], g.get_edgelist())
        self.assertEqual([5, 5, 5, 5], g.es["weight"])

        g[[0, 1], [2, 3]] = [0, 7]
        self.assertEqual([(0, 3), (1, 3)], g.get_edgelist())
        self.assertEqual([7, 7], g.es["weight"])

    def testSubmatrixAssignmentWithFailingIterator(self):
        # A failed assignment must raise the original exception and must not
        # add the edges that were collected before the failure
        def failing():
            yield 1
            raise RuntimeError("failed")

        for index in ((slice(1), slice(None)), (slice(None), slice(None))):
            for weighted in (False, True):
                g = Graph(3, [(1, 2)])
                if weighted:
                    g.es["weight"] = [3]
                with self.assertRaisesRegex(RuntimeError, "failed"):
                    g[index] = failing()
                self.assertEqual([(1, 2)], g.get_edgelist())
                if weighted:
                    self.assertEqual([3], g.es["weight"])

    def testSingleEdgeRetrievalInvalidVertex(self):
        g = Graph([(0, 1), (1, 2)])
        for _ in range(2):
            self.assertRaises(InternalError, g.__getitem__, (0, 99))
            self.assertRaises(InternalError, g.__getitem__, (99, 0))
            g.es["weight"] = [5, 6]
        self.assertRaises(InternalError, Graph().__getitem__, (0, 0))

    def checkInvalidVertexAssignment(self, value):
        g = Graph.Ring(5)
        g.es["weight"] = [10, 11, 12, 13, 14]
        edges = g.get_edgelist()
        for index in ((99, slice(None)), (slice(None), 99)):
            self.assertRaises(InternalError, g.__setitem__, index, value)
            self.assertEqual(g.get_edgelist(), edges)
            self.assertEqual(g.es["weight"], [10, 11, 12, 13, 14])

    def testRowAssignmentIterableInvalidVertex(self):
        self.checkInvalidVertexAssignment([1, 2, 3, 4, 5])
        self.checkInvalidVertexAssignment([0] * 5)

    def testRowAssignmentScalarInvalidVertex(self):
        self.checkInvalidVertexAssignment(7)
        self.checkInvalidVertexAssignment(0)

    def testSingleEdgeAssignmentInvalidVertex(self):
        g = Graph([(0, 1), (1, 2)])
        for value in (0, 1):
            self.assertRaises(InternalError, g.__setitem__, (0, 99), value)
            self.assertRaises(InternalError, g.__setitem__, (99, 0), value)
            self.assertEqual(g.get_edgelist(), [(0, 1), (1, 2)])


def suite():
    adjacency_suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        GraphAdjacencyMatrixLikeIndexingTests
    )
    return unittest.TestSuite([adjacency_suite])


def test():
    runner = unittest.TextTestRunner()
    runner.run(suite())


if __name__ == "__main__":
    test()
