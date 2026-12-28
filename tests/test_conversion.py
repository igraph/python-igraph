import gc
import os
import random
import tempfile
import unittest
import weakref

import igraph

from igraph import Graph, Matrix


class DirectedUndirectedTests(unittest.TestCase):
    def testToUndirected(self):
        graph = Graph([(0, 1), (0, 2), (1, 0)], directed=True)

        graph2 = graph.copy()
        graph2.to_undirected(mode=False)
        self.assertTrue(graph2.vcount() == graph.vcount())
        self.assertTrue(graph2.is_directed() is False)
        self.assertTrue(sorted(graph2.get_edgelist()) == [(0, 1), (0, 1), (0, 2)])

        graph2 = graph.copy()
        graph2.to_undirected()
        self.assertTrue(graph2.vcount() == graph.vcount())
        self.assertTrue(graph2.is_directed() is False)
        self.assertTrue(sorted(graph2.get_edgelist()) == [(0, 1), (0, 2)])

        graph2 = graph.copy()
        graph2.es["weight"] = [1, 2, 3]
        graph2.to_undirected(mode="collapse", combine_edges="sum")
        self.assertTrue(graph2.vcount() == graph.vcount())
        self.assertTrue(graph2.is_directed() is False)
        self.assertTrue(sorted(graph2.get_edgelist()) == [(0, 1), (0, 2)])
        self.assertTrue(graph2.es["weight"] == [4, 2])

        graph = Graph([(0, 1), (1, 0), (0, 1), (1, 0), (2, 1), (1, 2)], directed=True)
        graph2 = graph.copy()
        graph2.es["weight"] = [1, 2, 3, 4, 5, 6]
        graph2.to_undirected(mode="mutual", combine_edges="sum")
        self.assertTrue(graph2.vcount() == graph.vcount())
        self.assertTrue(graph2.is_directed() is False)
        self.assertTrue(sorted(graph2.get_edgelist()) == [(0, 1), (0, 1), (1, 2)])
        self.assertTrue(
            graph2.es["weight"] == [7, 3, 11] or graph2.es["weight"] == [3, 7, 11]
        )

    def testToDirectedNoModeArg(self):
        graph = Graph([(0, 1), (0, 2), (2, 3), (2, 4)], directed=False)
        graph.to_directed()
        self.assertTrue(graph.is_directed())
        self.assertTrue(graph.vcount() == 5)
        self.assertTrue(
            sorted(graph.get_edgelist())
            == [(0, 1), (0, 2), (1, 0), (2, 0), (2, 3), (2, 4), (3, 2), (4, 2)]
        )

    def testToDirectedMutual(self):
        graph = Graph([(0, 1), (0, 2), (2, 3), (2, 4)], directed=False)
        graph.to_directed("mutual")
        self.assertTrue(graph.is_directed())
        self.assertTrue(graph.vcount() == 5)
        self.assertTrue(
            sorted(graph.get_edgelist())
            == [(0, 1), (0, 2), (1, 0), (2, 0), (2, 3), (2, 4), (3, 2), (4, 2)]
        )

    def testToDirectedAcyclic(self):
        graph = Graph([(0, 1), (2, 0), (3, 0), (3, 0), (4, 2)], directed=False)
        graph.to_directed("acyclic")
        self.assertTrue(graph.is_directed())
        self.assertTrue(graph.vcount() == 5)
        self.assertTrue(
            sorted(graph.get_edgelist()) == [(0, 1), (0, 2), (0, 3), (0, 3), (2, 4)]
        )

    def testToDirectedRandom(self):
        random.seed(0)

        graph = Graph.Ring(200, directed=False)
        graph.to_directed("random")

        self.assertTrue(graph.is_directed())
        self.assertTrue(graph.vcount() == 200)
        edgelist1 = sorted(graph.get_edgelist())

        graph = Graph.Ring(200, directed=False)
        graph.to_directed("random")

        self.assertTrue(graph.is_directed())
        self.assertTrue(graph.vcount() == 200)
        edgelist2 = sorted(graph.get_edgelist())

        self.assertTrue(edgelist1 != edgelist2)

    def testToDirectedInvalidMode(self):
        graph = Graph([(0, 1), (0, 2), (2, 3), (2, 4)], directed=False)
        with self.assertRaises(ValueError):
            graph.to_directed("no-such-mode")


