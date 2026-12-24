"""Compare the chain DP with the exact minimum on the saved small instances.

The solver only uses the chain DP above LOCAL_LIMIT points, where the exact
minimum is not available. Here it is forced on the small sets of quality.csv.
"""
import csv
import sys

from config import ROOT, RUN
from measure import dataset, save
from polygon import is_valid_polygon, solve


def compare_chain(folder):
    records = []
    with (folder/'quality.csv').open() as stream:
        for row in csv.DictReader(stream):
            points = dataset(row['group'], int(row['n']), int(row['seed']))
            cycle, area, _, moves = solve(points, limit=0)
            if not is_valid_polygon(points, cycle):
                raise ValueError(row['seed'])
            exact = float(row['exact'])
            records.append(dict(group=row['group'], n=row['n'], seed=row['seed'],
                                exact=row['exact'], chain=float(area),
                                chain_gap=100*(float(area)-exact)/exact, moves=moves))
    save(folder/'chain_quality.csv', records)


if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv) > 1 else RUN
    if not name.isidentifier():
        raise SystemExit('Usage: python3 chain_quality.py RUN')
    compare_chain(ROOT/name)
