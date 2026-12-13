# vim:ts=4 sw=4 sts=4:
import unittest
from igraph import Graph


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
