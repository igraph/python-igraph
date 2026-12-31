import random
import unittest

from igraph import Graph, plot, VertexClustering, VertexDendrogram

# FIXME: find a better way to do this that works for both direct call and module
# import e.g. tox
try:
    from .utils import (
        are_tests_supported,
        find_image_comparison,
        find_open_image_png_function,
        result_image_folder,
    )
except ImportError:
    from utils import (
        are_tests_supported,
        find_image_comparison,
        find_open_image_png_function,
        result_image_folder,
    )


image_comparison = find_image_comparison()


class GraphTestRunner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        supported, msg = are_tests_supported()
        if not supported:
            raise unittest.SkipTest(f"{msg}, skipping tests")
        result_image_folder.mkdir(parents=True, exist_ok=True)

    def setUp(self) -> None:
        random.seed(42)

    @image_comparison(baseline_images=["graph_basic"])
    def test_basic(self):
        g = Graph.Ring(5)
        lo = g.layout("auto")
        plot(
            g,
            layout=lo,
            target=result_image_folder / "graph_basic.png",
            backend="cairo",
        )

    @image_comparison(baseline_images=["graph_directed"])
    def test_directed(self):
        g = Graph.Ring(5, directed=True)
        lo = g.layout("auto")
        plot(
            g,
            layout=lo,
            target=result_image_folder / "graph_directed.png",
            backend="cairo",
        )

    @image_comparison(baseline_images=["graph_mark_groups_directed"])
    def test_mark_groups(self):
        g = Graph.Ring(5, directed=True)
        lo = g.layout("auto")
        plot(
            g,
            layout=lo,
            target=result_image_folder / "graph_mark_groups_directed.png",
            backend="cairo",
            mark_groups=True,
        )

    @image_comparison(baseline_images=["graph_mark_groups_squares_directed"])
    def test_mark_groups_squares(self):
        g = Graph.Ring(5, directed=True)
        lo = g.layout("auto")
        plot(
            g,
            layout=lo,
            target=result_image_folder / "graph_mark_groups_squares_directed.png",
            backend="cairo",
            mark_groups=True,
            vertex_shape="square",
        )

    @image_comparison(baseline_images=["graph_with_curved_edges"])
    def test_graph_with_curved_edges(self):
        g = Graph.Ring(24, directed=True, mutual=True)
        lo = g.layout("circle")
        plot(
            g,
            layout=lo,
            target=result_image_folder / "graph_with_curved_edges.png",
            bbox=(800, 800),
            edge_curved=0.25,
            backend="cairo",
        )

    @image_comparison(baseline_images=["graph_null"])
    def test_null_graph(self):
        g = Graph()
        plot(g, backend="cairo", target=result_image_folder / "graph_null.png")


class ClusteringTestRunner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        supported, msg = are_tests_supported()
        if not supported:
            raise unittest.SkipTest(f"{msg}, skipping tests")
        result_image_folder.mkdir(parents=True, exist_ok=True)

    def setUp(self) -> None:
        random.seed(42)

    @image_comparison(baseline_images=["clustering_directed"])
    def test_clustering_directed_small(self):
        g = Graph.Ring(5, directed=True)
        clu = VertexClustering(g, [0] * 5)
        lo = g.layout("auto")
        plot(
            clu,
            layout=lo,
            backend="cairo",
            target=result_image_folder / "clustering_directed.png",
            mark_groups=True,
        )

    @image_comparison(baseline_images=["clustering_directed_large"])
    def test_clustering_directed_large(self):
        g = Graph.Ring(50, directed=True)
        clu = VertexClustering(g, [0] * 3 + [1] * 17 + [2] * 30)
        layout = [(x * 2.5, y * 2.5) for x, y in g.layout("circle")]
        plot(
            clu,
            backend="cairo",
            layout=layout,
            target=result_image_folder / "clustering_directed_large.png",
            mark_groups=True,
        )


class DendrogramTestRunner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        supported, msg = are_tests_supported()
        if not supported:
            raise unittest.SkipTest(f"{msg}, skipping tests")
        result_image_folder.mkdir(parents=True, exist_ok=True)

    def test_orientations(self):
        # Complete binary tree with 8 leaves
        merges = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 13)]
        load_image = find_open_image_png_function()

        # The half of the image that contains the leaves and their labels must
        # have more ink than the one that contains the root. This does not
        # depend on the fonts, unlike comparisons with a baseline image.
        for orientation in ("lr", "rl", "tb", "bt"):
            with self.subTest(orientation=orientation):
                target = result_image_folder / f"dendrogram_{orientation}.png"
                plot(
                    VertexDendrogram(Graph(8), merges),
                    target=target,
                    backend="cairo",
                    bbox=(200, 200),
                    orientation=orientation,
                )
                ink = 255.0 - load_image(target)[:, :, :3].mean(axis=2)
                left, right = ink[:, :100].sum(), ink[:, 100:].sum()
                top, bottom = ink[:100, :].sum(), ink[100:, :].sum()
                leaf_side, root_side = {
                    "lr": (left, right),
                    "rl": (right, left),
                    "tb": (top, bottom),
                    "bt": (bottom, top),
                }[orientation]
                self.assertGreater(leaf_side, 1.2 * root_side)

    def test_long_labels(self):
        g = Graph(3)
        g.vs["label"] = ["Long vertex label"] * 3
        load_image = find_open_image_png_function()

        for orientation in ("lr", "rl", "tb", "bt"):
            with self.subTest(orientation=orientation):
                target = result_image_folder / f"dendrogram_long_{orientation}.png"
                plot(
                    VertexDendrogram(g, [(0, 1), (3, 2)]),
                    target=target,
                    backend="cairo",
                    bbox=(200, 200),
                    margin=20,
                    orientation=orientation,
                )
                ink = 255 - load_image(target)[:, :, :3]
                # Nothing may be drawn on the margins
                ink[15:-15, 15:-15] = 0
                self.assertEqual(0, ink.sum())


def suite():
    graph = unittest.defaultTestLoader.loadTestsFromTestCase(GraphTestRunner)
    clustering = unittest.defaultTestLoader.loadTestsFromTestCase(ClusteringTestRunner)
    dendrogram = unittest.defaultTestLoader.loadTestsFromTestCase(DendrogramTestRunner)
    return unittest.TestSuite([graph, clustering, dendrogram])


def test():
    runner = unittest.TextTestRunner()
    runner.run(suite())


if __name__ == "__main__":
    test()
