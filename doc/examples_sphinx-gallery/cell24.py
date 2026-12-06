"""
.. _tutorials-cell24:

=================
The 24-cell in 3D
=================

The 24-cell is a regular four-dimensional polytope with 24 vertices and 96
edges. We build its graph from the unit Hurwitz quaternions, then use a Schlegel
projection to draw it in three dimensions. The orange octahedron is the outer
cell of the projection.
"""

from itertools import combinations, product
from math import sqrt

import igraph as ig
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Line3DCollection

# %%
# Join vertices one unit apart in 4D. We double the coordinates of the eight
# axis points and the sixteen points with coordinates :math:`\pm 1/2` so the
# squared distance test uses integers.
axis_points = [
    tuple(2 * sign if i == axis else 0 for i in range(4))
    for axis in range(4)
    for sign in (-1, 1)
]
doubled_vertices = axis_points + list(product((-1, 1), repeat=4))
edges = [
    (u, v)
    for (u, point_u), (v, point_v) in combinations(enumerate(doubled_vertices), 2)
    if sum((a - b) ** 2 for a, b in zip(point_u, point_v)) == 4
]
graph = ig.Graph(n=len(doubled_vertices), edges=edges)
assert graph.vcount() == 24 and graph.ecount() == 96
assert graph.degree() == [8] * 24

# %%
# Project onto the octahedral cell in the plane :math:`w + x = 1`. The viewpoint
# :math:`(0.9, 0.9, 0, 0)` lies just beyond this cell on its outward normal. For
# each vertex, intersect the ray from the viewpoint with the plane, then
# express the result in the plane's orthonormal basis. The vertex order of the
# resulting :class:`igraph.Layout` matches the graph's vertex IDs.
projected = []
outer = set()
for vertex, point in enumerate(doubled_vertices):
    w, x, y, z = (coordinate / 2 for coordinate in point)
    ray_fraction = (1.8 - 1) / (1.8 - w - x)
    projected.append(
        tuple(ray_fraction * component / sqrt(2) for component in (w - x, y + z, y - z))
    )
    if w + x == 1:
        outer.add(vertex)
layout = ig.Layout(projected, dim=3)

# %%
# Draw the edges and vertices with Matplotlib's 3D axes. Highlight the six
# vertices of the outer octahedron and the edges between them.
inner_segments = []
outer_segments = []
for u, v in graph.get_edgelist():
    segments = outer_segments if u in outer and v in outer else inner_segments
    segments.append((layout[u], layout[v]))

fig, ax = plt.subplots(figsize=(6, 6), subplot_kw={"projection": "3d"})
fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
for segments, vertices, color, line_width, point_size in (
    (
        inner_segments,
        [v for v in range(graph.vcount()) if v not in outer],
        "tab:blue",
        1,
        22,
    ),
    (outer_segments, sorted(outer), "tab:orange", 2, 44),
):
    ax.add_collection3d(
        Line3DCollection(segments, colors=color, linewidths=line_width, alpha=0.75)
    )
    ax.scatter(
        *zip(*(layout[v] for v in vertices)),
        color=color,
        s=point_size,
        depthshade=False,
    )

limits = (-0.75, 0.75)
ax.set(xlim=limits, ylim=limits, zlim=limits)
ax.set_box_aspect((1, 1, 1), zoom=1.4)
ax.set_proj_type("ortho")
ax.view_init(elev=17, azim=-31)
ax.set_axis_off()
plt.show()
