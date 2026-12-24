"""Simple polygonization of distinct integer coordinate pairs."""
from fractions import Fraction
from itertools import permutations
from random import Random
from config import LOCAL_LIMIT, ROUND_FACTOR, MAX_LENGTH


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
    try:
        points, p = check(points), check(p)
    except (TypeError, ValueError):
        return False
    return set(p) == set(points) and simple(p)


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


def candidate(points, u, v, *, split=False):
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
    cycle = [p[0], *left, p[-1], *reversed(right)]
    return (cycle, len(left)+1) if split else cycle


def best_sweep(points):
    points = check(points)
    best = None
    for direction in DIRECTIONS:
        p, cut = candidate(points, *direction, split=True)
        area = polygon_area(p)
        if best is None or area < best[1]:
            best = p, area, cut
    return best


def baseline(points):
    return best_sweep(points)[:2]


def feasible_move(p, added):
    """The parent is simple. Only new edges can introduce intersections."""
    for a, b in added:
        for j, d in enumerate(p):
            c = p[j-1]
            if (a,b) == (c,d):
                continue
            if b == c or d == a:
                x, y, z = (a,b,d) if b == c else (c,d,b)
                if cross(x,y,z) == 0 and not (x < y < z or z < y < x):
                    return False
            elif intersects(a,b,c,d):
                return False
    return True


def proposals(p):
    """All short cyclic reversals and forward relocations."""
    n = len(p)
    for start in range(n):
        r = p[start:] + p[:start]
        for length in range(2, min(n-1, MAX_LENGTH+1)):
            q = r[:length][::-1] + r[length:]
            yield q, [(q[-1],q[0]), (q[length-1],q[length])]
            if length > 2:
                q = r[1:length] + r[:1] + r[length:]
                yield q, [(q[-1],q[0]), (q[length-2],q[length-1]),
                          (q[length-1],q[length])]


def optimize_chain(chain, sign):
    """Maximum total area saving from disjoint three-edge windows.

    Windows may share an endpoint. Each stays in its original projection
    interval, so independent valid swaps cannot cross one another.
    """
    n = len(chain)
    gain = [0] * n
    take = bytearray(n)
    for i in range(3, n):
        a, b, c, d = chain[i-3:i+1]
        gain[i] = gain[i-1]
        # Old minus new oriented double area, using a as triangle origin.
        saving = sign * (cross(a,b,c) + cross(a,c,d) - cross(a,c,b) - cross(a,b,d))
        if saving + gain[i-3] <= gain[i]:
            continue
        if intersects(a,c,b,d) or not cross(a,c,b) or not cross(c,b,d):
            continue
        gain[i] = saving + gain[i-3]
        take[i] = 1
    i = n-1
    moves = 0
    while i >= 3:
        if take[i]:
            chain[i-2], chain[i-1] = chain[i-1], chain[i-2]
            moves += 1
            i -= 3
        else:
            i -= 1
    return chain, moves


def solve(points, limit=LOCAL_LIMIT):
    """Return cycle, area, stopping condition and accepted move count.

    Inputs with more than limit points use the chain DP. limit=0 forces it.
    """
    p, area, cut = best_sweep(points)
    n = len(p)
    if n > limit:
        sign = 1 if sum(cross((0,0),p[i-1],v) for i,v in enumerate(p)) > 0 else -1
        first, a = optimize_chain(p[:cut+1], sign)
        second, b = optimize_chain(p[cut:]+p[:1], sign)
        q = first[:-1] + second[:-1]
        return q, polygon_area(q), 'chain DP', a+b
    for step in range(ROUND_FACTOR*n):
        best, value = p, area
        for q, added in proposals(p):
            score = polygon_area(q)
            if score < value and feasible_move(q, added):
                best, value = q, score
        if value == area:
            return p, area, 'local optimum', step
        p, area = best, value
    return p, area, 'round cap', ROUND_FACTOR*n


def heuristic(points):
    return solve(points)[:2]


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
    for solver in ([baseline, heuristic, brute_force] if args.exact else [heuristic]):
        cycle, area = solver(data)
        print(solver.__name__, area, cycle)