class GraphRepresentationTests(unittest.TestCase):
    def testGetAdjacency(self):
        # Undirected case
        g = Graph.Tree(6, 3)
        g.es["weight"] = list(range(5))
        self.assertTrue(
            g.get_adjacency()
            == Matrix(
                [
                    [0, 1, 1, 1, 0, 0],
                    [1, 0, 0, 0, 1, 1],
                    [1, 0, 0, 0, 0, 0],
                    [1, 0, 0, 0, 0, 0],
                    [0, 1, 0, 0, 0, 0],
                    [0, 1, 0, 0, 0, 0],
                ]
            )
        )
        self.assertTrue(
            g.get_adjacency(attribute="weight")
            == Matrix(
                [
                    [0, 0, 1, 2, 0, 0],
                    [0, 0, 0, 0, 3, 4],
                    [1, 0, 0, 0, 0, 0],
                    [2, 0, 0, 0, 0, 0],
                    [0, 3, 0, 0, 0, 0],
                    [0, 4, 0, 0, 0, 0],
                ]
            )
        )

        # Directed case
        g = Graph.Tree(6, 3, "tree_out")
        g.add_edges([(0, 1), (1, 0)])
        self.assertTrue(
            g.get_adjacency()
            == Matrix(
                [
                    [0, 2, 1, 1, 0, 0],
                    [1, 0, 0, 0, 1, 1],
                    [0, 0, 0, 0, 0, 0],
                    [0, 0, 0, 0, 0, 0],
                    [0, 0, 0, 0, 0, 0],
                    [0, 0, 0, 0, 0, 0],
                ]
            )
        )

    def testGetSparseAdjacency(self):
        try:
            from scipy import sparse  # noqa: F401
            import numpy as np
        except ImportError:
            self.skipTest("Scipy and numpy are dependencies of this test.")

        # Undirected case
        g = Graph.Tree(6, 3)
        g.es["weight"] = list(range(5))
        self.assertTrue(
            np.all((g.get_adjacency_sparse() == np.array(g.get_adjacency().data)))
        )
        self.assertTrue(
            np.all(
                (
                    g.get_adjacency_sparse(attribute="weight")
                    == np.array(g.get_adjacency(attribute="weight").data)
                )
            )
        )

        # Directed case
        g = Graph.Tree(6, 3, "tree_out")
        g.add_edges([(0, 1), (1, 0)])
        self.assertTrue(
            np.all(g.get_adjacency_sparse() == np.array(g.get_adjacency().data))
        )

    def testGetAdjacencyRoundtrip(self):
        g = Graph.Tree(6, 3)
        adj = g.get_adjacency()
        g2 = Graph.Adjacency(adj, mode="undirected")
        self.assertEqual(g.vcount(), g2.vcount())
        self.assertEqual(g.is_directed(), g2.is_directed())
        self.assertTrue(g.get_edgelist() == g2.get_edgelist())


class PruferTests(unittest.TestCase):
    def testFromPrufer(self):
        g = Graph.Prufer([3, 3, 3, 4])
        self.assertEqual(6, g.vcount())
        self.assertEqual(5, g.ecount())
        self.assertEqual(
            [(0, 3), (1, 3), (2, 3), (3, 4), (4, 5)], sorted(g.get_edgelist())
        )

    def testToPrufer(self):
        g = Graph([(0, 3), (1, 3), (2, 3), (3, 4), (4, 5)])
        self.assertEqual([3, 3, 3, 4], g.to_prufer())


class ConversionError(Exception):
    pass


class FailingIterList(list):
    """List whose iterator raises an exception after the first item."""

    def __iter__(self):
        if self:
            yield self[0]
        raise ConversionError("iteration failed")


class FailingLenList(list):
    """List whose length cannot be queried."""

    def __len__(self):
        raise ConversionError("len() failed")


class RaisingIterList(list):
    """List whose __iter__() raises an exception immediately."""

    def __iter__(self):
        raise ConversionError("__iter__() failed")


