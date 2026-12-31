"""Hermetic unit tests for maze.py.

The central mathematical claim we verify is:

    A perfect maze is a SPANNING TREE of the grid graph.

A graph on V vertices is a tree iff ANY TWO of these three hold (and then
all three hold):
    (1) it is connected,
    (2) it is acyclic,
    (3) it has exactly V - 1 edges.

We check all three explicitly, and additionally verify acyclicity
independently with a union-find pass (no edge joins two already-connected
components).
"""

import random
import unittest

import maze as M


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def all_cells(mz):
    return list(mz.cells.keys())


def bfs_reachable(mz, start):
    """Set of cells reachable from start through open passages (BFS)."""
    seen = {start}
    queue = [start]
    while queue:
        cur = queue.pop()
        for nb in mz.neighbors_open(cur):
            if nb not in seen:
                seen.add(nb)
                queue.append(nb)
    return seen


class UnionFind:
    def __init__(self, items):
        self.parent = {it: it for it in items}

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        """Return True if a and b were already connected (=> cycle)."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return True
        self.parent[ra] = rb
        return False


def tree_distance(mz, a, b):
    """Unique path length in the maze-tree, computed via BFS parent walk.

    Because the maze is a tree, BFS from `a` yields the unique simple path to
    every other node; its length is the tree distance.
    """
    prev = {a: None}
    queue = [a]
    while queue:
        cur = queue.pop(0)
        if cur == b:
            break
        for nb in mz.neighbors_open(cur):
            if nb not in prev:
                prev[nb] = cur
                queue.append(nb)
    if b not in prev:
        return None
    d = 0
    node = b
    while prev[node] is not None:
        d += 1
        node = prev[node]
    return d


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestPerfectIsSpanningTree(unittest.TestCase):
    """Verify perfect-maze == spanning-tree over many sizes and seeds."""

    def _random_sizes(self, n, lo=2, hi=40, seed=12345):
        rng = random.Random(seed)
        return [(rng.randint(lo, hi), rng.randint(lo, hi)) for _ in range(n)]

    def test_edge_count_connected_acyclic(self):
        for idx, (w, h) in enumerate(self._random_sizes(20)):
            with self.subTest(w=w, h=h):
                seed = 1000 + idx
                mz = M.generate(w, h, seed=seed)
                v = w * h
                edges = mz.edges()

                # (3) exactly V - 1 edges
                self.assertEqual(
                    len(edges), v - 1,
                    f"expected {v - 1} edges, got {len(edges)}")

                # (1) connected: BFS reaches every cell
                reached = bfs_reachable(mz, (0, 0))
                self.assertEqual(
                    len(reached), v,
                    f"BFS reached {len(reached)} of {v} cells")
                self.assertEqual(set(reached), set(all_cells(mz)))

                # (2) acyclic via union-find: no edge joins two already-
                # connected components.
                uf = UnionFind(all_cells(mz))
                for a, b in edges:
                    cycle = uf.union(a, b)
                    self.assertFalse(
                        cycle,
                        f"edge {a}-{b} closes a cycle (not a tree)")

                # Connected + (V-1) edges => acyclic (redundant confirmation).
                self.assertEqual(len(edges), v - 1)

    def test_symmetric_passages(self):
        """Every open passage is symmetric (A->B open iff B->A open)."""
        for idx in range(5):
            mz = M.generate(10 + idx, 8 + idx, seed=555 + idx)
            for cell in mz.cells:
                for nb in mz.neighbors_open(cell):
                    self.assertIn(
                        cell, mz.neighbors_open(nb),
                        f"passage {cell}->{nb} not symmetric")

    def test_deterministic_seed(self):
        a = M.generate(20, 15, seed=42)
        b = M.generate(20, 15, seed=42)
        self.assertEqual(a.cells, b.cells)
        c = M.generate(20, 15, seed=43)
        self.assertNotEqual(a.cells, c.cells)


class TestUniquePath(unittest.TestCase):
    """In a tree there is exactly one simple path between any two cells."""

    def test_bfs_path_matches_tree_distance(self):
        rng = random.Random(999)
        for idx in range(10):
            w = rng.randint(5, 30)
            h = rng.randint(5, 30)
            mz = M.generate(w, h, seed=2000 + idx)
            cells = all_cells(mz)
            for _ in range(10):
                start = rng.choice(cells)
                end = rng.choice(cells)
                path = M.solve(mz, start, end)

                # A path exists (connected maze).
                self.assertTrue(path, f"no path {start}->{end}")
                self.assertEqual(path[0], start)
                self.assertEqual(path[-1], end)

                # Each step is a genuine passage (no wall crossed).
                for u, v in zip(path, path[1:]):
                    self.assertTrue(
                        mz.is_open(u, v),
                        f"step {u}->{v} crosses a wall")
                    # adjacency
                    self.assertEqual(
                        abs(u[0] - v[0]) + abs(u[1] - v[1]), 1,
                        f"step {u}->{v} not to an adjacent cell")

                # BFS length == unique tree distance.
                td = tree_distance(mz, start, end)
                self.assertEqual(
                    len(path) - 1, td,
                    f"BFS len {len(path) - 1} != tree dist {td}")

    def test_path_no_repeated_cells(self):
        """The unique simple path visits no cell twice."""
        rng = random.Random(7)
        mz = M.generate(25, 25, seed=321)
        cells = all_cells(mz)
        for _ in range(20):
            start = rng.choice(cells)
            end = rng.choice(cells)
            path = M.solve(mz, start, end)
            self.assertEqual(
                len(path), len(set(path)),
                "path contains a repeated cell")


class TestSolver(unittest.TestCase):
    """solve() returns a valid shortest (== unique) path."""

    def test_solver_corners(self):
        for idx in range(8):
            w = 4 + idx * 3
            h = 6 + idx * 2
            mz = M.generate(w, h, seed=4000 + idx)
            start = (0, 0)
            end = (w - 1, h - 1)
            path = M.solve(mz, start, end)

            # Connected from start to end.
            self.assertEqual(path[0], start)
            self.assertEqual(path[-1], end)

            # Every step a passage.
            for u, v in zip(path, path[1:]):
                self.assertTrue(mz.is_open(u, v))

            # Length equals BFS shortest distance (recomputed independently).
            td = tree_distance(mz, start, end)
            self.assertEqual(len(path) - 1, td)

    def test_solve_same_cell(self):
        mz = M.generate(10, 10, seed=11)
        self.assertEqual(M.solve(mz, (3, 3), (3, 3)), [(3, 3)])

    def test_solve_invalid_cell(self):
        mz = M.generate(5, 5, seed=1)
        with self.assertRaises(ValueError):
            M.solve(mz, (0, 0), (99, 99))


class TestEdgeCases(unittest.TestCase):
    def test_invalid_carve_does_not_change_either_cell(self):
        maze = M.Maze(1, 1)
        for a, b in [((0, 0), (1, 0)), ((-1, 0), (0, 0))]:
            with self.assertRaises(ValueError):
                maze.carve(a, b)
            self.assertEqual(maze.cells, {(0, 0): 0})


    def test_one_by_one(self):
        mz = M.generate(1, 1, seed=1)
        self.assertEqual(len(mz.edges()), 0)   # V-1 = 0
        self.assertEqual(bfs_reachable(mz, (0, 0)), {(0, 0)})
        self.assertEqual(M.solve(mz, (0, 0), (0, 0)), [(0, 0)])
        # render should not crash and should contain the single cell.
        out = M.render(mz)
        self.assertIn("#", out)

    def test_one_by_n(self):
        for n in (1, 2, 5, 20):
            mz = M.generate(1, n, seed=n)
            self.assertEqual(len(mz.edges()), n - 1)
            self.assertEqual(len(bfs_reachable(mz, (0, 0))), n)
            path = M.solve(mz, (0, 0), (0, n - 1))
            self.assertEqual(len(path), n)  # straight corridor

    def test_n_by_one(self):
        for n in (1, 2, 5, 20):
            mz = M.generate(n, 1, seed=n)
            self.assertEqual(len(mz.edges()), n - 1)
            self.assertEqual(len(bfs_reachable(mz, (0, 0))), n)
            path = M.solve(mz, (0, 0), (n - 1, 0))
            self.assertEqual(len(path), n)

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            M.generate(0, 5)
        with self.assertRaises(ValueError):
            M.generate(5, -1)


class TestRender(unittest.TestCase):

    def test_render_dimensions(self):
        mz = M.generate(7, 4, seed=2)
        out = M.render(mz)
        lines = out.split("\n")
        self.assertEqual(len(lines), 4 * 2 + 1)
        self.assertTrue(all(len(ln) == 7 * 2 + 1 for ln in lines))

    def test_render_path_markers(self):
        mz = M.generate(8, 8, seed=3)
        path = M.solve(mz, (0, 0), (7, 7))
        out = M.render(mz, path)
        self.assertIn("S", out)
        self.assertIn("E", out)


if __name__ == "__main__":
    unittest.main()
