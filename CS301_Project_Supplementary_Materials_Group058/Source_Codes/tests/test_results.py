"""Reconcile the saved experiment with its inputs and both solvers."""
import csv
import json
import os
import unittest
from polygon import (baseline, heuristic, is_valid_polygon, polygon_area,
                     feasible_move, proposals, simple, generate_points)
from measure import ROOT, SIZES, SOLVERS, summarize

folder = ROOT/os.getenv('CS301_RUN', 'paired')


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


class Results(unittest.TestCase):
    def test_json(self):
        p = [[0,0],[1,0],[0,1]]
        self.assertTrue(is_valid_polygon(p,p))
        self.assertFalse(is_valid_polygon(p,p[:-1]))
        self.assertFalse(is_valid_polygon(p,[p[0]]*3))
        self.assertFalse(is_valid_polygon(p,[None]*3))

    def test_local_checks(self):
        for n in (4, 7, 10, 16, 17, 60, 150):
            for seed in range(6):
                points = generate_points(n, seed)
                p,a = baseline(points)
                for q, added in proposals(p):
                    self.assertEqual(feasible_move(q, added), simple(q))
                q,b = heuristic(points)
                self.assertTrue(is_valid_polygon(points,q))
                self.assertLessEqual(b,a)

    def test_quality(self):
        reference = {int(t['seed']): t for t in read(ROOT/'original/csv/quality.csv')}
        rows = read(folder/'quality.csv')
        self.assertEqual(len(rows), len(reference))
        self.assertEqual({int(t['seed']) for t in rows}, set(reference))
        with (folder/'quality.jsonl').open() as stream:
            for row, d in zip(rows,map(json.loads,stream),strict=True):
                seed = int(row['seed'])
                self.assertEqual(seed,d['seed'])
                points = generate_points(int(row['n']), seed)
                self.assertEqual(points,list(map(tuple,d['points'])))
                exact = float(reference[seed]['optimal'])
                self.assertEqual(exact,float(row['exact']))
                self.assertEqual(float(reference[seed]['heuristic']),float(row['baseline']))
                for name in ['exact',*SOLVERS]:
                    q = d[name]
                    self.assertTrue(is_valid_polygon(d['points'],q))
                    area = polygon_area(q)
                    self.assertEqual(float(row[name]),area)
                    if name in SOLVERS:
                        self.assertEqual(SOLVERS[name](points),(list(map(tuple,q)),area))
                        self.assertAlmostEqual(float(row[name+'_gap']),100*(area/exact-1))
                self.assertLessEqual(exact,float(row['improved']))
                self.assertLessEqual(float(row['improved']),float(row['baseline']))

    def test_timing(self):
        raw = read(folder/'raw.csv')
        stored = read(folder/'timing.csv')
        blocks = int(stored[0]['samples'])
        expected = {(b,n,m) for b in range(1,blocks+1) for n in SIZES for m in SOLVERS}
        self.assertEqual(len(raw), len(expected))
        for row in raw:
            b,n = int(row['block']),int(row['n'])
            expected.remove((b,n,row['method']))
            self.assertEqual(int(row['seed']),58000000+n*100+b)
            self.assertGreater(int(row['ns']),0)
        for a,b in zip(stored,summarize(raw),strict=True):
            self.assertEqual(a['method'],b['method'])
            for key in b.keys()-{'method'}:
                self.assertAlmostEqual(float(a[key]),b[key])
            self.assertLess(b['relative'],.1)
