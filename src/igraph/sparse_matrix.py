# vim:ts=4:sw=4:sts=4:et
# -*- coding: utf-8 -*-
"""Implementation of Python-level sparse matrix operations.

The functions in this module construct graphs from SciPy sparse matrices. They
mirror the behaviour of the C core functions igraph_adjacency() and
igraph_weighted_adjacency() that are used for dense matrices, so that a sparse
matrix and its dense equivalent always give the same graph (up to edge order).
"""

__all__ = ()
__docformat__ = "restructuredtext en"

from igraph._igraph import (
    ADJ_DIRECTED,
    ADJ_UNDIRECTED,
    ADJ_MAX,
    ADJ_MIN,
    ADJ_PLUS,
    ADJ_UPPER,
    ADJ_LOWER,
)


_SUPPORTED_MODES = ("directed", "undirected", "max", "min", "plus", "lower", "upper")


def _convert_mode_argument(mode):
    # resolve mode constants, convert to lowercase
    mode = {
        ADJ_DIRECTED: "directed",
        ADJ_UNDIRECTED: "undirected",
        ADJ_MAX: "max",
        ADJ_MIN: "min",
        ADJ_PLUS: "plus",
        ADJ_UPPER: "upper",
        ADJ_LOWER: "lower",
    }.get(mode, mode)

    if isinstance(mode, str):
        mode = mode.lower()

    if mode not in _SUPPORTED_MODES:
        raise ValueError("Mode should be one of " + ", ".join(_SUPPORTED_MODES) + ".")

    return mode


def _convert_loops_argument(loops, mode):
    """Converts the C{loops} argument to one of C{"ignore"}, C{"once"} or
    C{"twice"}, the same way as the C glue code of C{Weighted_Adjacency()}
    does, and applies the rule of the C core that C{"twice"} is treated as
    C{"once"} in the C{"directed"}, C{"plus"}, C{"upper"} and C{"lower"}
    modes. In C{"plus"} mode, the graph is built from M{A + A^T}, whose
    diagonal, M{2 A(i,i)}, counts each loop twice, so C{"twice"} gives
    M{A(i,i)} loops, the same as C{"once"}.
    """
    if loops is None or loops is True:
        loops = "once"
    elif loops is False:
        loops = "ignore"
    elif isinstance(loops, int):
        # Values of the igraph_loops_t enum in the C core
        loops = {0: "ignore", 1: "once", 2: "twice"}.get(loops, loops)
    elif isinstance(loops, str):
        loops = loops.lower()

    if loops not in ("ignore", "once", "twice"):
        raise ValueError(
            f"Invalid value for loops: {loops!r}. Use 'ignore', 'once' or 'twice'."
        )

    if loops == "twice" and mode in ("directed", "plus", "upper", "lower"):
        loops = "once"

    return loops


def _canonical_coo_arrays(matrix):
    """Returns the row indices, column indices and values of the given SciPy
    sparse matrix after summing duplicate entries and removing explicitly
    stored zeros, along with the number of rows.

    Entries are sorted in row-major order. The input matrix is not modified.
    """
    from scipy import sparse

    if len(matrix.shape) != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("Adjacency matrix must be square.")

    # SciPy sums duplicate entries when converting to CSR, but only if the
    # input is in COO format; a CSR/CSC/BSR matrix built directly from
    # (data, indices, indptr) may contain duplicates, too. Make a copy so we
    # never modify the matrix of the caller, then canonicalize it.
    m = sparse.csr_matrix(matrix, copy=True)
    m.sum_duplicates()
    m.eliminate_zeros()
    m = m.tocoo()

    return m.row, m.col, m.data, matrix.shape[0]


