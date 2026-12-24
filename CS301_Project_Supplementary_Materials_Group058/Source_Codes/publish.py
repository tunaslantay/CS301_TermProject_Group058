"""Build the report and the presentation from the saved results of one run."""
import json
import subprocess
import sys
from html import escape
from math import exp
from pathlib import Path
from statistics import mean

from reportlab.lib.colors import HexColor, black
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (CondPageBreak, Flowable, KeepTogether, PageBreak, Paragraph,
                                Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle)

import figures as f
from config import (LOCAL_LIMIT, MAX_LENGTH, ROUND_FACTOR, SHAPE_SIZE, SHAPE_TRIALS, WARMUPS)
from figures import (averages, bold, families, format_area, gap_list, gaps, hits, ink, methods,
                     names, normal, quality_sizes, results, run, savings, teal, timing, titles, trials)
from polygon import brute_force, generate_points, heuristic, is_valid_polygon

here = Path(__file__).resolve().parent
root = here.parents[1]

# Run the tests first, so the report never describes a failing version.
# --no-tests reuses the saved test results, for example after a text change.
if '--no-tests' not in sys.argv:
    subprocess.run([sys.executable, 'check_coverage.py', run], cwd=here, check=True)
coverage = json.loads((results/'coverage.json').read_text())
modules = {k: v['summary'] for k, v in coverage['files'].items()}
modules['Total'] = coverage['totals']
tests_run = (results/'tests.txt').read_text().split('Ran ')[-1].split()[0]
environment = (results/'environment.txt').read_text().strip()

f.results.joinpath('graphs').mkdir(exist_ok=True)
for kind in f.drawings:
    canvas = Canvas(str(results/'graphs'/(kind+'.pdf')), pagesize=(f.WIDTH, f.HEIGHT), invariant=1)
    f.draw(canvas, kind, 0, 0)
    canvas.save()

n_max, n_fit = f.sizes[-1], f.large[0]['n']
n_small = quality_sizes[-1]
total = trials*len(quality_sizes)
precision = max(t['relative'] for t in timing)
last = timing[-1]
ratio = {n: f.mean_ms[n]/f.base_ms[n] for n in f.sizes}
saved = {n: mean(v) for n, v in savings.items()}
formula = f'{exp(f.intercept):.5f}'
square = [(0, 0), (4, 0), (4, 4), (0, 4), (1, 2)]


# ---------- report ----------

body = ParagraphStyle('body', fontName=normal, fontSize=10.5, leading=15.5, textColor=black,
                      alignment=TA_JUSTIFY, spaceAfter=8)
item = ParagraphStyle('item', parent=body, leftIndent=16, bulletIndent=4, spaceAfter=4)
box = ParagraphStyle('box', parent=body, leftIndent=12, rightIndent=12, spaceBefore=2)
caption = ParagraphStyle('caption', parent=body, fontSize=9.5, leading=13, alignment=TA_CENTER,
                         spaceBefore=3, spaceAfter=12)
code_style = ParagraphStyle('code', fontName='Courier', fontSize=9.3, leading=12.6, textColor=black,
                            leftIndent=14, spaceBefore=2, spaceAfter=10)
levels = [ParagraphStyle('h1', fontName=bold, fontSize=16, leading=21, textColor=black, spaceBefore=12, spaceAfter=8),
          ParagraphStyle('h2', fontName=bold, fontSize=13, leading=18, textColor=black, spaceBefore=8, spaceAfter=5),
          ParagraphStyle('h3', fontName=bold, fontSize=11.5, leading=16, textColor=black, spaceBefore=5, spaceAfter=4)]
story = []


def head(title, level=0):
    story.append(CondPageBreak([150, 110, 90][level]))
    story.append(Paragraph(title, levels[level]))
    story[-1].keepWithNext = True


class Whole(Paragraph):
    """A paragraph that moves to the next page instead of being divided."""
    def split(self, width, height):
        return []


def p(text, style=body):
    story.append(Whole(text, style))


def items(*texts):
    for text in texts:
        story.append(Whole(text, item, bulletText='•'))
    story.append(Spacer(1, 5))


def code(title, text):
    story.append(KeepTogether([Paragraph(f'<b>{title}</b>', body), Preformatted(text, code_style)]))


class Drawing(Flowable):
    def __init__(self, kind, scale=.9):
        super().__init__()
        self.kind, self.scale = kind, scale
        self.width, self.height = f.WIDTH*scale, f.HEIGHT*scale
        self.hAlign = 'CENTER'

    def draw(self):
        f.draw(self.canv, self.kind, 0, 0, self.scale)


counters = {'Figure': 0, 'Table': 0}


def number(kind, text):
    counters[kind] += 1
    return Paragraph(f'<b>{kind} {counters[kind]}.</b> {text}', caption)


def figure(kind, text, scale=.9):
    story.append(KeepTogether([Drawing(kind, scale), number('Figure', text)]))


def table(text, header, data, widths=None, left=1):
    grid = Table([header]+data, colWidths=widths, hAlign='CENTER')
    grid.setStyle(TableStyle([
        ('FONT', (0, 0), (-1, 0), bold, 9), ('FONT', (0, 1), (-1, -1), normal, 9),
        ('TEXTCOLOR', (0, 0), (-1, -1), black),
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#EDEDED')),
        ('GRID', (0, 0), (-1, -1), .5, HexColor('#999999')),
        ('ALIGN', (left, 0), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)]))
    story.append(KeepTogether([number('Table', text), grid, Spacer(1, 12)]))


# Cover, same layout as the course template
cover = ParagraphStyle('cover', fontName=normal, fontSize=18, leading=30, alignment=TA_CENTER, textColor=black)
frame = Table([[Paragraph('CS301<br/>2026-2027 Fall', cover)]], colWidths=[400])
frame.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 1, black),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 12)]))
story += [Spacer(1, 120), frame, Spacer(1, 70), Paragraph('Project Report', cover),
          Spacer(1, 30),
          Paragraph('Group 058', cover), Spacer(1, 6)]
for name in names.split(','):
    story.append(Paragraph(escape(name.strip()), ParagraphStyle('member', parent=cover, fontSize=14, leading=22)))
story.append(PageBreak())

head('1. Problem Description')
head('1.1 Overview', 1)
p('In this problem we are given a set of points in the plane. A <b>polygonization</b> of these points is a '
  'simple polygon that uses every given point exactly once as a vertex. In other words, we start from a point, '
  'visit all the other points and come back to the start, and the edges are not allowed to cross or touch each '
  'other. Only two consecutive edges can meet, and they meet only at their common endpoint.')
