import unittest
from itertools import combinations, product
from polygon import (brute_force, heuristic, candidate, DIRECTIONS, cross,
                     polygon_area, is_valid_polygon, generate_points)


class PolygonTests(unittest.TestCase):
    def test_invalid(self):
        for p in [[], [(0,0),(1,2)], [(1,1)]*3, [(0,0),(1,1),(3,3)],
                  [(0,0),(0,1),(1,0),(1,0)], [(0,0),(0,1),(0.5,1)]]:
            for solver in (heuristic, brute_force):
                with self.assertRaises(ValueError):
                    solver(p)

    def test_known(self):
        for points, expected in [([(0,0),(1,0),(0,1)],0.5),
                                 ([(0,0),(4,0),(4,4),(0,4)],16),
                                 ([(0,0),(4,0),(4,4),(0,4),(1,2)],10)]:
            self.assertEqual(brute_force(points)[1], expected)
            self.assertGreaterEqual(heuristic(points)[1], expected)

    def test_grid(self):
        for n in range(3,10):
            for points in combinations(product(range(3), repeat=2),n):
                if not any(cross(*points[:2],v) for v in points):
                    continue
                self.assertTrue(is_valid_polygon(points, heuristic(points)[0]))
                for d in DIRECTIONS:
                    self.assertTrue(is_valid_polygon(points,candidate(points,*d)))

    def test_rejections(self):
        for p in [[(0,0),(2,2),(0,2),(2,0)],[(0,0),(2,0),(1,0),(0,1)],
                  [(0,0),(4,0),(4,4),(2,0),(0,4)]]:
            self.assertFalse(is_valid_polygon(p,p))

    def test_metamorphic(self):
        for seed in range(100):
            p = generate_points(15,seed)
            q,a = heuristic(p)
            self.assertTrue(is_valid_polygon(p,q))
            self.assertEqual(a,polygon_area(q[::-1]))
            self.assertEqual(heuristic(p[::-1]), (q,a))
            self.assertEqual(heuristic([(3*x-500000,3*y) for x,y in p])[1],9*a)
