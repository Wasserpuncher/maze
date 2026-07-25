# maze

A tiny, dependency-free generator, solver, and ASCII renderer for **perfect
mazes** in pure Python (standard library only).

A *perfect maze* is a maze with **exactly one path between any two cells** —
no loops, no closed-off regions. In graph terms, a perfect maze is a
**spanning tree** of the grid graph whose vertices are the cells and whose
edges are the passages between orthogonally adjacent cells.

## What it does

- `generate(w, h, seed=None) -> Maze` — builds a perfect maze using a
  **randomized depth-first search (recursive backtracker)**. This algorithm
  visits every cell exactly once and carves exactly one passage per newly
  discovered cell, so the result is provably a spanning tree. Deterministic
  when `seed` is set.
- `solve(maze, start, end) -> list[cell]` — returns the shortest path as a
  list of cells using **breadth-first search (BFS)**. In a perfect maze this
  shortest path is also the unique simple path.
- `render(maze, path=None) -> str` — renders the maze as ASCII art. Walls are
  `#`, open cells are spaces, the solution path is `*`, with `S` (start) and
  `E` (end) markers.

## CLI

```
python maze.py [w] [h] [--seed N] [--solve]
```

Examples:

```
python maze.py                     # 15x15 default maze, random each run
python maze.py 20 10 --seed 42     # deterministic 20x10 maze
python maze.py 20 10 --seed 42 --solve   # same maze with solution drawn
```

Sample output (`python maze.py 8 5 --seed 7 --solve`):

```
#################
#S**#  ***#  ***#
###*###*#*###*#*#
# #*****#*****#*#
# #############*#
#   #     #*****#
# ### # ###*#####
# #   #   #*#   #
# # ##### #*### #
#       #  ****E#
#################

Path length: 20 cells (from (0,0) to (7,4))
```

(The `*` trail is the unique path from `S` at the top-left to `E` at the
bottom-right. Exact layout depends on the seed.)

## Tests

```
python -m unittest -v
```

The test suite is **hermetic** (fixed seeds, no I/O, no network) and verifies
the core mathematical claim that *perfect = spanning tree* for 20 randomly
sized mazes (widths/heights 2..40), by checking all three tree properties
explicitly:

1. **Edge count** is exactly `w*h - 1`.
2. **Connected** — a BFS from one corner reaches all `w*h` cells.
3. **Acyclic** — an independent union-find pass confirms no passage ever
   joins two already-connected components.

Connected *and* `V-1` edges already implies acyclic; the union-find check is
an independent confirmation. Further tests verify unique paths (BFS length ==
tree distance, every step a genuine passage, no repeated cells), solver
correctness, and the edge cases 1x1, 1xN, Nx1.

## What it does NOT do

- **Only perfect mazes.** No loops, no "braid" mazes, no multiply-connected
  mazes. Every maze produced is a spanning tree by construction.
- **Only rectangular grid mazes.** No hex/triangular/circular grids, no 3D,
  no arbitrary graph shapes, no weighted passages.
- **ASCII only.** No image/PNG/SVG output, no colors, no GUI, no animation.
- **Not optimized for huge mazes.** Everything is plain dict-based Python held
  in memory; fine for thousands of cells, not tuned for millions. The DFS is
  iterative (no recursion-depth limit issue), but there is no streaming or
  chunking for very large grids.
- **Single algorithm.** Generation is randomized DFS only (Kruskal/union-find
  was an allowed alternative but is not implemented); solving is BFS only.
- **No entrances/exits carved into the outer wall.** Start and end are cells,
  not gaps in the border.

## License

MIT — see [LICENSE](LICENSE).