p('The same points can usually be connected in many different ways, and each way can give a different area. In '
  'the <b>Minimum Area Polygonization</b> problem we want the polygon with the smallest area. It is similar to '
  'the Traveling Salesman Problem because we again look for a good visiting order of the points. The '
  'difference is that the cost is the enclosed area and not the length of the tour, and that crossing edges are '
  'forbidden.')
p('We assume that the coordinates are integers, all points are different and the points are not all on one '
  'line. If they were all on one line, no polygon would exist. We allow a vertex with a 180 degree angle, so '
  'the polygon can go straight through a point.')

head('1.2 Decision Problem', 1)
p('<b>Input:</b> a set S of n points with integer coordinates and a rational number K.<br/>'
  '<b>Question:</b> is there a simple polygon whose vertices are exactly the points of S and whose area is at '
  'most K?', box)

head('1.3 Optimization Problem', 1)
p('<b>Input:</b> a set S of n points with integer coordinates.<br/>'
  '<b>Output:</b> a simple polygon whose vertices are exactly the points of S and whose area is as small as '
  'possible.', box)
p('If the vertices in order are (x<sub>1</sub>, y<sub>1</sub>), ..., (x<sub>n</sub>, y<sub>n</sub>), we '
  'calculate the area with the shoelace formula, where the index n+1 means 1 again:')
p('Area = ½ · | Σ (x<sub>i</sub> · y<sub>i+1</sub> − x<sub>i+1</sub> · y<sub>i</sub>) |,   i = 1, ..., n', box)

head('1.4 Example Illustration', 1)
p('<b>Example 1, the order matters.</b> Take the corners of a 4 by 4 square A(0,0), B(4,0), C(4,4), D(0,4) and '
  'one more point E(1,2) inside it. If E is placed between D and A, the polygon loses a triangle of area 2 and '
  'has area 14. If E is placed between B and C, it loses a triangle of area 6 and has area 10 (Figure 1). '
  'Trying all orders shows that 10 is the minimum.')
figure('square', 'Two polygonizations of the same five points.', .82)
p('<b>Example 2, yes and no answers.</b> For the same five points, the answer of the decision problem is yes '
  'for K = 10, because the second polygon has area 10. For K = 9 the answer is no, because no polygonization '
  'is smaller than 10.')
p('<b>Example 3, only one solution.</b> If all points are corners of their convex hull, there is only one '
  'polygonization, which is the hull itself. For the points (0,0), (4,0), (5,3), (2,5), (−1,3) on the left of '
  'Figure 2, the only possible area is 21.')
p('<b>Example 4, an invalid order.</b> On the right of Figure 2, the corners of a square are visited in the '
  'order (0,0), (4,4), (4,0), (0,4). Two edges cross, so this is not a simple polygon and we cannot use it as a '
  'solution.')
figure('cases', 'A point set with a single polygonization, and an order that is not valid.', .82)

head('1.5 Real World Applications', 1)
items('<b>Shape and surface reconstruction.</b> Sometimes we only have sample points from the boundary of an '
      'object and want to get the boundary back. A polygonization is one possible boundary. In the 3D version, '
      'choosing the surface with minimum area was proposed for building object models from measured points [2].',
      '<b>Generating test data.</b> Random polygons on given vertices are used for testing geometric algorithms '
      '[3]. Polygonizations with a very small area are thin and have many narrow parts, so they can be hard '
      'test cases for such algorithms.',
      '<b>Land planning.</b> If a border has to pass through some fixed landmarks, the minimum area polygon '
      'shows the smallest land that such a border can enclose. In practice there would be more rules, for '
      'example a minimum width.')

head('1.6 Hardness of the Problem', 1)
p('<b>Theorem 1.</b> The decision version of Minimum Area Polygonization is NP-complete. Therefore, the '
  'optimization version is NP-hard.', box)
p('<b>Proof.</b> The problem is in NP. The certificate is the order of the points. We can check in O(n²) time '
  'that no two edges cross, and we can calculate the area in O(n) time.')
p('For the hardness we use the result of Fekete [1]. He proves that the problem GRID-EMPTY is NP-complete '
  '(Theorem 3.1 in [1]). In GRID-EMPTY we are given n points with integer coordinates, and we ask whether there '
  'is a simple polygon on these points that has no other integer point inside it or on its boundary. We reduce '
  'GRID-EMPTY to our problem by keeping the same points and choosing K = n/2 − 1.')
p('This works because of Pick’s theorem. If a polygon with integer vertices has I integer points inside and B '
  'integer points on the boundary, its area is I + B/2 − 1. All n given points are on the boundary, so B ≥ n '
  'and the area is at least n/2 − 1. The area is equal to n/2 − 1 exactly when I = 0 and B = n, which means '
  'that the polygon contains no other integer point. So the answer of GRID-EMPTY is yes if and only if there '
  'is a polygonization with area at most n/2 − 1. The reduction takes linear time. □')

head('2. Algorithm Description')
head('2.1 Brute Force Algorithm', 1)
head('2.1.1 Overview', 2)
p('The brute force algorithm tries every possible order of the points, throws away the orders that do not give '
  'a simple polygon, and keeps the one with the smallest area. The steps are:')
items('<b>Fix the first point.</b> A polygon does not change if we start from another vertex. So we fix one '
      'point as the start and only permute the remaining n − 1 points.',
      '<b>Skip reversed orders.</b> Reading an order backwards gives the same polygon. Among the two directions, '
      'we only keep the one where the second vertex is smaller than the last vertex (we compare x first, then '
      'y). After this step (n − 1)!/2 orders remain.',
      '<b>Check if the polygon is simple.</b> We go over the edges one by one and compare each edge with the '
      'later ones. If two edges that are not neighbors have a common point, the order is rejected immediately. '
      'If two neighboring edges are on the same line, they must continue in the same direction, otherwise they '
      'overlap.',
      '<b>Compare the area.</b> If the polygon is simple, we calculate its area with the shoelace formula and '
      'update the best solution.')
p('To test if two segments AB and CD have a common point, we use the cross product (B − A) × (C − A), which '
  'tells on which side of the line AB the point C is [6]. First we check the bounding boxes. If they are '
  'separate, there is no intersection. Otherwise the segments intersect when C and D are not strictly on the '
  'same side of AB, and A and B are not strictly on the same side of CD. We only use integers, so there is no '
  'rounding error.')
