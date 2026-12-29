from igraph._igraph import GraphBase
from igraph.clustering import VertexDendrogram, VertexClustering
from igraph.utils import deprecated

from typing import List, Sequence, Tuple


def _community_fastgreedy(graph, weights=None):
    """Community structure based on the greedy optimization of modularity.

    This algorithm merges individual nodes into communities in a way that
    greedily maximizes the modularity score of the graph. It can be proven
    that if no merge can increase the current modularity score, the
    algorithm can be stopped since no further increase can be achieved.

    This algorithm is said to run almost in linear time on sparse graphs.

    B{Reference}: A Clauset, MEJ Newman and C Moore: Finding community structure
    in very large networks. I{Phys Rev E} 70, 066111 (2004).

    @param weights: edge attribute name or a list containing edge
      weights
    @return: an appropriate L{VertexDendrogram} object.
    """
    merges, qs = GraphBase.community_fastgreedy(graph, weights)
    optimal_count = _optimal_cluster_count_from_merges_and_modularity(graph, merges, qs)
    return VertexDendrogram(
        graph, merges, optimal_count, modularity_params={"weights": weights}
    )


def _community_infomap(graph, edge_weights=None, vertex_weights=None, trials=10):
    """Finds the community structure of the network according to the Infomap
    method of Martin Rosvall and Carl T. Bergstrom.

    B{References}

      - M. Rosvall and C. T. Bergstrom: Maps of information flow reveal
        community structure in complex networks, I{PNAS} 105, 1118 (2008).
        U{https://doi.org/10.1073/pnas.0706851105},
        U{https://arxiv.org/abs/0707.0609}.
      - M. Rosvall, D. Axelsson, and C. T. Bergstrom: The map equation,
        I{Eur Phys. J Special Topics} 178, 13 (2009).
        U{https://doi.org/10.1140/epjst/e2010-01179-1},
        U{https://arxiv.org/abs/0906.1405}.

    @param edge_weights: name of an edge attribute or a list containing
      edge weights.
    @param vertex_weights: name of a vertex attribute or a list containing
      vertex weights.
    @param trials: the number of attempts to partition the network.
    @return: an appropriate L{VertexClustering} object with an extra attribute
      called C{codelength} that stores the code length determined by the
      algorithm.
    """
    membership, codelength = GraphBase.community_infomap(
        graph, edge_weights, vertex_weights, trials
    )
    return VertexClustering(
        graph,
        membership,
        params={"codelength": codelength},
        modularity_params={"weights": edge_weights},
    )


def _community_leading_eigenvector(
    graph, clusters=None, weights=None, arpack_options=None
):
    """Newman's leading eigenvector method for detecting community structure.

    This is the proper implementation of the recursive, divisive algorithm:
    each split is done by maximizing the modularity regarding the
    original network.

    B{Reference}: MEJ Newman: Finding community structure in networks using the
    eigenvectors of matrices, arXiv:physics/0605087

    @param clusters: the desired number of communities. If C{None}, the
      algorithm tries to do as many splits as possible. Note that the
      algorithm won't split a community further if the signs of the leading
      eigenvector are all the same, so the actual number of discovered
      communities can be less than the desired one.
    @param weights: name of an edge attribute or a list containing
      edge weights.
    @param arpack_options: an L{ARPACKOptions} object used to fine-tune
      the ARPACK eigenvector calculation. If omitted, the module-level
      variable called C{arpack_options} is used.
    @return: an appropriate L{VertexClustering} object.
    """
    if clusters is None:
        clusters = -1

    kwds = {"weights": weights}
    if arpack_options is not None:
        kwds["arpack_options"] = arpack_options

    membership, _, q = GraphBase.community_leading_eigenvector(graph, clusters, **kwds)
    return VertexClustering(graph, membership, modularity=q)


