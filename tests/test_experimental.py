import inspect
import re
import unittest
import warnings

from pathlib import Path

import igraph
from igraph import ExperimentalWarning, Graph, umap_compute_weights

# Note that the docstring of every experimental function must contain
NOTE = (
    "B{Experimental:} This function is experimental. Its interface is not "
    "final yet and may change in any future release without notice. Feedback "
    "is welcome."
)

ROOT = Path(__file__).resolve().parent.parent
C_CORE_HEADERS = ROOT / "vendor" / "source" / "igraph" / "include"
C_SOURCES = ROOT / "src" / "_igraph"


def resolve(name):
    obj = igraph
    for part in name.split("."):
        obj = getattr(obj, part)
    return obj


class ExperimentalFunctionTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(
            igraph.config.__setitem__,
            "warn_experimental",
            igraph.config["warn_experimental"],
        )
        igraph.config["warn_experimental"] = True

    def testNoWarningByDefault(self):
        del igraph.config["warn_experimental"]
        self.assertFalse(igraph.config["warn_experimental"])
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            Graph.Ring(5).simple_cycles()

    def testWarning(self):
        g = Graph.Ring(5)
        calls = {
            "Graph.Chung_Lu": lambda: Graph.Chung_Lu([1, 1]),
            # Fixed radius: the automatic radius selection may fail to converge
            # on cycle graphs on some platforms
            "Graph.community_voronoi": lambda: g.community_voronoi(radius=1),
            "Graph.layout_umap": g.layout_umap,
            "Graph.simple_cycles": g.simple_cycles,
            "umap_compute_weights": lambda: umap_compute_weights(g, [1] * 5),
        }
        for name, func in calls.items():
            with self.subTest(name=name):
                with self.assertWarnsRegex(ExperimentalWarning, name) as cm:
                    func()
                self.assertEqual(1, len(cm.warnings))
        # The warning must point to the code of the user
        with self.assertWarns(ExperimentalWarning) as cm:
            g.simple_cycles()
        self.assertEqual(__file__, cm.filename)

    def testNoWarningForStableFunctions(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            Graph.Ring(5).degree()

    def testDocstring(self):
        for name in igraph._EXPERIMENTAL_FUNCTIONS:
            with self.subTest(name=name):
                func = resolve(name)
                self.assertEqual(1, " ".join(func.__doc__.split()).count(NOTE))
                self.assertEqual(1, func.__doc__.count("Experimental:"))
                self.assertEqual(name, func.__qualname__)

    def testFunctionsWithNoteAreListed(self):
        found = {
            name
            for name in dir(igraph)
            if "B{Experimental:}" in (getattr(igraph, name).__doc__ or "")
            and callable(getattr(igraph, name))
            and not inspect.isclass(getattr(igraph, name))
        }
        for cls in (igraph.Graph, igraph.Vertex, igraph.Edge):
            found.update(
                f"{cls.__name__}.{name}"
                for name in dir(cls)
                if not name.startswith("__")
                and "B{Experimental:}" in (getattr(cls, name).__doc__ or "")
            )
        self.assertEqual(sorted(igraph._EXPERIMENTAL_FUNCTIONS), sorted(found))

    @unittest.skipUnless(
        C_CORE_HEADERS.is_dir() and C_SOURCES.is_dir(),
        "needs the source tree with the vendored C core",
    )
    def testListMatchesCCore(self):
        headers = "\n".join(
            path.read_text(encoding="utf-8") for path in C_CORE_HEADERS.glob("*.h")
        )
        declarations = re.findall(
            r"\bIGRAPH_EXPERIMENTAL\b[^;{}#]*?\b(igraph_\w+)\s*\(", headers
        )
        experimental = set(declarations)
        self.assertTrue(experimental, "no experimental function found in C core")

        sources = "\n".join(
            path.read_text(encoding="utf-8") for path in C_SOURCES.glob("*.c")
        )
        used = {name for name in experimental if re.search(rf"\b{name}\s*\(", sources)}
        listed = {
            name for names in igraph._EXPERIMENTAL_FUNCTIONS.values() for name in names
        }

        # A failure here means that the function is not experimental in the C
        # core any more, so the Python function should not be marked either
        self.assertEqual(set(), listed - experimental, "not experimental in the C core")
        # A failure here means that a Python function that calls an experimental
        # function of the C core is not marked as experimental
        self.assertEqual(
            set(), used - listed, "missing from igraph._EXPERIMENTAL_FUNCTIONS"
        )

    def testSignature(self):
        self.assertEqual(
            ["mode", "min", "max", "output"],
            list(inspect.signature(Graph.Ring(3).simple_cycles).parameters),
        )
        self.assertEqual(
            ["out", "in_", "loops", "variant"],
            list(inspect.signature(Graph.Chung_Lu).parameters),
        )

    def testClassMethodOfSubclass(self):
        class MyGraph(Graph):
            pass

        with self.assertWarns(ExperimentalWarning):
            g = MyGraph.Chung_Lu([1, 1])
        self.assertIsInstance(g, MyGraph)


if __name__ == "__main__":
    unittest.main()
