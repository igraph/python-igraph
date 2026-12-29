from igraph.sparse_matrix import (
    _graph_from_sparse_matrix,
    _graph_from_weighted_sparse_matrix,
)


def _sp_cls():
    try:
        from scipy import sparse
    except ImportError:
        return ()
    if not hasattr(sparse, "sparray"):  # scipy < 1.11
        return sparse.spmatrix
    return (sparse.sparray, sparse.spmatrix)


def _construct_graph_from_adjacency(cls, matrix, mode="directed", loops="once"):
    """Generates a graph from its adjacency matrix.

    Matrix elements are edge counts and must be non-negative. Non-integer
    elements are truncated toward zero, each element separately, before the
    elements of the upper and lower triangle are combined according to
    C{mode}. Dense and sparse matrices give the same graph, but the order of
    edges is not guaranteed.

    @param matrix: the adjacency matrix. Possible types are:
      - a list of lists
      - a numpy 2D array or matrix (will be converted to list of lists)
      - a scipy.sparse array or matrix in any format (will not be converted
        to a dense matrix). Duplicate entries are summed, as in SciPy.
      - a pandas.DataFrame (column/row names must match, and will be used
        as vertex names).
    @param mode: the mode to be used. Possible values are:
      - C{"directed"} - the graph will be directed and a matrix element
        specifies the number of edges between two vertices.
      - C{"undirected"} - the graph will be undirected and a matrix element
        specifies the number of edges between two vertices. The matrix must
        be symmetric, otherwise an error is raised.
      - C{"max"} - undirected graph will be created and the number of
        edges between vertex M{i} and M{j} is M{max(A(i,j), A(j,i))}
      - C{"min"} - like C{"max"}, but with M{min(A(i,j), A(j,i))}
      - C{"plus"}  - like C{"max"}, but with M{A(i,j) + A(j,i)}
      - C{"upper"} - undirected graph with the upper right triangle of
        the matrix (including the diagonal)
      - C{"lower"} - undirected graph with the lower left triangle of
        the matrix (including the diagonal)
    @param loops: specifies how to handle loop edges. When C{False} or
        C{"ignore"}, the diagonal of the adjacency matrix will be ignored. When
        C{True} or C{"once"}, the diagonal is assumed to contain the multiplicity
        of the corresponding loop edge. When C{"twice"}, the diagonal is assumed
        to contain I{twice} the multiplicity of the corresponding loop edge,
        and odd diagonal elements raise an error. C{"twice"} is treated as
        C{"once"} in the C{"directed"}, C{"upper"} and C{"lower"} modes. In
        C{"plus"} mode, the graph is built from M{A + A^T}, whose diagonal
        M{2 A(i,i)} counts each loop twice, so both C{"once"} and C{"twice"}
        give M{A(i,i)} loops at vertex M{i}.
    """
    # Deferred import to avoid cycles
    from igraph import Graph

    try:
        import numpy as np
    except ImportError:
        np = None

    try:
        import pandas as pd
    except ImportError:
        pd = None

    if isinstance(matrix, _sp_cls()):
        return _graph_from_sparse_matrix(cls, matrix, mode=mode, loops=loops)

    if (pd is not None) and isinstance(matrix, pd.DataFrame):
        vertex_names = matrix.index.tolist()
        matrix = matrix.values
    else:
        vertex_names = None

    if (np is not None) and isinstance(matrix, np.ndarray):
        matrix = matrix.tolist()

    graph = super(Graph, cls).Adjacency(matrix, mode=mode, loops=loops)

    # Add vertex names if present
    if vertex_names is not None:
        graph.vs["name"] = vertex_names

    return graph


def _construct_graph_from_weighted_adjacency(
    cls, matrix, mode="directed", attr="weight", loops="once"
):
    """Generates a graph from its weighted adjacency matrix.

    Only edges with a non-zero weight are created, so the result never
    contains multi-edges. Dense and sparse matrices give the same graph, but
    the order of edges is not guaranteed.

    @param matrix: the adjacency matrix. Possible types are:
      - a list of lists
      - a numpy 2D array or matrix (will be converted to list of lists)
      - a scipy.sparse array or matrix in any format (will not be converted
        to a dense matrix). Duplicate entries are summed, as in SciPy.
      - a pandas.DataFrame (column/row names must match, and will be used
        as vertex names).
    @param mode: the mode to be used. Possible values are:
      - C{"directed"} - the graph will be directed and a matrix element
        specifies the weight of the corresponding edge.
      - C{"undirected"} - the graph will be undirected and a matrix element
        specifies the weight of the corresponding edge. The matrix must
        be symmetric, otherwise an error is raised.
      - C{"max"}   - undirected graph will be created and the weight of the
        edge between vertex M{i} and M{j} is M{max(A(i,j), A(j,i))}
      - C{"min"}   - like C{"max"}, but with M{min(A(i,j), A(j,i))}
      - C{"plus"}  - like C{"max"}, but with M{A(i,j) + A(j,i)}
      - C{"upper"} - undirected graph with the upper right triangle of
        the matrix (including the diagonal)
      - C{"lower"} - undirected graph with the lower left triangle of
        the matrix (including the diagonal)

      These values can also be given as strings without the C{ADJ} prefix.
    @param attr: the name of the edge attribute that stores the edge
      weights.
    @param loops: specifies how to handle loop edges. When C{False} or
        C{"ignore"}, the diagonal of the adjacency matrix will be ignored. When
        C{True} or C{"once"}, the diagonal is assumed to contain the weight of the
        corresponding loop edge. When C{"twice"}, the diagonal is assumed to
        contain I{twice} the weight of the corresponding loop edge.
        C{"twice"} is treated as C{"once"} in the C{"directed"}, C{"upper"}
        and C{"lower"} modes. In C{"plus"} mode, the graph is built from
        M{A + A^T}, whose diagonal M{2 A(i,i)} counts each loop twice, so both
        C{"once"} and C{"twice"} give a loop of weight M{A(i,i)} at vertex M{i}.
    """
    # Deferred import to avoid cycles
    from igraph import Graph

    try:
        import numpy as np
    except ImportError:
        np = None

    try:
        import pandas as pd
    except ImportError:
        pd = None

    if isinstance(matrix, _sp_cls()):
        return _graph_from_weighted_sparse_matrix(
            cls,
            matrix,
            mode=mode,
            attr=attr,
            loops=loops,
        )

    if (pd is not None) and isinstance(matrix, pd.DataFrame):
        vertex_names = matrix.index.tolist()
        matrix = matrix.values
    else:
        vertex_names = None

    if (np is not None) and isinstance(matrix, np.ndarray):
        matrix = matrix.tolist()

    graph, weights = super(Graph, cls)._Weighted_Adjacency(
        matrix,
        mode=mode,
        loops=loops,
    )
    graph.es[attr] = weights

    # Add vertex names if present
    if vertex_names is not None:
        graph.vs["name"] = vertex_names

    return graph