def _community_label_propagation(graph, weights=None, initial=None, fixed=None):
    """Finds the community structure of the graph according to the label
    propagation method of Raghavan et al.

    Initially, each vertex is assigned a different label. After that,
    each vertex chooses the dominant label in its neighbourhood in each
    iteration. Ties are broken randomly and the order in which the
    vertices are updated is randomized before every iteration. The
    algorithm ends when vertices reach a consensus.

    Note that since ties are broken randomly, there is no guarantee that
    the algorithm returns the same community structure after each run.
    In fact, they frequently differ. See the paper of Raghavan et al.
    on how to come up with an aggregated community structure.

    Also note that the community _labels_ (numbers) have no semantic meaning
    and igraph is free to re-number communities. If you use fixed labels,
    igraph may still re-number the communities, but co-community membership
    constraints will be respected: if you had two vertices with fixed labels
    that belonged to the same community, they will still be in the same
    community at the end. Similarly, if you had two vertices with fixed
    labels that belonged to different communities, they will still be in
    different communities at the end.

    B{Reference}: Raghavan, U.N. and Albert, R. and Kumara, S. Near linear
    time algorithm to detect community structures in large-scale networks.
    I{Phys Rev} E 76:036106, 2007. U{https://arxiv.org/abs/0709.2938}.

    @param weights: name of an edge attribute or a list containing
      edge weights
    @param initial: name of a vertex attribute or a list containing
      the initial vertex labels. Labels are identified by integers from
      zero to M{n-1} where M{n} is the number of vertices. Negative
      numbers may also be present in this vector, they represent unlabeled
      vertices.
    @param fixed: a list of booleans for each vertex. C{True} corresponds
      to vertices whose labeling should not change during the algorithm.
      It only makes sense if initial labels are also given. Unlabeled
      vertices cannot be fixed. It may also be the name of a vertex
      attribute; each attribute value will be interpreted as a Boolean.
    @return: an appropriate L{VertexClustering} object.
    """
    if isinstance(fixed, str):
        fixed = [bool(o) for o in graph.vs[fixed]]
    cl = GraphBase.community_label_propagation(graph, weights, initial, fixed)
    return VertexClustering(graph, cl, modularity_params={"weights": weights})


def _community_multilevel(graph, weights=None, return_levels=False, resolution=1):
    """Community structure based on the multilevel algorithm of
    Blondel et al.

    This is a bottom-up algorithm: initially every vertex belongs to a
    separate community, and vertices are moved between communities
    iteratively in a way that maximizes the vertices' local contribution
    to the overall modularity score. When a consensus is reached (i.e. no
    single move would increase the modularity score), every community in
    the original graph is shrunk to a single vertex (while keeping the
    total weight of the incident edges) and the process continues on the
    next level. The algorithm stops when it is not possible to increase
    the modularity anymore after shrinking the communities to vertices.

    This algorithm is said to run almost in linear time on sparse graphs.

    B{Reference}: VD Blondel, J-L Guillaume, R Lambiotte and E Lefebvre: Fast
    unfolding of community hierarchies in large networks, I{J Stat Mech}
    P10008 (2008). U{https://arxiv.org/abs/0803.0476}

    @param weights: edge attribute name or a list containing edge
      weights
    @param return_levels: if C{True}, the communities at each level are
      returned in a list. If C{False}, only the community structure with
      the best modularity is returned.
    @param resolution: the resolution parameter to use in the modularity
      measure. Smaller values result in a smaller number of larger clusters,
      while higher values yield a large number of small clusters. The classical
      modularity measure assumes a resolution parameter of 1.
    @return: a list of L{VertexClustering} objects, one corresponding to
      each level (if C{return_levels} is C{True}), or a L{VertexClustering}
      corresponding to the best modularity.
    """
    if graph.is_directed():
        raise ValueError("input graph must be undirected")

    modularity_params = {"weights": weights, "resolution": resolution}
    if return_levels:
        levels, qs = GraphBase.community_multilevel(
            graph, weights, return_levels=True, resolution=resolution
        )
        result = []
        for level, q in zip(levels, qs):
            result.append(
                VertexClustering(graph, level, q, modularity_params=modularity_params)
            )
    else:
        membership = GraphBase.community_multilevel(
            graph, weights, return_levels=False, resolution=resolution
        )
        result = VertexClustering(
            graph, membership, modularity_params=modularity_params
        )

    return result


