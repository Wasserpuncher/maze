"""maze.py - Generator, solver, and ASCII renderer for perfect mazes.

A "perfect maze" is a maze in which there is exactly one path between any
two cells: no loops, no isolated regions. In graph terms the maze is a
*spanning tree* of the grid graph whose vertices are the cells and whose
edges are the possible passages between orthogonally adjacent cells.

Pure Python standard library only.
"""

from __future__ import annotations

import random
import sys
from collections import deque

# Direction bit flags stored per cell describing which walls are OPEN
# (i.e. a passage exists from this cell towards that neighbour).
N = 1
S = 2
E = 4
W = 8

# (dx, dy, this-cell-bit, opposite-cell-bit)
_DIRS = [
    (0, -1, N, S),
    (0, 1, S, N),
    (1, 0, E, W),
    (-1, 0, W, E),
]

_OPPOSITE = {N: S, S: N, E: W, W: E}


class Maze:
    """A rectangular grid maze.

    Attributes:
        w, h: width and height in cells.
        cells: dict mapping (x, y) -> bitmask of OPEN directions.

    A passage between two adjacent cells is symmetric: if cell A has the E
    bit set towards B, then B has the W bit set towards A.
    """

    def __init__(self, w: int, h: int):
        if w < 1 or h < 1:
            raise ValueError("maze dimensions must be >= 1")
        self.w = w
        self.h = h
        self.cells = {(x, y): 0 for x in range(w) for y in range(h)}

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.w and 0 <= y < self.h

    def carve(self, a: tuple[int, int], b: tuple[int, int]) -> None:
        """Open a passage between adjacent cells a and b (both directions)."""
        if a not in self.cells or b not in self.cells:
            raise ValueError("passage endpoints must be inside the maze")
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        for ddx, ddy, bit, opp in _DIRS:
            if (ddx, ddy) == (dx, dy):
                self.cells[a] |= bit
                self.cells[b] |= opp
                return
        raise ValueError(f"cells {a} and {b} are not orthogonally adjacent")

    def is_open(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        """True iff there is a passage (no wall) between adjacent cells a, b."""
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        for ddx, ddy, bit, _ in _DIRS:
            if (ddx, ddy) == (dx, dy):
                return bool(self.cells[a] & bit)
        return False

    def neighbors_open(self, cell: tuple[int, int]) -> list[tuple[int, int]]:
        """Cells reachable from `cell` through an open passage."""
        x, y = cell
        result = []
        for dx, dy, bit, _ in _DIRS:
            if self.cells[cell] & bit:
                result.append((x + dx, y + dy))
        return result

    def edges(self) -> list[tuple[tuple[int, int], tuple[int, int]]]:
        """All open passages as undirected edges (each listed once).

        Canonicalised so a < b to avoid double counting.
        """
        seen = set()
        for cell in self.cells:
            for nb in self.neighbors_open(cell):
                edge = (cell, nb) if cell < nb else (nb, cell)
                seen.add(edge)
        return sorted(seen)


def generate(w: int, h: int, seed: int | None = None) -> Maze:
    """Generate a perfect maze via randomized iterative DFS (recursive
    backtracker).

    The recursive backtracker produces a spanning tree: it visits every cell
    exactly once and carves exactly one passage per newly discovered cell, so
    the result has (w*h - 1) edges, is connected, and is acyclic.

    Deterministic for a given `seed`.
    """
    maze = Maze(w, h)
    rng = random.Random(seed)

    start = (0, 0)
    visited = {start}
    stack = [start]

    while stack:
        current = stack[-1]
        cx, cy = current
        unvisited = []
        for dx, dy, _bit, _opp in _DIRS:
            nb = (cx + dx, cy + dy)
            if maze.in_bounds(*nb) and nb not in visited:
                unvisited.append(nb)
        if unvisited:
            nxt = rng.choice(unvisited)
            maze.carve(current, nxt)
            visited.add(nxt)
            stack.append(nxt)
        else:
            stack.pop()

    return maze


def solve(maze: Maze, start: tuple[int, int], end: tuple[int, int]) -> list[tuple[int, int]]:
    """Return the shortest path from start to end as a list of cells (BFS).

    In a perfect maze this shortest path is also the *unique* simple path.
    Returns an empty list if no path exists (never happens for a connected
    perfect maze, but defensively handled).
    """
    if start not in maze.cells or end not in maze.cells:
        raise ValueError("start/end must be valid cells")
    if start == end:
        return [start]

    queue = deque([start])
    prev = {start: None}
    while queue:
        cur = queue.popleft()
        if cur == end:
            break
        for nb in maze.neighbors_open(cur):
            if nb not in prev:
                prev[nb] = cur
                queue.append(nb)

    if end not in prev:
        return []

    path = []
    node = end
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()
    return path


def render(maze: Maze, path: list[tuple[int, int]] | None = None) -> str:
    """Render the maze as ASCII art.

    Walls are '#'. Cell interiors are spaces, or '*' when on the given path
    (start marked 'S', end marked 'E'). The grid is drawn at 2x+1 resolution:
    each cell occupies one character, separated by wall characters.
    """
    path_set = set(path) if path else set()
    start = path[0] if path else None
    end = path[-1] if path else None

    grid_w = maze.w * 2 + 1
    grid_h = maze.h * 2 + 1
    grid = [["#"] * grid_w for _ in range(grid_h)]

    for (x, y), bits in maze.cells.items():
        gx, gy = x * 2 + 1, y * 2 + 1
        if (x, y) == start:
            grid[gy][gx] = "S"
        elif (x, y) == end:
            grid[gy][gx] = "E"
        elif (x, y) in path_set:
            grid[gy][gx] = "*"
        else:
            grid[gy][gx] = " "
        # Open the wall cell between this cell and its neighbours.
        if bits & N:
            grid[gy - 1][gx] = _seg_char((x, y), (x, y - 1), path_set)
        if bits & S:
            grid[gy + 1][gx] = _seg_char((x, y), (x, y + 1), path_set)
        if bits & E:
            grid[gy][gx + 1] = _seg_char((x, y), (x + 1, y), path_set)
        if bits & W:
            grid[gy][gx - 1] = _seg_char((x, y), (x - 1, y), path_set)

    return "\n".join("".join(row) for row in grid)


def _seg_char(a: tuple[int, int], b: tuple[int, int], path_set: set) -> str:
    """Character for the wall-gap between two cells: '*' if both are on the
    path (so the path line stays continuous), else space."""
    if a in path_set and b in path_set:
        return "*"
    return " "


def _main(argv: list[str]) -> int:
    positional: list[str] = []
    seed = None
    do_solve = False

    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--solve":
            do_solve = True
        elif a.startswith("--seed="):
            seed = int(a.split("=", 1)[1])
        elif a == "--seed":
            i += 1
            if i < len(argv):
                seed = int(argv[i])
        elif a.startswith("--"):
            pass  # unknown flag, ignore
        else:
            positional.append(a)
        i += 1

    w = int(positional[0]) if len(positional) >= 1 else 15
    h = int(positional[1]) if len(positional) >= 2 else 15

    maze = generate(w, h, seed=seed)
    path = None
    if do_solve:
        path = solve(maze, (0, 0), (w - 1, h - 1))

    print(render(maze, path))
    if do_solve and path:
        print(f"\nPath length: {len(path)} cells "
              f"(from (0,0) to ({w - 1},{h - 1}))")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
