import unittest

from igraph import Graph


class IteratorTests(unittest.TestCase):
    def testBFS(self):
        g = Graph.Tree(10, 2)
        vs, layers, ps = g.bfs(0)
        self.assertEqual(vs, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
        self.assertEqual(ps, [-1, 0, 0, 1, 1, 2, 2, 3, 3, 4])

    def testBFSIter(self):
        g = Graph.Tree(10, 2)
        vs = [v.index for v in g.bfsiter(0)]
        self.assertEqual(vs, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
        vs = [(v.index, d, p) for v, d, p in g.bfsiter(0, advanced=True)]
        vs = [(v, d, p.index) for v, d, p in vs if p is not None]
        self.assertEqual(
            vs,
            [
                (1, 1, 0),
                (2, 1, 0),
                (3, 2, 1),
                (4, 2, 1),
                (5, 2, 2),
                (6, 2, 2),
                (7, 3, 3),
                (8, 3, 3),
                (9, 3, 4),
            ],
        )

    def testDFS(self):
        g = Graph.Tree(10, 2)
        vs, ps = g.dfs(0)
        self.assertEqual(vs, [0, 2, 6, 5, 1, 4, 9, 3, 8, 7])
        self.assertEqual(ps, [-1, 0, 2, 2, 0, 1, 4, 1, 3, 3])

    def testDFSIter(self):
        g = Graph.Tree(10, 2)
        vs = [v.index for v in g.dfsiter(0)]
        self.assertEqual(vs, [0, 1, 3, 7, 8, 4, 9, 2, 5, 6])
        vs = [(v.index, d, p) for v, d, p in g.dfsiter(0, advanced=True)]
        vs = [(v, d, p.index) for v, d, p in vs if p is not None]
        self.assertEqual(
            vs,
            [
                (1, 1, 0),
                (3, 2, 1),
                (7, 3, 3),
                (8, 3, 3),
                (4, 2, 1),
                (9, 3, 4),
                (2, 1, 0),
                (5, 2, 2),
                (6, 2, 2),
            ],
        )

    def testInvalidRoot(self):
        g = Graph.Ring(3)
        other = Graph.Ring(10)
        for method in (g.bfsiter, g.dfsiter):
            for root in (-1, 3, 10**7, other.vs[5]):
                with self.assertRaisesRegex(ValueError, "not in the graph"):
                    method(root)
            for root in (None, "0", 1.0):
                with self.assertRaises(TypeError):
                    method(root)
            with self.assertRaises(OverflowError):
                method(2**100)
        for method in (Graph().bfsiter, Graph().dfsiter):
            with self.assertRaises(ValueError):
                method(0)

    def testVertexAsRoot(self):
        g = Graph.Ring(4)
        self.assertEqual([v.index for v in g.bfsiter(g.vs[2])], [2, 1, 3, 0])
        self.assertEqual([v.index for v in g.dfsiter(g.vs[2])], [2, 1, 0, 3])

    def testVerticesAddedDuringIteration(self):
        for name, expected in (
            ("bfsiter", [0, 1, 2, 99999, 50000]),
            ("dfsiter", [0, 1, 2, 50000, 99999]),
        ):
            g = Graph.Ring(3)
            it = getattr(g, name)(0)
            result = [next(it).index]
            g.add_vertices(100000)
            g.add_edges([(1, 99999), (2, 50000)])
            result.extend(v.index for v in it)
            self.assertEqual(result, expected)


def suite():
    iterator_suite = unittest.defaultTestLoader.loadTestsFromTestCase(IteratorTests)
    return unittest.TestSuite([iterator_suite])


def test():
    runner = unittest.TextTestRunner()
    runner.run(suite())


if __name__ == "__main__":
    test()