p('The number of orders grows very fast. It is 12 for 5 points, 360 for 7 points, 20,160 for 9 points and '
  '19,958,400 for 12 points. This is why we use this algorithm only up to 10 points.')
head('2.1.2 Pseudocode', 2)
code('Algorithm 1: Brute force', """BRUTE-FORCE(S)
    s = smallest point of S
    best = none, bestArea = infinity
    for each permutation R of S - {s}
        if first(R) > last(R)
            continue                      // reversed copy
        Q = s followed by R
        if SIMPLE(Q) and AREA(Q) < bestArea
            best = Q, bestArea = AREA(Q)
    return best, bestArea

SIMPLE(Q)                                 // Q = q1, ..., qn
    let e1 = (qn, q1) and ei = (q(i-1), qi) for i = 2, ..., n
    for i = 1 to n
        if ei and the next edge overlap
            return false
        for each later edge ej that is not a neighbor of ei
            if ei and ej have a common point
                return false
    return true""")
p('<b>Design technique.</b> This is an <b>exhaustive search</b> algorithm. It generates all candidate solutions '
  'and checks them one by one. It does not divide the problem into subproblems and it does not reuse any '
  'result, so it is not divide and conquer or dynamic programming.')

head('2.2 Heuristic Algorithm', 1)
head('2.2.1 Overview', 2)
p('Our heuristic has two stages. The first stage quickly builds a valid polygon. The second stage tries to make '
  'its area smaller without breaking it. We designed the combination ourselves, by using known ideas such as '
  '2-opt moves and dynamic programming.')
p('<b>Stage 1, directional sweeps.</b> We choose a direction and sort the points along it. Let A be the first and '
  'B be the last point. The line AB splits the other points into two groups. We go from A to B by visiting the '
  'points of one group in sorted order, and return from B to A by visiting the other group in reverse order '
  '(Figure 3). Points that are exactly on AB are all put in the same group. We repeat this for 8 directions, '
  '(1,0), (0,1), (1,1), (1,−1), (2,1), (2,−1), (1,2) and (1,−2), and keep the polygon with the smallest area.')
figure('sweep', 'A sweep in the horizontal direction. We go through 1, 2, 3 and return through 5, 4.', .82)
p(f'<b>Stage 2a, local search (n ≤ {LOCAL_LIMIT}).</b> For small inputs we try small changes on the polygon. We '
  f'take every group of 2 to {MAX_LENGTH} consecutive vertices and either reverse the group, which is the 2-opt '
  'move known from the TSP [4], or move the first vertex of the group to its end. In each round we look at all '
  'these changes and apply the one that gives the smallest area and still gives a simple polygon. We stop when '
  f'no change helps or after {ROUND_FACTOR}n rounds.')
p(f'<b>Stage 2b, chain DP (n > {LOCAL_LIMIT}).</b> One round of the local search takes quadratic time, so it is too '
  'slow for thousands of points. For larger inputs we use a cheaper method. The best sweep consists of two '
  'chains, one from A to B and one from B to A. For four consecutive vertices a, b, c, d of a chain, we can '
  'swap b and c, so the path becomes a, c, b, d. This saves some area or adds some area. A swap is legal if the '
  'edges ac and bd do not intersect and the new path does not turn back on the same line. Two swaps do not '
  'affect each other if their groups share no edge. We want to choose the set of such swaps with the largest '
  'total saving, and we find it with dynamic programming.')
p(f'We chose the limit {LOCAL_LIMIT} by hand, so that the local search stays fast. This means that small and large '
  'inputs are improved by different methods. For this reason we test the quality of both methods in Section 6.')
head('2.2.2 Pseudocode', 2)
code('Algorithm 2: Heuristic', f"""HEURISTIC(S)
    P = polygon with the smallest area among SWEEP(S, d) for the 8 directions d
    if n <= {LOCAL_LIMIT}
        return LOCAL-SEARCH(P)
    split P into its two chains C1 (A to B) and C2 (B to A)
    return CHAIN-DP(C1) joined with CHAIN-DP(C2)""")
code('Algorithm 3: Sweep in one direction', """SWEEP(S, (u, v))
    sort S by (u*x + v*y), break ties by (u*y - v*x)
    A = first point, B = last point
    L = points strictly on the left of AB, in sorted order
    R = points strictly on the right of AB, in sorted order
    if L is empty
        swap L and R
    add the points on AB to R, keep R sorted
    return A, L, B, reverse(R)""")
code('Algorithm 4: Local search', f"""LOCAL-SEARCH(P)
    repeat at most {ROUND_FACTOR}n times
        best = P
        for each group of 2 to min({MAX_LENGTH}, n-2) consecutive vertices of P
            for each Q in {{group reversed, first vertex moved to the end}}
                if AREA(Q) < AREA(best) and Q is still simple
                    best = Q
        if best = P
            return P
        P = best
    return P""")
code('Algorithm 5: Chain DP', """CHAIN-DP(C)                               // C = c0, ..., cm
    G[0] = G[1] = G[2] = 0
    for i = 3 to m
        a, b, c, d = c(i-3), c(i-2), c(i-1), c(i)
        G[i] = G[i-1]                     // no swap ends at i
        if swapping b and c is legal and G[i-3] + saving(a,b,c,d) > G[i]
            G[i] = G[i-3] + saving(a,b,c,d)
            mark i
    i = m
    while i >= 3
        if i is marked
            swap c(i-2) and c(i-1), i = i - 3
        else
            i = i - 1
    return C""")
p('In the local search, only the new edges have to be checked, because the other edges did not change.')
p('In the chain DP, G[i] is the largest total saving that we can get from the first vertices c<sub>0</sub>, ..., '
  'c<sub>i</sub>. The saving of a swap is found in constant time from the areas of the triangles abc, acd, acb '
  'and abd. Figure 4 and Table 1 show a small example. The chain has x coordinates 0 to 6 and y coordinates 9, '
  '4, 6, 6, 2, 9, 9. The savings in the table are doubled so that they are integers.')
figure('chain', 'The example chain before and after the swaps selected by the chain DP.', .82)
table('Values of the chain DP for the example. Only i = 3 to 6 can end a group.',
      ['i', 'Saving of the swap', 'G[i−1] (skip)', 'G[i−3] + saving (take)', 'G[i]'],
      [['3', '5', '0', '5', '5'], ['4', 'no improvement', '5', '-', '5'],
       ['5', '7', '5', '7', '7'], ['6', '4', '7', '9', '9']])
p('At i = 6 it is better to take 4 + G[3] = 9 than to keep G[5] = 7. So the algorithm swaps 4 with 5 and 1 with '
  '2, and saves 4.5 units of area. Taking only the best single swap would save 3.5.')