def _community_optimal_modularity(graph, *args, **kwds):
    """Calculates the optimal modularity score of the graph and the
    corresponding community structure.

    This function uses the GNU Linear Programming Kit to solve a large
    integer optimization problem in order to find the optimal modularity
    score and the corresponding community structure, therefore it is
    unlikely to work for graphs larger than a few (less than a hundred)
    vertices. Consider using one of the heuristic approaches instead if
    you have such a large graph.

    @return: the calculated membership vector and the corresponding
      modularity in a tuple."""
    membership, modularity = GraphBase.community_optimal_modularity(
        graph, *args, **kwds
    )
    return VertexClustering(graph, membership, modularity)


def _community_edge_betweenness(graph, clusters=None, directed=True, weights=None):
    """Community structure based on the betweenness of the edges in the
    network.

    The idea is that the betweenness of the edges connecting two
    communities is typically high, as many of the shortest paths between
    nodes in separate communities go through them. So we gradually remove
    the edge with the highest betweenness and recalculate the betweennesses
    after every removal. This way sooner or later the network falls of to
    separate components. The result of the clustering will be represented
    by a dendrogram.

    When edge weights are given, the ratio of betweenness and weight values
    is used to choose which edges to remove first, as described in
    M. E. J. Newman: Analysis of Weighted Networks (2004), Section C.
    Thus, edges with large weights are treated as strong connections,
    and will be removed later than weak connections having similar betweenness.
    Weights are also used for calculating modularity.

    @param clusters: the number of clusters we would like to see. This
      practically defines the "level" where we "cut" the dendrogram to
      get the membership vector of the vertices. If C{None}, the dendrogram
      is cut at the level that maximizes the modularity when the graph is
      unweighted; otherwise the dendrogram is cut at a single cluster
      (because cluster count selection based on modularities does not make
      sense for this method if not all the weights are equal).
    @param directed: whether the directionality of the edges should be
      taken into account or not.
    @param weights: name of an edge attribute or a list containing
      edge weights. Higher weights indicate stronger connections.
    @return: a L{VertexDendrogram} object, initially cut at the maximum
      modularity or at the desired number of clusters.
    """
    merges, qs = GraphBase.community_edge_betweenness(graph, directed, weights)
    if clusters is None:
        if qs is not None:
            clusters = _optimal_cluster_count_from_merges_and_modularity(
                graph, merges, qs
            )
        else:
            clusters = 1

    return VertexDendrogram(
        graph, merges, clusters, modularity_params={"weights": weights}
    )


