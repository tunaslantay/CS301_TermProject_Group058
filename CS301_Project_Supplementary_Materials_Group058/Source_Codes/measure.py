"""Run paired experiments in a new directory, never over an existing run."""
import csv
import json
import math
import platform
import random
import sys
from pathlib import Path
from statistics import mean, stdev, correlation
from time import perf_counter_ns

from polygon import baseline, heuristic, generate_points, brute_force, is_valid_polygon

ROOT = Path(__file__).resolve().parents[1] / 'Experiment_Results'
SOLVERS = {'baseline': baseline, 'improved': heuristic}
SIZES = (10, 16, 17, 30, 100, 300, 1000, 3000, 10000, 30000)
# Two planned looks, each with two-sided 95% Student intervals.
CRITICAL = {80: 2.094, 160: 2.023}
BATCH = 4


def summarize(rows):
    for n in SIZES:
        for method in SOLVERS:
            times = [int(r['ns'])/1e6 for r in rows
                     if int(r['n']) == n and r['method'] == method]
            a = mean(times)
            batches = [mean(times[i:i+BATCH]) for i in range(0, len(times), BATCH)]
            b = CRITICAL[len(times)] * stdev(batches) / math.sqrt(len(batches))
            yield dict(n=n, method=method, samples=len(times), mean_ms=a,
                       lower=a-b, upper=a+b, relative=b/a,
                       lag1=correlation(batches[:-1], batches[1:]))


def save(path, records):
    with path.open('x', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=records[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def benchmark(folder):
    rng = random.Random(58058)
    for i in range(4):
        for n in SIZES:
            for solve in SOLVERS.values():
                solve(generate_points(n, 100*i+n))
    raw = []
    for block in range(1, max(CRITICAL)+1):
        for n in rng.sample(SIZES, len(SIZES)):
            seed = 58000000 + n*100 + block
            points = generate_points(n, seed)
            for method in rng.sample(list(SOLVERS), 2):
                solve = SOLVERS[method]
                start = perf_counter_ns()
                result = solve(points)
                elapsed = perf_counter_ns() - start
                del result
                raw.append(dict(block=block, n=n, seed=seed, method=method, ns=elapsed))
        if block in CRITICAL:
            summary = list(summarize(raw))
            precision = max(t['relative'] for t in summary)
            print(block, 'blocks, maximum relative half-width', precision, flush=True)
            if precision < .1:
                break
    save(folder/'raw.csv', raw)
    save(folder/'timing.csv', summary)
    if precision >= .1:
        raise RuntimeError('Precision target missed. Records preserved for diagnosis.')


def compare(folder):
    records = []
    with (folder/'quality.jsonl').open('x') as out:
        for n in range(4,10):
            for i in range(20):
                seed = 58000 + 100*n + i
                points = generate_points(n, seed)
                cycles = dict(seed=seed, points=points)
                row = dict(n=n, seed=seed)
                for name, solve in [('exact', brute_force), *SOLVERS.items()]:
                    p, area = solve(points)
                    if not is_valid_polygon(points, p):
                        raise ValueError((seed, name))
                    cycles[name] = p
                    row[name] = float(area)
                    if name != 'exact':
                        row[name+'_gap'] = 100*(float(area)-row['exact'])/row['exact']
                if not row['exact'] <= row['improved'] <= row['baseline']:
                    raise ValueError(seed)
                print(json.dumps(cycles), file=out)
                records.append(row)
    save(folder/'quality.csv', records)


if __name__ == '__main__':
    name = sys.argv[1]
    if not name.isidentifier():
        raise ValueError('Use a new identifier as the run name')
    folder = ROOT/name
    folder.mkdir()
    (folder/'environment.txt').write_text(
        f'{platform.system()} {platform.machine()}, Python {platform.python_version()}')
    benchmark(folder)
    compare(folder)