p('<b>Design techniques.</b>')
items('The sweep is a <b>constructive algorithm based on sorting</b>. It splits the points into two groups, but '
      'these groups are not solved recursively, so it is not divide and conquer.',
      'The local search uses <b>iterative improvement with a greedy choice</b>. In each round it takes the best '
      'change at that moment and never goes back.',
      'The chain DP uses <b>dynamic programming</b>. It has optimal substructure, because if the last swap is '
      'taken, the swaps before it must also be the best choice for the remaining part. The same values G[i−1] '
      'and G[i−3] are needed many times, so we store them in a table.')
p('Our algorithm is a heuristic and not an approximation algorithm, so we do not have a ratio bound to prove. '
  'According to the survey in [2], no constant factor approximation algorithm is known for this problem, and a '
  'PTAS does not exist unless P = NP.')

head('3. Algorithm Analysis')
head('3.1 Brute Force Algorithm', 1)
head('3.1.1 Correctness Analysis', 2)
p('<b>Theorem 2.</b> For every valid input, the brute force algorithm returns a simple polygon with the minimum '
  'area.', box)
p('<b>Proof.</b> Suppose that the algorithm returns Q, but there is a simple polygon P* on the same points with '
  'a smaller area. We can start P* from the fixed point s. In P* the two neighbors of s are different points, so '
  'exactly one of the two directions of P* passes the test for reversed copies. The loop goes over all '
  'permutations, therefore it also reaches this order. SIMPLE compares every pair of edges, so it accepts P* '
  'because P* is simple. At that moment the algorithm compares the area of P* with bestArea, and after this step '
  'bestArea is at most the area of P*. Since bestArea never increases, the returned polygon has area at most the '
  'area of P*. This is a contradiction. A valid input also has at least one simple polygon (Theorem 4), so the '
  'algorithm always returns a solution, and the solution is simple because only accepted orders are saved. □')
head('3.1.2 Time Complexity', 2)
p('A simple estimate is the following. There are (n − 1)! permutations and SIMPLE checks at most O(n²) pairs of '
  'edges, which gives O(n² · (n − 1)!) = O(n · n!). This bound is not tight, because most orders are rejected '
  'after a few checks.')
p('<b>Theorem 3.</b> The worst case running time of the brute force algorithm is Θ(n!).', box)
p('<b>Proof.</b> <b>Lower bound.</b> The algorithm generates all (n − 1)! permutations, and writing one '
  'permutation takes Ω(n) time. In total this is Ω(n · (n − 1)!) = Ω(n!).')
p('<b>Upper bound.</b> We count how many orders reach step i of the loop in SIMPLE. When step i starts, the '
  'edges e<sub>1</sub>, ..., e<sub>i−1</sub> have already been compared with all other edges. So they form a path '
  'on i points without any crossing. Ajtai et al. [5] proved that m points have at most c<super>m</super> '
  'crossing-free graphs for some constant c. (If some points are collinear, we can move them a tiny bit without '
  'creating a crossing, so the bound still holds.) Hence i chosen points can be ordered as such a path in at most '
  '2c<super>i</super> ways. The path contains the fixed point s, so there are C(n−1, i−1) ways to choose its '
  'points, and the other n − i points can come in any order. The number of orders that reach step i is at most')
p('C(n−1, i−1) · 2c<super>i</super> · (n − i)! = 2c<super>i</super> · (n − 1)! / (i − 1)!', box)
p('One step costs O(n), so the total cost of SIMPLE is O(n · (n − 1)!) · Σ 2c<super>i</super>/(i − 1)!. This sum '
  'is smaller than 2c · e<super>c</super>, which is a constant. The area is calculated only for the orders that '
  'finish all steps, and this costs O(n) for each of them, so it is covered by the same bound. Together with '
  'generating the permutations, the total time is O(n · (n − 1)!) = O(n!). □')
head('3.1.3 Space Complexity', 2)
p('The permutations are generated one at a time and are not stored together. We only keep the points, the '
  'current order and the best order. Therefore the space complexity is Θ(n).')

head('3.2 Heuristic Algorithm', 1)
head('3.2.1 Correctness Analysis', 2)
p('The heuristic does not always find the minimum area. Correctness here means that it always returns a valid '
  'polygonization.')
p('<b>Theorem 4.</b> For every valid input, the heuristic returns a simple polygon that uses every point exactly '
  'once. Its area is not larger than the area of the best sweep.', box)
p('<b>Proof.</b> We show that each stage gives a simple polygon.')
p('<b>Sweep.</b> Every point is put in exactly one place of the order, so all points are used once. Sorting by '
  'the main key and breaking ties by the second key is the same as sorting along a very slightly rotated '
  'direction in which all points have different positions. On the way from A to B the position always increases, '
  'so two edges of the same chain can only meet if they are consecutive, and then only at their common vertex. '
  'It remains to show that the two chains do not touch each other. The points are not all on one line, so after '
  'the possible swap the list L is not empty, and all of its points are strictly on one side of AB. So the first '
  'chain is strictly on this side except at A and B. The second chain is on the other side or on the line AB. '
  'Therefore, the chains meet only at A and B, and the polygon is simple.')
p('<b>Local search.</b> We use induction on the rounds. The starting polygon is simple. A change only reorders '
  'vertices and creates two or three new edges. The old edges did not touch each other before, and we compare '
  'each new edge with all other edges before accepting the change. So the polygon is simple after every round.')
p('<b>Chain DP.</b> A legal swap changes the path a, b, c, d into a, c, b, d. The new edges stay between the '
  'positions of a and d in the sweep direction, so they cannot reach the other groups of the same chain. Inside '
  'the group, only ac and bd are not neighbors, and we check that they do not intersect. We also check that '
  'neighboring edges do not overlap. All points of a chain are on the same side of AB, so the new edges are on '
  'the same side too and cannot touch the other chain. So the polygon stays simple after all selected swaps.')
p('Finally, the local search only accepts changes that decrease the area, and the chain DP can always choose no '
  'swap, which has saving 0. So the area never becomes larger than the area of the best sweep. □')
head('3.2.2 Time Complexity', 2)
p('We count each arithmetic operation as constant time and use the expected constant time of hash table '
  'operations.')
