"""Run from Source_Codes. Timing excludes generation, validation and I/O."""
import csv
import json
import math
import platform
from statistics import mean, stdev, linear_regression
from pathlib import Path
from time import perf_counter_ns
from polygon import generate_points, heuristic, brute_force, is_valid_polygon

root = Path(__file__).resolve().parents[1] / 'Experiment_Results'
csvdir = root/'csv'
(root/'environment.txt').write_text(platform.platform()+' Python '+platform.python_version()+'\n')
with (csvdir/'raw.csv').open('w') as f, (csvdir/'timing.csv').open('w') as out:
    raw, timing = csv.writer(f), csv.writer(out)
    raw.writerow(['n','seed','ns'])
    timing.writerow(['n','samples','mean_ms','half_width','lower','upper','relative'])
    x, y = [], []
    for n in (10,30,100,300,1000,3000,10000,30000):
        heuristic(generate_points(n, 58))
        times = []
        for i in range(60):
            seed = 58000000+n*100+i
            points = generate_points(n, seed)
            start = perf_counter_ns()
            p, area = heuristic(points)
            elapsed = perf_counter_ns()-start
            raw.writerow([n,seed,elapsed])
            times.append(elapsed/1e6)
        a = mean(times)
        b = 1.672*stdev(times)/math.sqrt(len(times))
        timing.writerow([n,len(times),a,b,a-b,a+b,b/a])
        print(n,a,b/a,flush=True)
        x.append(math.log(n))
        y.append(math.log(a))
    print(linear_regression(x,y))
with (csvdir/'quality.csv').open('w') as f, (root/'datasets/quality.jsonl').open('w') as data:
    writer = csv.writer(f)
    writer.writerow(['n','seed','optimal','heuristic','gap_pct'])
    for n in range(4,10):
        for i in range(20):
            seed = 58000+100*n+i
            points = generate_points(n,seed)
            p,a = heuristic(points)
            q,b = brute_force(points)
            assert is_valid_polygon(points,p) and is_valid_polygon(points,q) and a >= b
            writer.writerow([n,seed,float(b),float(a),float(100*(a-b)/b)])
            print(json.dumps(dict(seed=seed,points=points,exact=q,heuristic=p)),file=data)