def _community_spinglass(graph, *args, **kwds):
    """Finds the community structure of the graph by maximizing modularity,
    or a related objective function, using simulated annealing. This is the
    spinglass method of Reichardt & Bornholdt.

    The main use of this method is finding communities in graphs that have
    both positive and negative edge weights. This requires setting
    C{implementation="neg"}. Without negative weights,
    L{Graph.community_leiden()} is usually the better choice: it optimizes
    equivalent objective functions, is much faster, and achieves similar
    quality.

    The graph must not have self-loops, and at least one edge must have a
    non-zero weight. Otherwise, the supported inputs depend on
    C{implementation}:

      - C{"orig"} (the default) supports undirected graphs with non-negative
        weights. To ignore the edge directions of a directed graph, convert it
        first with C{Graph.as_undirected(mode="each")}, which keeps all edges
        and their weights.

      - C{"neg"} supports both undirected and directed graphs, and both
        positive and negative weights. It supports neither
        C{update_rule="simple"} nor C{parupdate=True}.

    B{Objective functions}

    In the formulas below, C{A} is the weighted adjacency matrix, C{m} is the
    total edge weight, C{n} is the number of vertices, C{k_i} is the weighted
    degree of vertex C{i}, C{γ} is the C{gamma} argument, and C{δ(c_i, c_j)} is
    1 if vertices C{i} and C{j} are in the same community and 0 otherwise.

      - C{implementation="orig"} with C{update_rule="config"} (the default)
        maximizes the generalized modularity
        C{Q = 1/(2m) sum_ij (A_ij - γ k_i k_j / (2m)) δ(c_i, c_j)},
        as computed by L{Graph.modularity()} with C{resolution=gamma}.

      - C{implementation="orig"} with C{update_rule="simple"} maximizes
        C{Q = 1/(2m) sum_{i != j} (A_ij - γ p) δ(c_i, c_j)}, where
        C{p = 2m / (n (n-1))} is the weighted density of the graph.

      - C{implementation="neg"} maximizes
        C{Q = (m^+ Q^+ - m^- Q^-) / (m^+ + m^-)}. Here C{m^+} and C{Q^+} are
        the total weight and the generalized modularity of the subgraph of
        positively weighted edges, with resolution C{gamma}. C{m^-} and
        C{Q^-} are the same for the negatively weighted edges, using the
        absolute values of the weights and resolution C{gamma_minus}. For
        directed graphs, the directed version of modularity is used.

    B{Graph coloring}

    When all edge weights are negative, C{implementation="neg"} with
    C{gamma_minus=0} searches for a vertex coloring that uses at most C{spins}
    colors. The coloring is proper if the C{quality} of the result is zero.

    B{References}

      - Reichardt J and Bornholdt S: Statistical mechanics of community
        detection. I{Phys Rev E} 74:016110 (2006).
        U{https://arxiv.org/abs/cond-mat/0603718}.

      - Traag VA and Bruggeman J: Community detection in networks
        with positive and negative links. I{Phys Rev E} 80:036115 (2009).
        U{https://arxiv.org/abs/0811.2329}.

      - Gómez S, Jensen P and Arenas A: Analysis of community structure in
        networks of correlated data. I{Phys Rev E} 80:016114 (2009).
        U{https://arxiv.org/abs/0812.3030}.

    @keyword weights: edge weights to be used. Can be a sequence or
      iterable or even an edge attribute name. Positive weights favor
      placing vertices in the same community, negative weights in different
      ones.
    @keyword spins: the number of spins, i.e. the maximum number of
      communities. Must be at least 2. If the result has exactly this many
      communities, try a larger value. The running time grows with the number
      of spins.
    @keyword parupdate: whether to update the spins of all vertices
      simultaneously instead of one at a time. Not recommended, as it may
      give poor results and has no significant advantage.
    @keyword start_temp: the starting temperature of the simulated annealing.
      It is increased automatically if it is too low.
    @keyword stop_temp: the temperature at which the annealing stops at the
      latest. The default is suitable when typical edge weights are around 1.
      With much smaller weights, decrease it in proportion, otherwise the
      result will be poor.
    @keyword cool_fact: the cooling factor of the simulated annealing, between
      0 and 1. Values closer to 1 may give better results, but take longer.
    @keyword update_rule: the null model of the objective function, see
      above. C{"config"} uses random graphs with the same (weighted) vertex
      degrees as the input graph, and gives modularity. C{"simple"} uses
      Erdős-Rényi random graphs.
    @keyword gamma: the resolution parameter. Larger values typically lead to
      more, smaller communities. With C{implementation="neg"}, it applies only
      to the positively weighted edges.
    @keyword implementation: C{"orig"} is the original implementation, which
      is faster. C{"neg"} supports negative weights and directed graphs. See
      above for details.
    @keyword gamma_minus: the resolution parameter for the negatively
      weighted edges, used only with C{implementation="neg"}. Smaller values
      lead to fewer negatively weighted edges within communities. Its former
      name, C{lambda_}, is deprecated, but it is still accepted as a keyword
      argument.
    @return: an appropriate L{VertexClustering} object with an extra attribute
      called C{quality} that stores the value of the objective function
      optimized by the algorithm. With C{update_rule="config"}, the
      C{modularity} attribute of the result is the generalized modularity with
      resolution C{gamma}, so it equals C{quality}, unless there are negative
      weights. With C{update_rule="simple"}, it is ordinary modularity with
      resolution 1. It is C{None} if there are negative weights, as
      L{Graph.modularity()} does not support them.
    """
    membership, quality = GraphBase.community_spinglass(graph, *args, **kwds)

    # Find the arguments needed for the modularity calculation, no matter if
    # they were given as positional or keyword arguments
    names = (
        "weights",
        "spins",
        "parupdate",
        "start_temp",
        "stop_temp",
        "cool_fact",
        "update_rule",
        "gamma",
    )
    params = dict(zip(names, args))
    params.update(kwds)

    modularity_params = {}
    if params.get("weights") is not None:
        modularity_params["weights"] = params["weights"]
    # The C layer has already validated update_rule. It is case-insensitive, may
    # be abbreviated, and may be given as an integer, where 0 means "simple".
    if str(params.get("update_rule")).lower()[:1] not in ("s", "0"):
        modularity_params["resolution"] = params.get("gamma", 1)

    return VertexClustering(
        graph,
        membership,
        params={"quality": quality},
        modularity_params=modularity_params,
    )