items('<b>Sweeps:</b> sorting takes Θ(n log n) time in the worst case. Splitting the points and calculating the '
      'area take Θ(n). We do this 8 times, which is a constant, so this stage takes Θ(n log n).',
      f'<b>Local search:</b> in one round there are n starting vertices and at most {2*MAX_LENGTH-3} changes for '
      'each of them. Calculating the area and checking the new edges take O(n) for each change. So a round takes '
      f'O(n²), and {ROUND_FACTOR}n rounds take O(n³). However, this part only runs when n ≤ {LOCAL_LIMIT}, so its '
      'cost is bounded by a constant.',
      '<b>Chain DP:</b> each group of four vertices takes constant time, and going back over the marks is linear. '
      'So it takes Θ(n).')
p('Therefore the worst case running time of the heuristic is <b>Θ(n log n)</b>, and it comes from sorting.')
head('3.2.3 Space Complexity', 2)
p('We store the points, the sorted lists, the current polygon and the arrays of the chain DP. All of them have '
  'linear size, so the space complexity is Θ(n).')

head('4. Sample Generation (Random Instance Generator)')
p('Our generator takes the number of points n and a seed. It chooses n different points uniformly at random from '
  'the integer grid with x and y between 0 and 99,999. To make sure that the points are different, we number all '
  '10<super>10</super> grid positions and sample n different numbers. The number k is the point with x = '
  'floor(k / 100000) and y = k mod 100000. If all chosen points are on one line, no polygon exists, so we sample '
  'again. This is extremely rare for large n.')
code('Algorithm 6: Random instance generator', """GENERATE-POINTS(n, seed)                  // n >= 3
    start the random number generator with seed
    repeat
        K = n different random integers from 0 to 10^10 - 1
        S = { (floor(k / 100000), k mod 100000) : k in K }
    until the points of S are not all on one line
    return S""")
p('The same seed always gives the same points. We saved the seed of every experiment, so all inputs can be '
  'generated again. The generator needs O(n) expected time.')

head('5. Experimental Analysis of The Performance (Performance Testing)')
p(f'<b>Setup.</b> We implemented the algorithms in Python and measured the running time of the heuristic for '
  f'{len(f.sizes)} input sizes between {f.sizes[0]} and {n_max:,} points. For each size we made {f.samples} '
  'measurements, and every measurement used a new random input from Section 4. The sizes were visited in random '
  f'order in every round. Before the experiment we ran {WARMUPS} warm-up rounds which are not counted. We only '
  'measured the solver, so generating the points is not included. The experiment ran on a single thread '
  f'({environment}).')
p(f'<b>Confidence intervals.</b> Let a be the sample mean and s the sample standard deviation of the N = '
  f'{f.samples} measurements for one size. The standard error is s / √N. We use the 95% confidence level, and '
  f'for N − 1 = {f.samples-1} degrees of freedom the t value is {last["t"]:.3f} [6]. So the interval is '
  f'[a − b, a + b] with b = {last["t"]:.3f} · s / √N. For example, for {n_max:,} points a = {last["mean_ms"]:.2f} '
  f'ms and s = {last["sd_ms"]:.2f} ms, so b = {last["half_width_ms"]:.2f} ms and b/a = {last["relative"]:.3f}.')
table('Mean running time of the heuristic with 95% confidence intervals.',
      ['n', 'Stage 2', 'Mean a (ms)', 'a − b (ms)', 'a + b (ms)', 'b/a'],
      [[f'{t["n"]:,}', 'local search' if t['n'] <= LOCAL_LIMIT else 'chain DP']
       + [f'{t[k]:.3f}' for k in ('mean_ms', 'lower', 'upper', 'relative')] for t in timing],
      [60, 80, 80, 80, 80, 60], 2)
p(f'All b/a values are below 0.1. The largest one is {precision:.3f}, so our intervals are narrow enough. We '
  'first took 80 measurements for each size and then added 80 more to make the results more reliable.')
p(f'<b>Fitted line.</b> The running time drops between {LOCAL_LIMIT} and {n_fit} points because the algorithm '
  'switches from the local search to the faster chain DP. One line cannot describe both parts, so we fitted the '
  f'line to the sizes from {n_fit} to {n_max:,}. We used a log-log plot (Figure 5). The least squares line is')
p(f'ln T(n) = {f.slope:.3f} · ln n − {abs(f.intercept):.3f},   R² = {f.r2:.3f}', box)
figure('time', f'Log-log plot of the running time for {n_fit} to {n_max:,} points.')
p('Taking the exponential of both sides gives the running time expression')
p(f'<b>T(n) ≈ {formula} · n<super>{f.slope:.2f}</super> ms.</b>', box)
p(f'So in this range the running time grows almost linearly. For the sizes {f.small[0]["n"]} to '
  f'{f.small[-1]["n"]}, where the local search runs, the same method gives an exponent of about '
  f'{f.small_slope:.1f}. This is between one quadratic round and the O(n³) worst case from Section 3.2.2.')

head('6. Experimental Analysis of the Quality')
p('<b>Comparison with the optimum.</b> We generated '
  f'{trials} random inputs for each size from {quality_sizes[0]} to {n_small} points and found the minimum area '
  'with the brute force algorithm. We measure the quality with the gap')
p('gap = 100 · (area of the solution − minimum area) / minimum area,', box)
p('so a gap of 0 means that the solution is optimal. We compared three versions on the same inputs: the sweep '
  'stage alone, the sweep with local search, and the sweep with chain DP. Our heuristic uses the local search at '
  'these sizes. We forced the chain DP on the same inputs because it is the method used for large n, where we '
  'cannot calculate the optimum.')
table(f'Number of optimal solutions (out of {trials}) and mean gap for each input size.',
      ['n', 'Sweep only\noptimal', 'Local search\noptimal', 'Chain DP\noptimal',
       'Sweep only\ngap (%)', 'Local search\ngap (%)', 'Chain DP\ngap (%)'],
      [[str(n)]+[str(gaps[m][n].count(0)) for m in methods]+[f'{mean(gaps[m][n]):.2f}' for m in methods]
       for n in quality_sizes]
      + [['All']+[f'{hits[m]}/{total}' for m in methods]+[f'{averages[m]:.2f}' for m in methods]],
      [35]+[70]*6)
figure('gap', 'Mean gap to the optimum for the three versions.')
p(f'The local search finds the optimum in {hits["improved"]} of {total} inputs and its mean gap is '
  f'{averages["improved"]:.2f}%. It found the optimum on all {trials} four-point inputs and all {trials} '
  'five-point inputs we tested. This does not guarantee optimality for every input of either size. '
  'The observed mean gap generally increases with n. '
  f'For {n_small} points it finds the optimum in {gaps["improved"][n_small].count(0)} of {trials} inputs. The '
  f'chain DP is clearly weaker. It is better than the sweep alone, but its mean gap is {averages["chain"]:.2f}%, '
  f'and at {n_small} points it is {mean(gaps["chain"][n_small]):.1f}%. The reason is that the chain DP can only '
  'swap neighboring vertices of a chain, while the local search can also change the general shape of the polygon.')