def _pair_values(row, col, values):
    """Groups the off-diagonal entries of an adjacency matrix by unordered
    vertex pairs.

    Returns arrays C{lo}, C{hi}, C{a} and C{b} such that for each pair,
    C{lo < hi}, C{a} is the value of the entry M{A(lo, hi)} (upper triangle)
    and C{b} is the value of the entry M{A(hi, lo)} (lower triangle), using
    zero for entries that are not stored. Pairs are sorted lexicographically.
    The input is assumed to be canonical, i.e. free of duplicates.
    """
    import numpy as np

    lo = np.minimum(row, col)
    hi = np.maximum(row, col)
    is_upper = row < col
    zero = np.zeros_like(values)
    a = np.where(is_upper, values, zero)
    b = np.where(is_upper, zero, values)

    if len(lo) == 0:
        return lo, hi, a, b

    order = np.lexsort((hi, lo))
    lo, hi, a, b = lo[order], hi[order], a[order], b[order]

    # Each pair occurs at most twice (once in each triangle). Adding zero to
    # the single stored value of a pair is exact, so reduceat() gives the
    # values of both triangles without any loss of precision.
    starts = np.flatnonzero(
        np.concatenate(([True], (lo[1:] != lo[:-1]) | (hi[1:] != hi[:-1])))
    )
    return (
        lo[starts],
        hi[starts],
        np.add.reduceat(a, starts),
        np.add.reduceat(b, starts),
    )


def _combine_pairs(a, b, mode):
    """Combines the values of the upper and lower triangle for each vertex
    pair according to the given undirected mode, the same way as the C core
    does for dense matrices (including the propagation of NaN values).
    """
    import numpy as np

    if mode == "plus":
        return a + b
    elif mode == "max":
        return np.where((a < b) | np.isnan(b), b, a)
    elif mode == "min":
        return np.where((a > b) | np.isnan(b), b, a)
    elif mode in ("undirected", "upper"):
        return a
    elif mode == "lower":
        return b
    else:
        raise ValueError(f"Invalid mode: {mode!r}.")


def _check_symmetric(a, b):
    """Raises an error if the upper and lower triangle values of the vertex
    pairs differ. NaN values are considered equal to each other, as in the
    C core.
    """
    import numpy as np

    if np.any((a != b) & ~(np.isnan(a) & np.isnan(b))):
        raise ValueError(
            "Adjacency matrix should be symmetric to produce an undirected graph."
        )


def _sparse_matrix_to_edges(matrix, mode, loops, weighted):
    """Computes the edges and edge values (weights or multiplicities) of the
    graph that corresponds to the given sparse adjacency matrix.

    Returns the number of vertices, the source and target vertex arrays, and
    the values array.
    """
    import numpy as np

    mode = _convert_mode_argument(mode)
    loops = _convert_loops_argument(loops, mode)

    row, col, data, nvert = _canonical_coo_arrays(matrix)
    row = row.astype(np.int64)
    col = col.astype(np.int64)

    if weighted:
        data = data.astype(np.float64)
        trunc = None
    else:
        # The C core requires non-negative edge counts, and truncates
        # non-integer counts toward zero, one entry at a time, before the
        # entries of the two triangles are combined.
        if data.dtype == np.bool_:
            data = data.astype(np.int64)
        if np.any(data < 0):
            raise ValueError(
                f"Edge counts should be non-negative, found {data.min():g}."
            )
        if np.issubdtype(data.dtype, np.integer):
            data = data.astype(np.int64)
            trunc = None
        else:
            data = data.astype(np.float64)
            if not np.all(np.isfinite(data)):
                raise ValueError("Edge counts must be finite.")
            trunc = lambda x: np.trunc(x).astype(np.int64)  # noqa: E731

    is_loop = row == col

    # Diagonal entries: the C core reads A(i, i) in all modes, and halves it
    # when loops="twice" (which is already mapped to "once" in the modes
    # where it does not apply).
    loop_vertices = row[is_loop]
    loop_values = data[is_loop]
    if trunc is not None:
        loop_values = trunc(loop_values)
    if loops == "ignore":
        loop_vertices = loop_vertices[:0]
        loop_values = loop_values[:0]
    elif loops == "twice":
        if weighted:
            loop_values = loop_values / 2
        else:
            if np.any(loop_values % 2 != 0):
                raise ValueError(
                    "Odd number found in the diagonal of the adjacency matrix."
                )
            loop_values = loop_values // 2

    # Off-diagonal entries
    row, col, data = row[~is_loop], col[~is_loop], data[~is_loop]
    if mode == "directed":
        if trunc is not None:
            data = trunc(data)
        sources = np.concatenate((row, loop_vertices))
        targets = np.concatenate((col, loop_vertices))
        values = np.concatenate((data, loop_values))
        # Keep row-major order
        order = np.lexsort((targets, sources))
    else:
        lo, hi, a, b = _pair_values(row, col, data)
        if mode == "undirected":
            # The C core checks the symmetry of the input matrix itself, i.e.
            # before truncating non-integer edge counts
            _check_symmetric(a, b)
        if trunc is not None:
            a, b = trunc(a), trunc(b)
        sources = np.concatenate((lo, loop_vertices))
        targets = np.concatenate((hi, loop_vertices))
        with np.errstate(invalid="ignore"):
            # inf + (-inf) gives NaN silently, as in the C core
            combined = _combine_pairs(a, b, mode)
        values = np.concatenate((combined, loop_values))
        order = np.lexsort((targets, sources))

    sources, targets, values = sources[order], targets[order], values[order]

    # Only non-zero values give edges. NaN is non-zero, as in the C core.
    nonzero = values != 0
    return nvert, mode, sources[nonzero], targets[nonzero], values[nonzero]