def _community_voronoi(graph, lengths=None, weights=None, mode="out", radius=None):
    """Finds communities using Voronoi partitioning.

    This function finds communities using a Voronoi partitioning of vertices based
    on the given edge lengths divided by the edge clustering coefficient.
    The generator vertices are chosen to be those with the largest local relative
    density within a radius, with the local relative density of a vertex defined
    as C{s * m / (m + k)}, where C{s} is the strength of the vertex, C{m} is
    the number of edges within the vertex's first order neighborhood, while C{k}
    is the number of edges with only one endpoint within this neighborhood.

    B{References}

      - Deritei et al., Community detection by graph Voronoi diagrams,
        I{New Journal of Physics} 16, 063007 (2014).
        U{https://doi.org/10.1088/1367-2630/16/6/063007}.
      - Molnár et al., Community Detection in Directed Weighted Networks using
        Voronoi Partitioning, I{Scientific Reports} 14, 8124 (2024).
        U{https://doi.org/10.1038/s41598-024-58624-4}.

    @param lengths: edge lengths, or C{None} to consider all edges as having
      unit length. Voronoi partitioning will use edge lengths equal to
      lengths / ECC where ECC is the edge clustering coefficient.
    @param weights: edge weights, or C{None} to consider all edges as having
      unit weight. Weights are used when selecting generator points, as well
      as for computing modularity.
    @param mode: specifies how to use the direction of edges when computing
      distances from generator points. If C{"out"} (the default), distances
      from generator points to all other nodes are considered following the
      direction of edges. If C{"in"}, distances are computed in the reverse
      direction (i.e., from all nodes to generator points). If C{"all"}, 
      edge directions are ignored and the graph is treated as undirected.
      This parameter is ignored for undirected graphs.
    @param radius: the radius/resolution to use when selecting generator points.
      The larger this value, the fewer partitions there will be. Pass C{None}
      to automatically select the radius that maximizes modularity.
    @return: an appropriate L{VertexClustering} object with an extra attribute
      called C{generators} (the generator vertices).
    """
    # Convert mode string to proper enum value to avoid deprecation warning
    if isinstance(mode, str):
        mode_map = {"out": "out", "in": "in", "all": "all", "total": "all"}  # alias
        if mode.lower() in mode_map:
            mode = mode_map[mode.lower()]
        else:
            raise ValueError(f"Invalid mode '{mode}'. Must be one of: out, in, all")
    
    membership, generators, modularity = GraphBase.community_voronoi(graph, lengths, weights, mode, radius)

    params = {"generators": generators}
    modularity_params = {}
    if weights is not None:
        modularity_params["weights"] = weights

    clustering = VertexClustering(
        graph, membership, modularity=modularity, params=params, modularity_params=modularity_params
    )

    clustering.generators = generators
    return clustering


def _community_walktrap(graph, weights=None, steps=4):
    """Community detection algorithm of Latapy & Pons, based on random
    walks.

    The basic idea of the algorithm is that short random walks tend to stay
    in the same community. The result of the clustering will be represented
    as a dendrogram.

    B{Reference}: Pascal Pons, Matthieu Latapy: Computing communities in large
    networks using random walks, U{https://arxiv.org/abs/physics/0512106}.

    @param weights: name of an edge attribute or a list containing
      edge weights
    @param steps: length of random walks to perform

    @return: a L{VertexDendrogram} object, initially cut at the maximum
      modularity.
    """
    merges, qs = GraphBase.community_walktrap(graph, weights, steps)
    optimal_count = _optimal_cluster_count_from_merges_and_modularity(graph, merges, qs)
    return VertexDendrogram(
        graph, merges, optimal_count, modularity_params={"weights": weights}
    )