p(f'<b>A bad case.</b> The largest gap of the local search is {float(f.worst["improved_gap"]):.1f}%, '
  f'for an input with {f.worst["n"]} points (Figure 7). The search stopped in a local optimum. Going from this '
  'polygon to the optimal one needs several changes together, and none of the single changes that we try makes '
  'the area smaller.')
figure('worst', 'The input with the largest gap for the local search.', .82)
p(f'<b>Special inputs.</b> Random points do not cover every situation, so we also tried four special types with '
  f'{SHAPE_TRIALS} inputs of {SHAPE_SIZE} points each: points in two separate clusters, points almost on a line '
  '(thin), points in convex position, and points on a small 4 by 4 grid with many collinear points.')
table(f'Results for the special inputs, {SHAPE_TRIALS} inputs of {SHAPE_SIZE} points for each type.',
      ['Type', 'Sweep only\noptimal', 'Local search\noptimal', 'Chain DP\noptimal',
       'Sweep only\ngap (%)', 'Local search\ngap (%)', 'Chain DP\ngap (%)'],
      [[g]+[str(gap_list(v, m).count(0)) for m in methods]
       + [f'{mean(gap_list(v, m)):.2f}' for m in methods] for g, v in families.items()],
      [60]+[68]*6)
p('All versions solve the convex inputs, since there is only one possible polygon. The clustered inputs are the '
  'hardest ones for the chain DP. On the grid inputs it could not improve the sweep at all.')
p('<b>Larger inputs.</b> For large n we do not know the optimum. There we can only measure how much smaller the '
  'result is than the best sweep, which is the starting polygon of stage 2. We used the same '
  f'{f.samples} inputs per size as in Section 5.')
figure('savings', 'Mean area reduction of stage 2 compared to the best sweep.')
p(f'The reduction is {saved[LOCAL_LIMIT]:.1f}% at {LOCAL_LIMIT} points and falls to {saved[n_fit]:.1f}% at {n_fit} '
  f'points, where the chain DP starts. After that it stays around {saved[n_max]:.0f}% even for {n_max:,} points. '
  'These numbers do not show the distance to the optimum. Together with Table 3, they suggest that the results '
  'for large inputs are valid but can be far from the minimum.')

head('7. Experimental Analysis of the Correctness of the Implementation (Functional Testing) of the Heuristic Algorithm')
p('We tested the implementation with black-box and white-box testing [6]. In the tests we check the outputs with '
  'a separate function. It checks that the polygon is simple and uses every input point exactly once. It compares '
  'all pairs of edges and does not use the heuristic.')
p('<b>Black-box testing.</b> We divided the possible inputs into equivalence classes by looking only at the '
  'problem definition, and chose at least one test from each class.')


def outcome(points):
    try:
        cycle, area = heuristic(points)
    except ValueError:
        return 'error'
    return f'valid, area {format_area(float(area))}' if is_valid_polygon(points, cycle) else 'INVALID'


grid9 = [(x, y) for x in range(3) for y in range(3)]
checks = [
    ('Fewer than 3 points', '(0,0), (1,2)', 'error', outcome([(0, 0), (1, 2)])),
    ('Repeated point', '(0,0), (0,1), (1,0), (1,0)', 'error', outcome([(0, 0), (0, 1), (1, 0), (1, 0)])),
    ('All points on a line', '(0,0), (1,1), (3,3)', 'error', outcome([(0, 0), (1, 1), (3, 3)])),
    ('Non-integer coordinate', '(0,0), (0.5,1), (1,0)', 'error', outcome([(0, 0), (.5, 1), (1, 0)])),
    ('Smallest valid input', '(0,0), (1,0), (0,1)', 'valid, area 0.5', outcome([(0, 0), (1, 0), (0, 1)])),
    ('Convex position', 'corners of 4 by 4 square', 'valid, area 16', outcome(square[:4])),
    ('Interior point', 'square and (1,2)', 'valid, area ≥ 10', outcome(square)),
    ('Many collinear points', 'all points of 3 by 3 grid', f'valid, area ≥ {format_area(float(brute_force(grid9)[1]))}',
     outcome(grid9)),
    ('Large input', '30,000 random points', 'valid', 'valid (Section 5 data)'),
]
large_points = generate_points(500, 1)
large_ok = is_valid_polygon(large_points, heuristic(large_points)[0])
checks[-1] = ('Large input', '500 random points', 'valid', 'valid' if large_ok else 'INVALID')
for name, _, expected, observed in checks:
    if observed.split(',')[0] != expected.split(',')[0]:
        raise ValueError((name, expected, observed))
table('Black-box test cases for the heuristic.', ['Equivalence class', 'Test input', 'Expected', 'Observed'],
      [list(v) for v in checks], [125, 135, 95, 105], 4)
p(f'<b>White-box testing.</b> We looked at the code and wrote tests so that every statement and every decision '
  f'outcome is executed. For example, inputs with {LOCAL_LIMIT} and {LOCAL_LIMIT+1} points test both sides of the '
  'switch between the local search and the chain DP. Other tests reach the round limit of the local search and '
  f'the case where the generator has to sample again. We have {tests_run} automatic tests and all of them pass. We '
  'measured the coverage with coverage.py.')


def covered(r, kind):
    a, b = {'s': ('covered_lines', 'num_statements'), 'b': ('covered_branches', 'num_branches')}[kind]
    return f'{r[a]}/{r[b]} ({r[a]/r[b]:.0%})'


table('Statement and decision coverage of the tests.', ['File', 'Statements', 'Decision outcomes'],
      [[k, covered(r, 's'), covered(r, 'b')] for k, r in modules.items()], [100, 110, 120])
p('<b>Additional checks.</b> Full coverage does not prove that the results are right, so we also did the following '
  'tests:')
items('We ran the heuristic on all 458 valid subsets of the 3 by 3 grid. These inputs have many ties and collinear '
      'points. All outputs were valid polygons.',
      'For 100 random inputs we gave the points in reverse order, and we also scaled the coordinates by 3 and moved '
      'them. The area stayed the same in the first case and became 9 times larger in the second case, as expected.',
      'For 50 random chains we tried all possible sets of swaps and compared the best one with the chain DP. The '
      'results were always equal.',
      f'We calculated the minimum area of the {len(f.all_cases)} small inputs of Section 6 with a second, different '
      'exact program. All values matched, and the heuristic was never below the minimum.')

