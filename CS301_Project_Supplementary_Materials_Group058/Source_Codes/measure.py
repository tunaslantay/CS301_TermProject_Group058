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

from polygon import solve, baseline, heuristic, generate_points, brute_force, is_valid_polygon

from config import (ROOT, SIZES, BATCH, CRITICAL, PRECISION, QUALITY_SIZES,
                    TRIALS, SHAPES, SHAPE_SIZE, SHAPE_TRIALS, WARMUPS,
                    ORDER_SEED, seed_for, DIRECT_T)

SOLVERS = {'baseline': baseline, 'improved': heuristic}


def lecture_intervals(rows):
    """Lecture 10, slides 14-17. Each timed call is one observation."""
    for n in SIZES:
        for method in SOLVERS:
            times = [int(r['ns']) / 1e6 for r in rows
                     if int(r['n']) == n and r['method'] == method]
            count = len(times)
            m, sd = mean(times), stdev(times)
            se = sd / math.sqrt(count)
            t = DIRECT_T[count]
            b = t * se
            yield dict(n=n, method=method, samples=count, df=count-1, t=t,
                       mean_ms=m, sd_ms=sd, se_ms=se, half_width_ms=b,
                       lower=m-b, upper=m+b, relative=b/m)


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


def benchmark(folder, initial=None):
    rng = random.Random(ORDER_SEED)
    for i in range(WARMUPS):
        for n in SIZES:
            for solve in SOLVERS.values():
                solve(generate_points(n, seed_for('warmup', n, i)))
    raw = []
    # Reuse the complete pilot prefix only for an explicit extension.
    if initial:
        with (initial/'raw.csv').open() as f:
            raw = list(csv.DictReader(f))
        if len(raw) != min(CRITICAL)*len(SIZES)*len(SOLVERS):
            raise ValueError('Incomplete prefix')

    prefix = iter(raw.copy())
    for block in range(1, max(CRITICAL)+1):
        for n in rng.sample(SIZES, len(SIZES)):
            seed = seed_for('timing', n, block)
            points = generate_points(n, seed)
            for method in rng.sample(list(SOLVERS), 2):
                if initial and block <= min(CRITICAL):
                    row = next(prefix)
                    if (int(row['block']),int(row['n']),int(row['seed']),row['method']) != (block,n,seed,method):
                        raise ValueError('Prefix schedule does not match configuration')
                    continue
                solve = SOLVERS[method]
                start = perf_counter_ns()
                result = solve(points)
                elapsed = perf_counter_ns() - start
                area = float(result[1])
                del result
                raw.append(dict(block=block, n=n, seed=seed, method=method, ns=elapsed, area=area))
        if block in CRITICAL:
            summary = list(summarize(raw))
            precision = max(t['relative'] for t in summary)
            print(block, 'blocks, maximum relative half-width', precision, flush=True)
            # Fixed final count. The first look is diagnostic only.
    save(folder/'raw.csv', raw)
    save(folder/'timing.csv', summary)
    save(folder/'direct.csv', list(lecture_intervals(raw)))
    if precision >= PRECISION:
        raise RuntimeError('Precision target missed. Records preserved for diagnosis.')


def dataset(group, n, seed):
    rng = random.Random(seed)
    if group == 'quality':
        return generate_points(n, seed)
    if group == 'grid':
        return [divmod(i,4) for i in rng.sample(range(16),n)]
    if group == 'convex':
        return [(i,i*i) for i in rng.sample(range(100),n)]
    if group == 'thin':
        return [(1000*i, rng.randrange(5)) for i in range(n-1)]+[(1000*n,11)]
    if group == 'clustered':
        return [(x+1000000*(i%2),y) for i,(x,y) in enumerate(generate_points(n,seed))]
    raise ValueError(group)


def instances():
    for n in QUALITY_SIZES:
        for i in range(TRIALS):
            yield 'quality', n, seed_for('quality',n,i)
    for group in SHAPES:
        for i in range(SHAPE_TRIALS):
            yield group, SHAPE_SIZE, seed_for(group,SHAPE_SIZE,i)


def compare(folder):
    records = []
    with (folder/'quality.jsonl').open('x') as out:
        for group, n, seed in instances():
            points = dataset(group,n,seed)
            cycles = dict(seed=seed, points=points)
            row = dict(group=group,n=n,seed=seed)
            for name, solver in [('exact', brute_force), ('baseline',baseline), ('improved',solve)]:
                p, area, *details = solver(points)
                if details:
                    row['stop'],row['moves'] = details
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
    if len(sys.argv) not in (2,3) or not all(v.isidentifier() for v in sys.argv[1:]):
        raise SystemExit('Usage: python3 measure.py NEW_RUN [PREFIX_RUN]')
    name = sys.argv[1]
    folder = ROOT/name
    folder.mkdir()
    (folder/'environment.txt').write_text(
        f'{platform.system()} {platform.machine()}, Python {platform.python_version()}')
    benchmark(folder, ROOT/sys.argv[2] if len(sys.argv)>2 else None)
    compare(folder)