def _k_core(graph, *args):
    """Returns some k-cores of the graph.

    The method accepts an arbitrary number of arguments representing
    the desired indices of the M{k}-cores to be returned. The arguments
    can also be lists or tuples. The result is a single L{Graph} object
    if an only integer argument was given, otherwise the result is a
    list of L{Graph} objects representing the desired k-cores in the
    order the arguments were specified. If no argument is given, returns
    all M{k}-cores in increasing order of M{k}.
    """
    if len(args) == 0:
        indices = range(graph.vcount())
        return_single = False
    else:
        return_single = True
        indices = []
        for arg in args:
            try:
                indices.extend(arg)
            except Exception:
                indices.append(arg)

    if len(indices) > 1 or hasattr(args[0], "__iter__"):
        return_single = False

    corenesses = graph.coreness()
    result = []
    vidxs = range(graph.vcount())
    for idx in indices:
        core_idxs = [vidx for vidx in vidxs if corenesses[vidx] >= idx]
        result.append(graph.subgraph(core_idxs))

    if return_single:
        return result[0]
    return result


def _community_leiden(
    graph,
    objective_function="CPM",
    weights=None,
    resolution=1.0,
    beta=0.01,
    initial_membership=None,
    n_iterations=2,
    node_weights=None,
    node_in_weights=None,
    **kwds,
):
    """Finds the community structure of the graph using the Leiden
    algorithm of Traag, van Eck & Waltman.

    B{Reference}: Traag, V. A., Waltman, L., & van Eck, N. J. (2019). From Louvain
    to Leiden: guaranteeing well-connected communities. I{Scientific Reports},
    9(1), 5233. doi: 10.1038/s41598-019-41695-z

    @param objective_function: whether to use the Constant Potts
      Model (CPM) or modularity. Must be either C{"CPM"} or C{"modularity"}.
    @param weights: edge weights to be used. Can be a sequence or
      iterable or even an edge attribute name.
    @param resolution: the resolution parameter to use. Higher resolutions
      lead to more smaller communities, while lower resolutions lead to fewer
      larger communities.
    @param beta: parameter affecting the randomness in the Leiden
      algorithm. This affects only the refinement step of the algorithm.
    @param initial_membership: if provided, the Leiden algorithm
      will try to improve this provided membership. If no argument is
      provided, the aglorithm simply starts from the singleton partition.
    @param n_iterations: the number of iterations to iterate the Leiden
      algorithm. Each iteration may improve the partition further. Using
      a negative number of iterations will run until a stable iteration is
      encountered (i.e. the quality was not increased during that
      iteration).
    @param node_weights: the node weights used in the Leiden algorithm.
      If this is not provided, it will be automatically determined on the
      basis of whether you want to use CPM or modularity. If you do provide
      this, please make sure that you understand what you are doing.
    @param node_in_weights: the inbound node weights used in the directed
      variant of the Leiden algorithm. If this is not provided, it will be
      automatically determined on the basis of whether you want to use CPM or
      modularity. If you do provide this, please make sure that you understand
      what you are doing.
    @return: an appropriate L{VertexClustering} object with an extra attribute
      called C{quality} that stores the value of the internal quality function
      optimized by the algorithm.
    """
    if objective_function.lower() not in ("cpm", "modularity"):
        raise ValueError('objective_function must be "CPM" or "modularity".')

    if "resolution_parameter" in kwds:
        deprecated(
            "resolution_parameter keyword argument is deprecated, use "
            "resolution=... instead"
        )
        resolution = kwds.pop("resolution_parameter")

    if kwds:
        raise TypeError("unexpected keyword argument")

    membership, quality = GraphBase.community_leiden(
        graph,
        edge_weights=weights,
        node_weights=node_weights,
        node_in_weights=node_in_weights,
        resolution=resolution,
        normalize_resolution=(objective_function == "modularity"),
        beta=beta,
        initial_membership=initial_membership,
        n_iterations=n_iterations,
    )

    params = {"quality": quality}

    modularity_params = {"resolution": resolution}
    if weights is not None:
        modularity_params["weights"] = weights

    return VertexClustering(
        graph, membership, params=params, modularity_params=modularity_params
    )