head('8. Discussion')
p('<b>Results.</b> The heuristic is fast and always returned a valid polygon in our tests. The brute force '
  f'algorithm is practical only up to around {n_small} points, while the heuristic solves {n_max:,} points in about '
  f'{last["mean_ms"]/1000:.2f} seconds. For small inputs the quality is good, with a mean gap of '
  f'{averages["improved"]:.2f}%.')
p('<b>Defects of the algorithm.</b> The biggest weakness is the quality for large inputs. The good result above '
  f'belongs to the local search, and it should not be used for more than {LOCAL_LIMIT} points. The chain DP is much '
  f'cheaper but weaker, with a mean gap of {averages["chain"]:.2f}% on the small inputs. The change between the two '
  f'methods is also very sudden. From {LOCAL_LIMIT} to {n_fit} points, the area reduction drops from '
  f'{saved[LOCAL_LIMIT]:.1f}% to {saved[n_fit]:.1f}%, and the running time drops from {f.mean_ms[LOCAL_LIMIT]:.1f} ms '
  f'to {f.mean_ms[n_fit]:.2f} ms. So an input with 25 points usually gets a worse polygon than it could. The local '
  'search has a problem too, because it can stop in a local optimum. We also have no proven bound for the ratio to '
  'the optimum.')
p('<b>Theory and experiment.</b> The worst case time is Θ(n log n), but the fitted exponent is only '
  f'{f.slope:.2f}. A function of the form c · n log n would have an average exponent of about '
  f'{f.nlogn_slope(n_fit, n_max):.2f} on the same range, so at first the two results look a little inconsistent. We '
  'think the reason is the linear part of the work. Checking the input, splitting the points, calculating the areas '
  'and the chain DP are done by Python code, but sorting is done by the fast built-in function. For small n the '
  'linear part is dominant and hides the log n factor. If we fit only the sizes from 1,000 points, the exponent '
  f'becomes {f.tail_slope:.2f}, and n log n would give {f.nlogn_slope(1000, n_max):.2f} there. So the difference gets '
  'smaller when n grows, and the measurements do not contradict the theory. The correctness results agree with the '
  'theory as well, since every output that we checked was a simple polygon and never larger than the best sweep.')
p('<b>Limits of the experiments.</b> The running times depend on the computer and on Python, so another machine '
  'would give different constants. The confidence intervals assume that the measurements are independent, but '
  'measurements that are taken one after another can affect each other a little. For the quality, we could only '
  f'compare with the optimum up to {n_small} points.')
p(f'<b>Possible improvements.</b> A larger limit than {LOCAL_LIMIT}, or a local search that only looks at the '
  'neighborhood of each vertex, could give better polygons for medium and large inputs. Accepting some bad moves, '
  'as in simulated annealing, could help to leave local optima.')

head('References')
for i, ref in enumerate([
        'S. P. Fekete, “On Simple Polygonalizations with Optimal Area,” Discrete &amp; Computational Geometry, '
        'vol. 23, no. 1, pp. 73–110, 2000. https://doi.org/10.1007/PL00009492',
        'E. D. Demaine, S. P. Fekete, P. Keldenich, D. Krupke, and J. S. B. Mitchell, “Area-Optimal Simple '
        'Polygonalizations: The CG Challenge 2019,” ACM Journal of Experimental Algorithmics, vol. 27, 2022. '
        'https://doi.org/10.1145/3504000',
        'C. Zhu, G. Sundaram, J. Snoeyink, and J. S. B. Mitchell, “Generating Random Polygons with Given '
        'Vertices,” Computational Geometry, vol. 6, no. 5, pp. 277–290, 1996. '
        'https://doi.org/10.1016/0925-7721(95)00031-3',
        'G. A. Croes, “A Method for Solving Traveling-Salesman Problems,” Operations Research, vol. 6, no. 6, '
        'pp. 791–812, 1958. https://doi.org/10.1287/opre.6.6.791',
        'M. Ajtai, V. Chvátal, M. M. Newborn, and E. Szemerédi, “Crossing-Free Subgraphs,” North-Holland '
        'Mathematics Studies, vol. 60, pp. 9–12, 1982. https://doi.org/10.1016/S0304-0208(08)73484-4',
        'H. Yenigün, CS301 Algorithms lecture slides, Sabancı University (computational geometry, dynamic '
        'programming and testing lectures).'], 1):
    story.append(Paragraph(f'[{i}] {ref}', ParagraphStyle('ref', parent=body, leftIndent=20, firstLineIndent=-20,
                                                         alignment=0)))


def footer(c, doc):
    if doc.page > 1:
        f.text(c, 297, 32, str(doc.page), 9.5, align='center')


SimpleDocTemplate(str(root/'CS301_Project_Report_Group058.pdf'), pagesize=(595, 842), leftMargin=62,
                  rightMargin=62, topMargin=56, bottomMargin=56, title='Minimum Area Polygonization',
                  author=names, subject='CS301 Project Report, Group 058', creator='Group 058'
                  ).build(story, onFirstPage=footer, onLaterPages=footer)


# ---------- presentation ----------

W, H = 960, 540
c = Canvas(str(root/'CS301_Project_Presentation_Group058.pdf'), pagesize=(W, H))
c.setAuthor(names)
c.setTitle('Minimum Area Polygonization')
c.setSubject('CS301 Project Presentation, Group 058')
c.setCreator('Group 058')


def wrapped(x, y, width, s, size):
    for line in simpleSplit(s, normal, size, width):
        f.text(c, x, y, line, size)
        y -= size*1.4
    return y


def slide(title, sub, kind, body):
    f.text(c, 46, 466, title, 32, bold)
    wrapped(46, 424, 866, sub, 20)
    if kind:
        f.draw(c, kind, 35, 97, 1.16)
        bottom = wrapped(633, 342, 285, body, 18)
    else:
        bottom = 345
        for name, detail in body:
            f.text(c, 46, bottom, name, 20, bold, teal)
            bottom = wrapped(270, bottom, 640, detail, 19)-24
    if bottom < 40:
        raise ValueError(f'Slide is too full: {title}')
    f.text(c, 46, 26, 'CS301     GROUP 058', 11, bold, teal)
    f.text(c, 910, 26, str(c.getPageNumber()), 12, bold, align='right')
    c.showPage()


