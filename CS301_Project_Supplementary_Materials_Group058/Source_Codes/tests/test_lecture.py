"""Lecture 10 black-box partitions and white-box decision tests."""
import csv
import io
import math
import os
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import config
import measure
import polygon


class Specifications(unittest.TestCase):
    def test_segments(self):
        # Lecture 15, pp. 18-21: include contact and collinear overlap.
        cases = [
            ((0,0),(4,4),(0,4),(4,0),True),
            ((0,0),(2,0),(2,0),(3,1),True),
            ((0,0),(4,0),(1,0),(3,0),True),
            ((0,0),(1,0),(2,0),(4,0),False),
            ((0,0),(2,2),(0,1),(2,3),False),
        ]
        for a,b,c,d,expected in cases:
            for edge in [(a,b,c,d),(d,c,b,a)]:
                with self.subTest(edge=edge):
                    self.assertEqual(polygon.intersects(*edge),expected)
        self.assertFalse(polygon.simple([(0,0),(2,0),(1,0),(0,2)]))

    def test_generation(self):
        with self.assertRaises(ValueError):
            polygon.generate_points(2)
        with self.assertRaises(ValueError):
            config.seed_for('quality', 4, -1)
        with self.assertRaises(ValueError):
            measure.dataset('unknown', 5, 0)

    def test_cli(self):
        out = io.StringIO()
        with patch.object(sys, 'argv', ['polygon.py','5','--seed','58509','--exact']), redirect_stdout(out):
            runpy.run_path('polygon.py',run_name='__main__')
        self.assertEqual([r.split()[0] for r in out.getvalue().splitlines()],
                         ['baseline','heuristic','brute_force'])


class Decisions(unittest.TestCase):
    def test_cutoff_and_budget(self):
        for n,expected in [(config.LOCAL_LIMIT,'local optimum'),
                           (config.LOCAL_LIMIT+1,'chain DP')]:
            points = [(i,i*i) for i in range(n)]
            self.assertEqual(polygon.solve(points)[2],expected)
        with patch.object(polygon,'ROUND_FACTOR',0):
            self.assertEqual(polygon.solve([(0,0),(1,0),(0,1)])[2:],('round cap',0))

    def test_retry_collinear(self):
        with patch.object(polygon.Random,'sample',side_effect=[[0,1,2],[0,1,100000]]):
            self.assertEqual(polygon.generate_points(3),[(0,0),(0,1),(1,0)])

    def test_local_overlap(self):
        a,b,c,d = (0,0),(2,0),(1,0),(0,2)
        self.assertFalse(polygon.feasible_move([a,b,c,d],[(a,b)]))

    def test_lecture_intervals(self):
        folder = config.ROOT/os.environ.get('CS301_RUN',config.RUN)
        with (folder/'raw.csv').open() as f:
            raw = list(csv.DictReader(f))
        for r in measure.lecture_intervals(raw):
            x = [int(v['ns'])/1e6 for v in raw
                 if int(v['n'])==r['n'] and v['method']==r['method']]
            m = sum(x)/len(x)
            se = math.sqrt(sum((v-m)**2 for v in x)/(len(x)*(len(x)-1)))
            self.assertEqual(r['df'],len(x)-1)
            self.assertAlmostEqual(r['se_ms'],se)
            self.assertAlmostEqual(r['upper'],m+r['t']*se)
            self.assertAlmostEqual(r['lower'],m-r['t']*se)
            self.assertLess(r['relative'],config.PRECISION)

    def test_benchmark_pipeline(self):
        # Synthetic clock exercises the harness only. No test data enter the study.
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), \
                patch.multiple(measure, SIZES=(4,), WARMUPS=1, CRITICAL={80:2.094}):
            root = Path(tmp)
            for name in ('base','resume','bad','wide'):
                (root/name).mkdir()
            ticks = [v for i in range(160) for v in (0,10000+i)]
            with patch.object(measure,'perf_counter_ns',side_effect=ticks):
                measure.benchmark(root/'base')
            measure.benchmark(root/'resume',root/'base')
            for name in ['direct.csv','timing.csv','raw.csv']:
                self.assertEqual((root/'base'/name).read_bytes(),(root/'resume'/name).read_bytes())
            bad = root/'bad/raw.csv'
            bad.write_text('block,n,seed,method,ns,area\n')
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                measure.benchmark(root/'resume',root/'bad')
            bad.write_text((root/'base/raw.csv').read_text().replace('1,4,','1,5,',1))
            with self.assertRaisesRegex(ValueError,'schedule'):
                measure.benchmark(root/'resume',root/'bad')
            with patch.object(measure,'PRECISION',0), self.assertRaises(RuntimeError):
                measure.benchmark(root/'wide',root/'base')

    def test_comparison_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp, patch.multiple(
                measure,QUALITY_SIZES=(5,),TRIALS=1,SHAPES=()):
            measure.compare(Path(tmp))
            with (Path(tmp)/'quality.csv').open() as f:
                row = next(csv.DictReader(f))
            self.assertLessEqual(float(row['exact']),float(row['improved']))

    def test_experiment_cli(self):
        with patch.object(sys, 'argv', ['measure.py','../invalid']), self.assertRaises(SystemExit):
            runpy.run_path('measure.py',run_name='__main__')
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), \
                patch.multiple(config, ROOT=Path(tmp), SIZES=(4,), WARMUPS=1,
                               QUALITY_SIZES=(4,), TRIALS=1, SHAPES=(),
                               PRECISION=1.0, CRITICAL={80:2.094}), \
                patch.object(sys, 'argv', ['measure.py','trial']), \
                patch('time.perf_counter_ns',side_effect=[v for i in range(160) for v in (0,10000+i)]):
            runpy.run_path('measure.py',run_name='__main__')
            self.assertTrue((Path(tmp)/'trial/environment.txt').is_file())
            with self.assertRaises(FileExistsError):
                runpy.run_path('measure.py',run_name='__main__')

    def test_reject_bad_solver_outputs(self):
        with patch.multiple(measure,QUALITY_SIZES=(5,),TRIALS=1,SHAPES=()):
            for cycle, area in [([], 1), ([(0,0),(4,0),(4,4),(0,4),(1,2)],14)]:
                with tempfile.TemporaryDirectory() as tmp, \
                        patch.object(measure,'dataset',return_value=[(0,0),(4,0),(4,4),(0,4),(1,2)]), \
                        patch.object(measure,'baseline',return_value=([(0,0),(4,0),(1,2),(4,4),(0,4)],10)), \
                        patch.object(measure,'solve',return_value=(cycle,area,'local optimum',0)):
                    with self.assertRaises(ValueError):
                        measure.compare(Path(tmp))
                    self.assertFalse((Path(tmp)/'quality.csv').exists())

    def test_dp_example(self):
        chain = list(enumerate([9,4,6,6,2,9,9]))
        improved, moves = polygon.optimize_chain(chain.copy(), 1)
        self.assertEqual(moves,2)
        self.assertEqual([x for x,_ in improved],[0,2,1,3,5,4,6])
        self.assertEqual(2*(polygon.polygon_area(chain)-polygon.polygon_area(improved)),9)