def _community_fluid_communities(graph, no_of_communities):
    """Community detection based on fluids interacting on the graph.

    The algorithm is based on the simple idea of several fluids interacting 
    in a non-homogeneous environment (the graph topology), expanding and 
    contracting based on their interaction and density. Weighted graphs are 
    not supported.

    This function implements the community detection method described in:
    Parés F, Gasulla DG, et. al. (2018) Fluid Communities: A Competitive,
    Scalable and Diverse Community Detection Algorithm.

    @param no_of_communities: The number of communities to be found. Must be
      greater than 0 and fewer than or equal to the number of vertices in the graph.
    @return: an appropriate L{VertexClustering} object.
    """
    # Validate input parameters
    if no_of_communities <= 0:
        raise ValueError("no_of_communities must be greater than 0")
    
    if no_of_communities > graph.vcount():
        raise ValueError("no_of_communities must be fewer than or equal to the number of vertices")
    
    # Check if graph is weighted (not supported)
    if graph.is_weighted():
        raise ValueError("Weighted graphs are not supported by the fluid communities algorithm")
    
    # Handle directed graphs - the algorithm works on undirected graphs
    # but can accept directed graphs (they are treated as undirected)
    if graph.is_directed():
        import warnings
        warnings.warn(
            "Directed graphs are treated as undirected in the fluid communities algorithm",
            UserWarning,
            stacklevel=2
        )
    
    membership = GraphBase.community_fluid_communities(graph, no_of_communities)
    return VertexClustering(graph, membership)
  
  
def _modularity(self, membership, weights=None, resolution=1, directed=True):
    """Calculates the modularity score of the graph with respect to a given
    clustering.

    The modularity of a graph w.r.t. some division measures how good the
    division is, or how separated are the different vertex types from each
    other. It's defined as M{Q=1/(2m)*sum(Aij-gamma*ki*kj/(2m)delta(ci,cj),i,j)}.
    M{m} is the number of edges, M{Aij} is the element of the M{A}
    adjacency matrix in row M{i} and column M{j}, M{ki} is the degree of
    node M{i}, M{kj} is the degree of node M{j}, and M{Ci} and C{cj} are
    the types of the two vertices (M{i} and M{j}), and M{gamma} is a resolution
    parameter that defaults to 1 for the classical definition of modularity.
    M{delta(x,y)} is one iff M{x=y}, 0 otherwise.

    If edge weights are given, the definition of modularity is modified as
    follows: M{Aij} becomes the weight of the corresponding edge, M{ki}
    is the total weight of edges adjacent to vertex M{i}, M{kj} is the
    total weight of edges adjacent to vertex M{j} and M{m} is the total
    edge weight in the graph.

    B{Reference}: MEJ Newman and M Girvan: Finding and evaluating community
    structure in networks. I{Phys Rev E} 69 026113, 2004.

    @param membership: a membership list or a L{VertexClustering} object
    @param weights: optional edge weights or C{None} if all edges are
      weighed equally. Attribute names are also allowed.
    @param resolution: the resolution parameter I{gamma} in the formula above.
      The classical definition of modularity is retrieved when the resolution
      parameter is set to 1.
    @param directed: whether to consider edge directions if the graph is directed.
      C{True} will use the directed variant of the modularity measure where the
      in- and out-degrees of nodes are treated separately; C{False} will treat
      directed graphs as undirected.
    @return: the modularity score
    """
    if isinstance(membership, VertexClustering):
        if membership.graph != self:
            raise ValueError("clustering object belongs to another graph")
        return GraphBase.modularity(
            self, membership.membership, weights, resolution, directed
        )
    else:
        return GraphBase.modularity(self, membership, weights, resolution, directed)


def _optimal_cluster_count_from_merges_and_modularity(
    graph, merges: Sequence[Tuple[int, int]], qs: List[float]
) -> float:
    """Helper function to find the optimal cluster count for a hierarchical
    clustering of a graph, given the merge matrix and the list of modularity
    values after each merge.

    Reverses the modularity vector as a side effect.
    """
    no_of_comps = graph.vcount() - len(merges)
    qs.reverse()
    return qs.index(max(qs)) + no_of_comps
