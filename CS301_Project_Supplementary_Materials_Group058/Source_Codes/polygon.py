"""Simple polygonization of distinct integer coordinate pairs."""
from fractions import Fraction
from itertools import permutations
from random import Random


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def check(points):
    p = [tuple(v) for v in points]
    if any(len(v) != 2 or any(type(x) is not int for x in v) for v in p):
        raise ValueError("Expected integer pairs")
    if len(set(p)) != len(p) or len(p) < 3:
        raise ValueError("Need at least three points without duplicates")
    if not any(cross(p[0], p[1], v) for v in p):
        raise ValueError("Collinear input")
    return p


def polygon_area(p):
    return Fraction(abs(sum(cross((0, 0), p[i-1], v)
                            for i, v in enumerate(p))), 2)


def intersects(a, b, c, d):
    for k in (0, 1):
        if max(a[k], b[k]) < min(c[k], d[k]) or max(c[k], d[k]) < min(a[k], b[k]):
            return False
    return (cross(a,b,c)*cross(a,b,d) <= 0 and
            cross(c,d,a)*cross(c,d,b) <= 0)


def simple(p):
    for i, b in enumerate(p):
        a = p[i-1]
        c = p[(i+1) % len(p)]
        if cross(a,b,c) == 0 and not (a < b < c or c < b < a):
            return False
        for j in range(i+2, len(p)):
            if i == 0 and j == len(p)-1:
                continue
            if intersects(a,b,p[j-1],p[j]):
                return False
    return True


def is_valid_polygon(points, p):
    return len(p) >= 3 and len(p) == len(set(p)) == len(points) and set(p) == set(points) and simple(p)


def brute_force(points):
    first, *rest = sorted(check(points))
    best = None
    for order in permutations(rest):
        if order[0] > order[-1]:
            continue
        p = [first, *order]
        if simple(p):
            area = polygon_area(p)
            if best is None or area < best[1]:
                best = p, area
    return best


DIRECTIONS = [(1,0),(0,1),(1,1),(1,-1),(2,1),(2,-1),(1,2),(1,-2)]


def candidate(points, u, v):
    # Lexicographic tie break equals an infinitesimal rotation of the projection.
    p = sorted(points, key=lambda t: (u*t[0]+v*t[1], u*t[1]-v*t[0]))
    left, right, on = [], [], []
    for t in p[1:-1]:
        side = cross(p[0], p[-1], t)
        (left if side > 0 else right if side < 0 else on).append(t)
    # Assign chord points to the right unless all off-line points are right.
    if not left:
        left, right = right, left
    if on:
        right_set = set(right + on)
        right = [t for t in p if t in right_set]
    return [p[0], *left, p[-1], *reversed(right)]


def heuristic(points):
    p = check(points)
    return min(((q, polygon_area(q)) for q in
                (candidate(p, *d) for d in DIRECTIONS)), key=lambda pair: pair[1])


def generate_points(n, seed=None):
    if n < 3:
        raise ValueError("Need at least three points")
    rng = Random(seed)
    while True:
        p = [divmod(i, 100000) for i in rng.sample(range(10**10), n)]
        if any(cross(p[0], p[1], t) for t in p):
            return p


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("n", type=int)
    parser.add_argument("--seed", type=int, default=58)
    parser.add_argument("--exact", action="store_true", help="Factorial time; use small n")
    args = parser.parse_args()
    data = generate_points(args.n, args.seed)
    for solver in ([heuristic, brute_force] if args.exact else [heuristic]):
        cycle, area = solver(data)
        print(solver.__name__, area, cycle)
