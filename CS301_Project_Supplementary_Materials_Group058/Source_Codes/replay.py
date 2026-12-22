"""Replay saved areas, without collecting or changing benchmark timings."""
import argparse
from multiprocessing import get_context
import csv
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction

from config import ROOT, RUN, SIZES, CRITICAL, seed_for
from measure import SOLVERS
from polygon import generate_points, polygon_area


def verify(item):
    (block, n), expected = item
    points = generate_points(n, seed_for('timing', n, block))
    for name, solver in SOLVERS.items():
        cycle, area = solver(points)
        if (area != expected[name] or polygon_area(cycle) != area
                or len(cycle) != n or set(cycle) != set(points)):
            raise ValueError(f'Mismatch in block {block}, n={n}, {name}')
    return len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', nargs='?', default=RUN)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    if not args.run.isidentifier() or args.jobs < 1:
        parser.error('Specify a valid run name and positive worker count')
    pairs = {}
    with (ROOT / args.run / 'raw.csv').open() as stream:
        for row in csv.DictReader(stream):
            b, n, name = int(row['block']), int(row['n']), row['method']
            pair = pairs.setdefault((b,n), {})
            if int(row['seed']) != seed_for('timing',n,b) or name in pair:
                raise ValueError(f'Unexpected seed or duplicate at {(b,n,name)}')
            pair[name] = Fraction(row['area'])
    keys = {(b,n) for b in range(1,max(CRITICAL)+1) for n in SIZES}
    if pairs.keys() != keys or any(p.keys() != SOLVERS.keys() for p in pairs.values()):
        raise ValueError('Incomplete or unexpected benchmark schedule')
    with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context('spawn')) as pool:
        count = sum(pool.map(verify, pairs.items()))
    print(f'Confirmed {count} areas and vertex sets on {len(pairs)} paired inputs.')


if __name__ == '__main__':
    main()
