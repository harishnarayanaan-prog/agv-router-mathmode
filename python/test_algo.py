"""Unit tests for the AGV router reference code."""
import math
import unittest

import algo


class TestAlgo(unittest.TestCase):
    def test_quick_4x4(self):
        g = algo.build_grid(4, 4)
        for mode in ["dist", "turn", "full"]:
            ht = algo.cost_to_go(g, (3, 3), mode)
            p = algo.plan(g, (0, 0), 0, (3, 3), algo.Reservations(), ht, mode)
            self.assertIsNotNone(p)
            self.assertEqual(p[0][0], (0, 0))
            self.assertEqual(p[-1][0], (3, 3))

    def test_worked_example_13_1(self):
        # 4x4 grid, (0,0) heading East to (3,3): 3 east + 3 north = 6 m, 1 turn L-shape
        g = algo.build_grid(4, 4)
        ht = algo.cost_to_go(g, (3, 3), "full")
        p = algo.plan(g, (0, 0), 0, (3, 3), algo.Reservations(), ht, "full")
        m = algo.metrics(p)
        self.assertEqual(m["turns"], 1)
        self.assertAlmostEqual(m["time"], 5 * 2.0 + (2.0 + math.pi / 2 + 0.6), places=6)
        self.assertAlmostEqual(m["energy"], 5 * 5.0 + (5.0 + 1.2 * (math.pi / 2) + 0.9), places=6)

    def test_conflict_free_two_agvs(self):
        g = algo.build_grid(5, 5)
        agents = [((0, 2), 0, (4, 2)), ((4, 2), 2, (0, 2))]
        paths = algo.solve(g, agents, mode="full", K=5, repair_iters=10, seed=42)
        self.assertIsNotNone(paths)
        # Check no two AGVs occupy same vertex at same step
        occupied = {}
        for i, path in paths.items():
            for v, h, t, sp in path:
                if (v, t) in occupied:
                    self.fail(f"Vertex conflict at {v}, t={t} between {occupied[(v, t)]} and {i}")
                occupied[(v, t)] = i


if __name__ == "__main__":
    unittest.main()