class RaisingIterable:
    """Iterable that is not a sequence and whose __iter__() raises an
    exception immediately."""

    def __iter__(self):
        raise ConversionError("__iter__() failed")


class IterTypeError(TypeError):
    pass


class TypeErrorIterList(list):
    """List whose __iter__() raises a TypeError immediately."""

    def __iter__(self):
        raise IterTypeError("__iter__() failed")


class TypeErrorIterable:
    """Non-sequence iterable whose __iter__() raises a TypeError
    immediately."""

    def __iter__(self):
        raise IterTypeError("__iter__() failed")


class FailingBool:
    def __bool__(self):
        raise ConversionError("bool() failed")


def failing_generator(*items):
    yield from items
    raise ConversionError("iteration failed")


class ExceptionPropagationTests(unittest.TestCase):
    """Exceptions raised while converting Python sequences and iterables
    to igraph vectors must propagate unchanged instead of being replaced
    by SystemError or MemoryError, or being ignored."""

    def assertPropagates(self, func, *args, **kwds):
        with self.assertRaises(ConversionError):
            func(*args, **kwds)

    def testRealVector(self):
        g = Graph(2, [(0, 1)])
        # igraphmodule_PyObject_float_to_vector_t()
        self.assertPropagates(g.strength, weights=FailingIterList([1.0]))
        self.assertPropagates(g.strength, weights=FailingLenList([1.0]))
        self.assertPropagates(g.strength, weights=RaisingIterList([1.0]))
        self.assertPropagates(Graph.Chung_Lu, FailingIterList([1.0, 1.0]))
        self.assertPropagates(Graph.Chung_Lu, FailingLenList([1.0, 1.0]))
        self.assertPropagates(Graph.Chung_Lu, RaisingIterList([1.0, 1.0]))

    def testIntegerValuedRealVector(self):
        # igraphmodule_PyObject_to_vector_t(), used by write_gml(ids=...)
        g = Graph(2, [(0, 1)])
        fd, fname = tempfile.mkstemp(suffix=".gml")
        os.close(fd)
        try:
            for ids in (
                FailingIterList([1, 2]),
                FailingLenList([1, 2]),
                RaisingIterList([1, 2]),
            ):
                self.assertPropagates(g.write_gml, fname, ids=ids)
        finally:
            os.unlink(fname)

    def testIntVector(self):
        # igraphmodule_PyObject_to_vector_int_t()
        self.assertPropagates(igraph.is_degree_sequence, failing_generator(1, 1))
        self.assertPropagates(igraph.is_degree_sequence, FailingLenList([1, 1]))
        self.assertPropagates(igraph.is_degree_sequence, RaisingIterable())

    def testBoolVector(self):
        # igraphmodule_PyObject_to_vector_bool_t()
        self.assertPropagates(
            Graph.Lattice, [3, 3], circular=failing_generator(True)
        )
        self.assertPropagates(
            Graph.Lattice, [3, 3], circular=failing_generator(FailingBool())
        )
        self.assertPropagates(
            Graph.Lattice, [3, 3], circular=[True, FailingBool()]
        )
        self.assertPropagates(
            Graph.Lattice, [3, 3], circular=FailingLenList([True, True])
        )
        self.assertPropagates(Graph.Lattice, [3, 3], circular=RaisingIterable())

    def testEdgeList(self):
        # igraphmodule_PyObject_to_edgelist()
        self.assertPropagates(Graph, 3, failing_generator((0, 1)))
        # __len__() of an edge
        self.assertPropagates(Graph, 3, [(1, 2), FailingLenList([0, 1])])

    def testVertexAndEdgeSequences(self):
        # igraphmodule_PyObject_to_vid_list() and igraphmodule_PyObject_to_es_t()
        g = Graph.Ring(4)
        self.assertPropagates(g.neighborhood, RaisingIterable())
        self.assertPropagates(g.delete_edges, RaisingIterable())
        self.assertEqual(4, g.ecount())

    def testTypeErrorFromIter(self):
        # A TypeError raised by __iter__() must not be mistaken for the
        # TypeError raised for non-iterable objects
        g = Graph.Ring(4)
        fd, fname = tempfile.mkstemp(suffix=".gml")
        os.close(fd)
        try:
            cases = [
                (g.strength, (), {"weights": TypeErrorIterList([1.0] * 4)}),
                (Graph.Chung_Lu, (TypeErrorIterList([1.0, 1.0]),), {}),
                (g.write_gml, (fname,), {"ids": TypeErrorIterList([1] * 4)}),
                (igraph.is_degree_sequence, (TypeErrorIterable(),), {}),
                (Graph.Lattice, ([3, 3],), {"circular": TypeErrorIterable()}),
                (g.neighborhood, (TypeErrorIterable(),), {}),
                (g.delete_edges, (TypeErrorIterable(),), {}),
            ]
            for func, args, kwds in cases:
                with self.assertRaises(IterTypeError):
                    func(*args, **kwds)
        finally:
            os.unlink(fname)

        # Non-iterable objects still get the generic error, and numbers are
        # still accepted where a single number is allowed
        with self.assertRaisesRegex(TypeError, "Sequence or iterable expected"):
            igraph.is_degree_sequence(object())
        self.assertEqual(1, Graph.Chung_Lu(0.5).vcount())

    def testEdgeSequenceItemNotLeaked(self):
        # igraphmodule_PyObject_to_es_t() used to leak the item that could
        # not be converted to an edge ID
        class Unconvertible:
            pass

        g = Graph.Ring(4)
        item = Unconvertible()
        ref = weakref.ref(item)
        with self.assertRaises(TypeError):
            g.delete_edges([item])
        del item
        gc.collect()
        self.assertIsNone(ref())

    def testDisabledIteration(self):
        # Setting __iter__ to None marks an object as not iterable, so it
        # is converted as a single number where one is allowed
        class Number(float):
            __iter__ = None

        self.assertEqual(1, Graph.Chung_Lu(Number(0.5)).vcount())

    def testIntVectorList(self):
        # igraphmodule_PyObject_to_vector_int_list_t()
        g = Graph.Ring(4)
        pattern = Graph(2, [(0, 1)])
        self.assertPropagates(
            g.subisomorphic_lad, pattern, domains=failing_generator([0, 1])
        )

    def testIntVectorListInvalidItem(self):
        # igraphmodule_PyObject_to_vector_int_list_t() used to destroy an
        # uninitialized vector when an item could not be converted
        g = Graph.Ring(4)
        pattern = Graph(2, [(0, 1)])
        for _ in range(20):
            with self.assertRaises(TypeError):
                g.subisomorphic_lad(pattern, domains=["ab", [0]])
            with self.assertRaises(TypeError):
                g.subisomorphic_lad(pattern, domains=[[0], "ab"])

    def testAdjacencyMatrixAssignment(self):
        # igraphmodule_i_Graph_adjmatrix_set_index_row()
        g = Graph(3)
        with self.assertRaises(ConversionError):
            g[0, :] = failing_generator(1)
        self.assertEqual(0, g.ecount())

    def testGraphIterator(self):
        # igraphmodule_append_PyIter_of_graphs_to_vector_ptr_t_with_type()
        # The public igraph.disjoint_union() etc. convert their argument
        # to a list in Python, so call the C functions directly.
        from igraph._igraph import _disjoint_union, _intersection, _union

        g1, g2 = Graph(1), Graph(2)
        self.assertPropagates(_disjoint_union, failing_generator(g1, g2))
        self.assertPropagates(_union, failing_generator(g1, g2), False)
        self.assertPropagates(_intersection, failing_generator(g1, g2), False)


def suite():
    direction_suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        DirectedUndirectedTests
    )
    representation_suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        GraphRepresentationTests
    )
    prufer_suite = unittest.defaultTestLoader.loadTestsFromTestCase(PruferTests)
    exception_suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        ExceptionPropagationTests
    )
    return unittest.TestSuite(
        [direction_suite, representation_suite, prufer_suite, exception_suite]
    )


def test():
    runner = unittest.TextTestRunner()
    runner.run(suite())


if __name__ == "__main__":
    test()
