import unittest

from igraph import Histogram


class HistogramTests(unittest.TestCase):
    def testNegativeFirstElement(self):
        h = Histogram(5)
        h << [-3, 2, 7]
        self.assertEqual(list(h.bins()), [(-5, 0, 1), (0, 5, 1), (5, 10, 1)])

        h = Histogram(1, [-0.5, 0.5])
        self.assertEqual(list(h.bins()), [(-1, 0, 1), (0, 1, 1)])

        h = Histogram(2, [-4, -3.5, -1])
        self.assertEqual(list(h.bins()), [(-4, -2, 2), (-2, 0, 1)])


def suite():
    histogram_suite = unittest.defaultTestLoader.loadTestsFromTestCase(HistogramTests)
    return unittest.TestSuite([histogram_suite])


def test():
    runner = unittest.TextTestRunner()
    runner.run(suite())


if __name__ == "__main__":
    test()
