"""Verify raw batches, replay the study and check local and chain moves."""
import csv
import json
import os
import unittest
from itertools import permutations
from random import Random

from config import (RUN, ROOT, SIZES, LOCAL_LIMIT, ROUND_FACTOR, PRECISION,
                    CRITICAL, seed_for)
from polygon import (baseline, heuristic, is_valid_polygon, polygon_area, cross,
                     feasible_move, proposals, simple, generate_points, solve,
                     optimize_chain, intersects)
from measure import dataset, instances, SOLVERS, summarize

folder = ROOT/os.getenv('CS301_RUN', RUN)


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def reference_area(points):
    """Independent enumeration by prefix extension with illegal edges removed."""
    # No edge of a simple cycle may pass through another input point.
    edges = [(a,b) for a,b in permutations(points,2)
             if not any(min(a,b)<c<max(a,b) and not cross(a,b,c) for c in points)]
    conflicts = {(a,b): {(c,d) for c,d in edges
                          if cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0}
                 for a,b in edges}

    def extend(last, left, blocked, twice):
        if not left:
            closing = (last, points[0])
            if closing in conflicts and closing not in blocked:
                yield abs(twice)/2
        for v in left:
            edge = (last,v)
            if edge in conflicts and edge not in blocked:
                yield from extend(v, left-{v}, blocked | conflicts[edge],
                                  twice+cross(points[0], last, v))
    return min(extend(points[0], set(points[1:]), set(), 0))


class Results(unittest.TestCase):
    def test_json(self):
        p = [[0,0],[1,0],[0,1]]
        self.assertTrue(is_valid_polygon(p,p))
        self.assertFalse(is_valid_polygon(p,p[:-1]))
        self.assertFalse(is_valid_polygon(p,[p[0]]*3))
        self.assertFalse(is_valid_polygon(p,[None]*3))

    def test_local_checks(self):
        for n in (4, 7, 10, 16, 17, LOCAL_LIMIT):
            for seed in range(3):
                points = generate_points(n, seed)
                p,a = baseline(points)
                for q, added in proposals(p):
                    self.assertEqual(feasible_move(q, added), simple(q))
                q,b = heuristic(points)
                self.assertTrue(is_valid_polygon(points,q))
                self.assertLessEqual(b,a)

    def test_chain_optimum(self):
        # Enumerate every disjoint window subset on a short monotone chain.
        for seed in range(50):
            p = sorted(generate_points(11,seed))
            def options(start, q):
                yield q
                for i in range(start,len(q)-2):
                    a,b,c,d = q[i-1:i+3]
                    if cross(a,c,b) and cross(c,b,d) and not intersects(a,c,b,d):
                        yield from options(i+3,q[:i]+[c,b]+q[i+2:])
            for sign in (-1,1):
                def cost(q):
                    return sign*sum(cross((0,0),a,b) for a,b in zip(q,q[1:]))
                q,_ = optimize_chain(p.copy(),sign)
                self.assertEqual(cost(q),min(map(cost,options(1,p))))

    def test_large_and_degenerate(self):
        for n in (LOCAL_LIMIT+1, 60, 150, 500):
            for seed in range(5):
                points = [divmod(i,32) for i in Random(seed).sample(range(1024),n)]
                q,b = heuristic(points)
                self.assertTrue(is_valid_polygon(points,q))
                self.assertLessEqual(b,baseline(points)[1])
                self.assertEqual(b,polygon_area(q))

    def test_quality(self):
        rows = read(folder/'quality.csv')
        with (folder/'quality.jsonl').open() as stream:
            for row,d,(group,n,seed) in zip(rows,map(json.loads,stream),instances(),strict=True):
                self.assertEqual((group,n,seed),(row['group'],int(row['n']),int(row['seed'])))
                self.assertEqual(seed,d['seed'])
                points = dataset(group,n,seed)
                self.assertEqual(points,list(map(tuple,d['points'])))
                exact = reference_area(points)
                self.assertEqual(exact,float(row['exact']))
                for name in ['exact',*SOLVERS]:
                    q = d[name]
                    self.assertTrue(is_valid_polygon(d['points'],q))
                    area = polygon_area(q)
                    self.assertEqual(float(row[name]),area)
                    if name in SOLVERS:
                        self.assertEqual(SOLVERS[name](points),(list(map(tuple,q)),area))
                        self.assertAlmostEqual(float(row[name+'_gap']),100*(area/exact-1))
                q,a,reason,moves = solve(points)
                self.assertEqual((reason,moves),(row['stop'],int(row['moves'])))
                if reason=='local optimum':
                    self.assertFalse(any(polygon_area(t)<a and feasible_move(t,e)
                                         for t,e in proposals(q)))
                if reason=='round cap':
                    self.assertEqual(moves,ROUND_FACTOR*n)
                self.assertLessEqual(exact,a)
                self.assertLessEqual(a,float(row['baseline']))

    def test_chain_quality(self):
        # The chain DP is also compared with the exact minimum on small sets.
        rows = read(folder/'quality.csv')
        for row,saved in zip(rows, read(folder/'chain_quality.csv'), strict=True):
            points = dataset(row['group'],int(row['n']),int(row['seed']))
            cycle,area,stop,moves = solve(points, limit=0)
            self.assertTrue(is_valid_polygon(points,cycle))
            self.assertEqual(stop,'chain DP')
            self.assertEqual((row['seed'],row['exact']),(saved['seed'],saved['exact']))
            self.assertEqual((float(saved['chain']),int(saved['moves'])),(area,moves))
            self.assertAlmostEqual(float(saved['chain_gap']),100*(float(area)/float(row['exact'])-1))
            self.assertLessEqual(float(row['exact']),area)
            self.assertLessEqual(area,float(row['baseline']))

    def test_seed_uniqueness(self):
        seeds = [seed_for('timing',n,b) for n in SIZES for b in range(1,max(CRITICAL)+1)]
        seeds.extend(s for _,_,s in instances())
        self.assertEqual(len(seeds),len(set(seeds)))

    def test_timing(self):
        raw = read(folder/'raw.csv')
        stored = read(folder/'timing.csv')
        blocks = int(stored[0]['samples'])
        expected = {(b,n,m) for b in range(1,blocks+1) for n in SIZES for m in SOLVERS}
        self.assertEqual(len(raw), len(expected))
        areas = {}
        for row in raw:
            b,n = int(row['block']),int(row['n'])
            expected.remove((b,n,row['method']))
            self.assertEqual(int(row['seed']),seed_for('timing',n,b))
            self.assertGreater(int(row['ns']),0)
            areas.setdefault((b,n),{})[row['method']] = float(row['area'])
        # Replay one full block across all sizes, including the largest case.
        for n in SIZES:
            points = generate_points(n,seed_for('timing', n, 1))
            for name,solver in SOLVERS.items():
                cycle,area = solver(points)
                self.assertEqual(area,areas[1,n][name])
                self.assertEqual(area,polygon_area(cycle))
                self.assertEqual(sorted(points),sorted(cycle))
        for pair in areas.values():
            self.assertTrue(0 < pair['improved'] <= pair['baseline'])
        for a,b in zip(stored,summarize(raw),strict=True):
            self.assertEqual(a['method'],b['method'])
            for key in b.keys()-{'method'}:
                self.assertAlmostEqual(float(a[key]),b[key])
            self.assertLess(b['relative'],PRECISION)