def _graph_from_sparse_matrix(klass, matrix, mode="directed", loops="once"):
    """Construct graph from sparse array or matrix, unweighted.

    The result is the same as that of the C{Adjacency()} method of the C core
    for the equivalent dense matrix; duplicate entries of the sparse matrix
    are summed, as in SciPy.

    @param loops: specifies how the diagonal of the matrix should be handled:

      - C{"ignore"} - ignore loop edges in the diagonal
      - C{"once"} - treat the diagonal entries as loop edge counts
      - C{"twice"} - treat the diagonal entries as I{twice} the number
        of loop edges
    """
    # This function assumes there is scipy and the matrix is a scipy sparse
    # matrix. The caller should make sure those conditions are met.
    import numpy as np

    nvert, mode, sources, targets, counts = _sparse_matrix_to_edges(
        matrix, mode, loops, weighted=False
    )
    sources = np.repeat(sources, counts)
    targets = np.repeat(targets, counts)
    edges = list(zip(sources.tolist(), targets.tolist()))

    return klass(nvert, edges=edges, directed=(mode == "directed"))


def _graph_from_weighted_sparse_matrix(
    klass, matrix, mode=ADJ_DIRECTED, attr="weight", loops="once"
):
    """Construct graph from sparse array or matrix, weighted.

    The result is the same as that of the C{_Weighted_Adjacency()} method of
    the C core for the equivalent dense matrix; duplicate entries of the
    sparse matrix are summed, as in SciPy.

    @param loops: specifies how to handle loop edges. When C{False} or
        C{"ignore"}, the diagonal of the adjacency matrix will be ignored. When
        C{True} or C{"once"}, the diagonal is assumed to contain the weight of the
        corresponding loop edge. When C{"twice"}, the diagonal is assumed to
        contain I{twice} the weight of the corresponding loop edge.
    """
    # This function assumes there is scipy and the matrix is a scipy sparse
    # matrix. The caller should make sure those conditions are met.
    nvert, mode, sources, targets, weights = _sparse_matrix_to_edges(
        matrix, mode, loops, weighted=True
    )
    edges = list(zip(sources.tolist(), targets.tolist()))

    return klass(
        nvert,
        edges=edges,
        directed=(mode == "directed"),
        edge_attrs={attr: weights.tolist()},
    )