c.setFillColor(HexColor(ink))
c.rect(0, 0, W, H, fill=1, stroke=0)
f.text(c, 60, 420, 'CS301     GROUP 058     2026-2027 FALL', 18, bold, '#70DFCD')
f.text(c, 60, 287, 'Minimum Area Polygonization', 54, bold, '#FFFFFF')
f.text(c, 60, 216, 'Brute force and heuristic algorithms', 25, normal, '#FFFFFF')
f.text(c, 60, 78, names, 18, normal, '#FFFFFF')
c.showPage()

slide('The problem', 'Connect all given points into a simple polygon with the smallest possible area.', 'square',
      'Every point is a vertex exactly once and edges cannot cross. The same five points can give area 14 or 10. '
      'Decision version: is there a polygon with area at most K?')
slide('Hardness', 'The decision version is NP-complete, so the optimization version is NP-hard.', None, [
    ('In NP', 'The order of the points is the certificate. We can check crossings and the area in polynomial time.'),
    ('NP-hard', 'Fekete (2000) proved that GRID-EMPTY is NP-complete: is there a polygon on n grid points with no '
     'other grid point inside or on the boundary?'),
    ('Reduction', 'By Pick’s theorem the area is at least n/2 − 1, and it is equal only if the polygon is empty. So '
     'we choose K = n/2 − 1.')])
slide('Brute force algorithm', 'Exhaustive search over all orders of the points.', None, [
    ('Idea', 'Fix one point, skip reversed orders, reject polygons that are not simple, keep the smallest area.'),
    ('Correctness', 'Every simple polygon is generated exactly once, so the minimum cannot be missed.'),
    ('Time', 'Θ(n!). Most orders are rejected after a few edges, so the checks do not add an extra factor.'),
    ('Space', 'Θ(n). For 10 points there are already 181,440 orders to check.')])
slide('Heuristic, stage 1: directional sweeps', 'Sort the points, split them by the line AB and join the two chains.',
      'sweep', 'Go from A to B through 1, 2, 3 and return through 5, 4. The chains are on different sides of AB, so '
      'they cannot cross. We try 8 directions and keep the smallest polygon.')
slide(f'Heuristic, stage 2a: local search (n ≤ {LOCAL_LIMIT})', 'Improve the best sweep with small changes.', None, [
    ('Changes', f'Take 2 to {MAX_LENGTH} consecutive vertices. Reverse them (2-opt), or move the first one to the end.'),
    ('Choice', 'In each round apply the valid change that gives the smallest area.'),
    ('Stop', f'When no change helps, or after {ROUND_FACTOR}n rounds.'),
    ('Cost', f'O(n²) for one round, so we only use it up to {LOCAL_LIMIT} points.')])
slide(f'Heuristic, stage 2b: chain DP (n > {LOCAL_LIMIT})', 'Choose the best set of swaps on each chain with dynamic '
      'programming.', 'chain', 'For four consecutive vertices we can swap the middle two. G[i] = max(G[i−1], G[i−3] + '
      'saving). In this example swapping 1 with 2 and 4 with 5 saves 4.5, but the best single swap saves 3.5.')
slide('Analysis of the heuristic', 'It always returns a valid polygon, but not always the optimal one.', None, [
    ('Correctness', 'The sweep polygon is simple. Each later change is accepted only if the polygon stays simple.'),
    ('Time', 'Θ(n log n) because of sorting. The local search has bounded size and the chain DP is linear.'),
    ('Space', 'Θ(n).'),
    ('Ratio bound', 'None. It is a heuristic, not an approximation algorithm.')])
slide('Experiments', 'Random points from a 100,000 by 100,000 integer grid, with saved seeds.', None, [
    ('Running time', f'{len(f.sizes)} sizes from {f.sizes[0]} to {n_max:,} points, {f.samples} measurements for each size.'),
    ('Confidence', f'95% intervals [a − b, a + b] with the t distribution. The largest b/a is {precision:.3f}, which is '
     'below 0.1.'),
    ('Example', f'For {n_max:,} points the mean is {last["mean_ms"]:.1f} ms and the interval is [{last["lower"]:.1f}, '
     f'{last["upper"]:.1f}] ms.')])
slide('Running time', f'Log-log plot for {n_fit} to {n_max:,} points.', 'time',
      f'Fitted line: T(n) ≈ {formula} · n^{f.slope:.2f} ms. The theory says n log n. The linear parts of the Python code '
      f'hide the log factor. From 1,000 points the exponent is {f.tail_slope:.2f}.')
slide('Quality compared to the optimum', f'{trials} random inputs for each size, the optimum is found by brute force.',
      'gap', f'Local search: {hits["improved"]} of {total} optimal, mean gap {averages["improved"]:.1f}%. Chain DP: '
      f'{hits["chain"]} of {total} optimal, mean gap {averages["chain"]:.1f}%. Sweep only: {averages["baseline"]:.1f}%.')
slide('A bad case for the local search', f'An input with {f.worst["n"]} points.', 'worst',
      f'The search stopped in a local optimum. The area is {float(f.worst["improved_gap"]):.1f}% larger than the minimum. '
      'No single change that we try can improve it.')
slide('Larger inputs', 'Area reduction compared to the best sweep, since the optimum is not known.', 'savings',
      f'The reduction falls from {saved[LOCAL_LIMIT]:.0f}% to {saved[n_fit]:.0f}% when the chain DP starts, but the time '
      f'also falls from {f.mean_ms[LOCAL_LIMIT]:.1f} ms to {f.mean_ms[n_fit]:.2f} ms.')
slide('Functional testing', f'{tests_run} automatic tests, all of them pass.', None, [
    ('Black box', 'Equivalence classes: too few points, repeated points, collinear points, convex, interior and grid '
     'points.'),
    ('White box', f'100% statement and decision coverage. Both sides of the {LOCAL_LIMIT} point limit are tested.'),
    ('Extra checks', 'All 458 valid subsets of a 3 by 3 grid, and a second exact program that confirmed all '
     f'{len(f.all_cases)} minimum areas.')])
slide('Discussion', 'What we learned from the results.', None, [
    ('Strong side', f'Always valid and fast: {n_max:,} points in about {last["mean_ms"]/1000:.2f} seconds.'),
    ('Weak side', 'The chain DP is much weaker than the local search, so large inputs can be far from the optimum.'),
    ('Theory', f'The measured exponent {f.slope:.2f} gets closer to n log n when n grows.'),
    ('Improvement', 'A faster local search that only checks near vertices could be used for larger inputs.')])
c.save()
