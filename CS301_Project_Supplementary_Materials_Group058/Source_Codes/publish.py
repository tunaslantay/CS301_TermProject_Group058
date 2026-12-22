"""Build the Group 058 PDFs from the measured CSV files with ReportLab 4."""
import csv
import json
from math import log, exp
from statistics import mean, median, linear_regression, correlation
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor

root = Path(__file__).resolve().parents[2]
results = Path(__file__).resolve().parents[1]/'Experiment_Results'
names = 'Person1, Person2, Person3'
ink, teal, orange = '#122E46', '#00786D', '#BC4B25'
bold, normal = 'Helvetica-Bold', 'Helvetica'

def rows(name):
    with (results/'csv'/name).open() as f:
        return list(csv.DictReader(f))

times = rows('timing.csv')
quality = rows('quality.csv')
x = [log(int(t['n'])) for t in times]
y = [log(float(t['mean_ms'])) for t in times]
m,k = linear_regression(x,y)
gaps = {n:[float(t['gap_pct']) for t in quality if int(t['n'])==n] for n in range(4,10)}
hits = sum(v.count(0) for v in gaps.values())
worst = max(quality,key=lambda t: float(t['gap_pct']))
case = next(d for d in map(json.loads,(results/'datasets/quality.jsonl').read_text().splitlines())
            if d['seed']==int(worst['seed']))
fit = f'T(n) = {exp(k):.5f} n^{m:.3f} ms'
last = float(times[-1]['mean_ms'])
assert max(float(t['relative']) for t in times)<0.1

def label(x,y,s,size=12,font=normal,color=ink,align='left'):
    c.setFillColor(HexColor(color))
    c.setFont(font,size)
    width=c.stringWidth(s,font,size)
    offset={'left':0,'right':width,'center':width/2}[align]
    assert x-offset>=0 and x-offset+width<=W and y>0,(s,x,y)
    c.drawString(x-offset,y,s)

def lines(x,y,w,s,size=12):
    for line in simpleSplit(s,normal,size,w):
        label(x,y,line,size)
        y-=size*1.4
    return y

def graph(mode):
    # Coordinates relative to a 480 x 225 plotting surface.
    runtime=mode=='time'
    if runtime:
        xx,yy=x,y
        ticks=[-2,0,2,4,6]
        caption='Log mean time (ms)'
    else:
        xx=list(gaps)
        yy=[mean(v) for v in gaps.values()]
        ticks=[0,35,70,105,140]
        caption='Mean area gap (%)'
    X=lambda z: 45+398*(z-xx[0])/(xx[-1]-xx[0])
    Y=lambda z: 38+155*(z-ticks[0])/(ticks[-1]-ticks[0])
    label(10,211,caption,11,bold)
    for t in ticks:
        label(32,Y(t)-3,str(t),10,align='right')
        c.setStrokeColor(HexColor('#D3DFE2'))
        c.setLineWidth(.65)
        c.line(40,Y(t),450,Y(t))
    if runtime:
        c.setStrokeColor(HexColor(orange))
        c.setLineWidth(2)
        c.line(X(xx[0]),Y(m*xx[0]+k),X(xx[-1]),Y(m*xx[-1]+k))
        label(447,211,'Orange line shows the least squares fit',10,normal,orange,'right')
    for a,b in zip(xx,yy):
        label(X(a),22,f'{a:.1f}' if runtime else str(a),10,align='center')
        c.setFillColor(HexColor(teal))
        if runtime:
            c.circle(X(a),Y(b),4,stroke=0,fill=1)
        else:
            c.rect(X(a)-14,Y(0),28,Y(b)-Y(0),stroke=0,fill=1)
            label(X(a),Y(b)+5,f'{b:.1f}',10,bold,teal,'center')
    label(245,4,'Natural log of point count' if runtime else 'Point count',10,align='center')

def pair():
    for j,key in enumerate(['exact','heuristic']):
        p=case[key]
        color=[teal,orange][j]
        path=c.beginPath()
        coords=[(20+j*240+a*.002,20+b*.002) for a,b in p]
        path.moveTo(*coords[0])
        for point in coords[1:]:
            path.lineTo(*point)
        path.close()
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(1.7)
        c.setFillColor(HexColor(['#CDECE4','#FBE0D2'][j]))
        c.drawPath(path,fill=1)
        c.setFillColor(HexColor(color))
        for point in coords:
            c.circle(*point,3,fill=1,stroke=0)
        label(120+j*240,10,key.capitalize()+f' area {float(worst[["optimal","heuristic"][j]]):,.0f}',11,bold,color,'center')

def exhibit(kind,x,y,scale=1):
    c.saveState()
    c.translate(x,y)
    c.scale(scale,scale)
    if kind=='pair':
        pair()
    else:
        graph(kind)
    c.restoreState()

for kind in ['pair','time','gap']:
    W=480
    c=Canvas(str(results/'graphs'/(kind+'.pdf')),pagesize=(480,225))
    exhibit(kind,0,0)
    c.save()

def start(kind,width,height):
    global c,W,H
    W,H=width,height
    c=Canvas(str(root/f'CS301_Project_{kind}_Group058.pdf'),pagesize=(W,H))
    c.setAuthor(names)
    c.setTitle('Minimum Area Polygonization')

def page(title):
    global cursor
    label(52,H-42,'CS301     GROUP 058     FALL 2026-2027',10,bold,teal)
    label(W-52,H-42,str(c.getPageNumber()).zfill(2),10,bold,ink,'right')
    label(52,H-89,title,26,bold)
    cursor=H-125

def section(title,text):
    global cursor
    label(52,cursor,title,15,bold,teal)
    cursor=lines(52,cursor-23,W-104,text,12)-17
    assert cursor>10,(title,cursor)

def code(s):
    global cursor
    for line in s.splitlines():
        label(62,cursor,line,11,'Courier')
        cursor-=16
    cursor-=16

def table(headers,body):
    global cursor
    for i,row in enumerate([headers]+body):
        for j,value in enumerate(row):
            label(110+j*104,cursor,value,11,bold if i==0 else normal,teal if i==0 else ink,'right')
        cursor-=19
    cursor-=12

start('Report',595,842)
page('Minimum Area Polygonization')
label(52,cursor,names,13,bold)
cursor-=40
section('1    Problem description','A polygonization visits every input point once and closes the cycle. Only consecutive edges may meet, and only at their common endpoint. We allow straight continuation through a vertex. We require at least three distinct integer pairs, no duplicates and at least one noncollinear triple.')
section('Decision and optimization','Given points P and a rational threshold K, does any simple cycle on P enclose area at most K? Optimization asks for a cycle minimizing area. For cyclic vertices (x_i, y_i), the shoelace formula gives half the absolute sum of x_i y_(i+1) - y_i x_(i+1). Integer arithmetic and rational division preserve half units exactly.')
section('Two examples','A triangle with vertices (0,0), (1,0) and (0,1) has only one undirected cycle and area 0.5. A square of side 4 with an extra vertex at (1,2) offers a choice. Inserting it along the left edge removes a triangle of area 2, leaving 14. Inserting it along the right removes 6, leaving 10. Only the latter meets K = 10 among these two choices.')
section('Possible use','When all surveyed landmarks must lie on a boundary, the minimum gives a lower bound on enclosed land area across feasible orders. A designer would also need to check practical constraints such as minimum width. Thin indentations can make the mathematical optimum unsuitable.')
section('Hardness theorem','Minimum area polygonization is NP-hard. Fekete proves GRID-EMPTY NP-complete in Theorem 3.1. For integer points, Pick’s theorem bounds area below by n/2 - 1 because at least n lattice points lie on the boundary. Testing that threshold therefore decides GRID-EMPTY. A vertex order is a polynomially verifiable certificate, so the threshold problem is NP-complete.')
section('Reference','S. P. Fekete, On Simple Polygonalizations with Optimal Area, Discrete & Computational Geometry 23, 73-110 (2000). https://doi.org/10.1007/s004549910005')
c.showPage()
page('2    Algorithm design')
section('2.1    Exhaustive search','Fix the lexicographically first point to remove rotations. Use the order of its two neighbors to retain one orientation of each cycle. Reject invalid cycles as soon as a violation appears.')
code("""best = infinity
for each permutation R of all points except the first:
    if first(R) > last(R): continue
    Q = [fixed point] followed by R
    if simple(Q) and area(Q) < best:
        save Q and set best = area(Q)
return saved cycle and best""")
section('Geometric checks','For each adjacent collinear triple, the middle vertex must lie strictly between the others. For every nonadjacent pair of edges, first compare bounding boxes. If boxes overlap and each segment straddles or touches the supporting line of the other, reject the cycle. Signed cross products determine sides exactly. This also catches endpoint contacts and collinear overlap.')
section('2.2    Eight directional sweeps','The heuristic constructs two monotone chains per direction. It uses directions (1,0), (0,1), (1,1), (1,-1), (2,1), (2,-1), (1,2) and (1,-2). These sample different orders cheaply. We make no approximation ratio claim.')
code("""for each direction (u,v):
    sort by (u*x + v*y, u*y - v*x)
    A,B = first and last sorted points
    split interior entries by sign of cross(A,B,point)
    L = positives, R = negatives, Z = zeros
    if L is empty: swap L and R
    merge Z into R in projection order
    Q = [A] + L + [B] + reverse(R)
    retain Q if it improves the smallest area
return the retained cycle and its area""")
section('Why keep chord points together?','If all off-line points lie on one side, the return path follows the chord through every on-line point. Putting those points on the outward path could make it touch the return edge.')
c.showPage()
page('3    Correctness and complexity')
section('3.1    Exactness','Every feasible cycle has a rotation starting at the fixed vertex. Its two neighbors differ, so exactly one of its orientations passes the ordering test. The edge tests exclude exactly the forbidden intersections. After each iteration the saved cycle has minimum area among feasible cycles seen so far, by the update rule. Exhaustion proves optimality. The construction below ensures a feasible cycle exists.')
section('Cost of enumeration','There are (n-1)! permutations and (n-1)! / 2 orientations to validate. A cycle has n(n-3)/2 nonadjacent edge pairs. Validation costs at most O(n²), and area costs O(n). This yields an O(n² (n-1)!) time bound. Early exits prevent assuming every cycle incurs quadratic work. Copying candidate orders alone costs at least order n (n-1)! time. Streaming permutations, the saved cycle and current candidate need O(n) space.')
section('3.2    Feasibility of each sweep','The two sort keys form an invertible transformation. For a finite set, adding a sufficiently small positive multiple of the second key to the first reproduces the lexicographic order with distinct projections. Thus every edge along each A-to-B chain strictly advances in one linear coordinate. Nonconsecutive edges on that chain have disjoint projection intervals.')
section('Separation of the chains','The outward chain has a nonempty list of vertices strictly on one side of AB. Except for its endpoints, the whole chain stays strictly on that side by linearity of signed distance. The return chain lies in the opposite closed half-plane, including any chord points. Hence they meet only at A and B. The partition assigns every point once. Choosing the least area among these cycles preserves simplicity.')
section('Running time and memory','Eight comparison sorts dominate the linear scans and shoelace sums. Under unit-cost arithmetic and standard constant expected hash operations the worst sorting order costs Theta(n log n) time. Python sets for duplicate checks and chord merging can take O(n²) time under adversarial hash collisions. All arrays and sets together take O(n) auxiliary space. Very large coordinates add integer arithmetic costs.')
c.showPage()
page('4–5    Sampling and running time')
section('4    Random instance generator','Initialize Python Random(seed). Sample n unique integers uniformly without replacement from 0 through 9,999,999,999. Map each integer i to divmod(i, 100000), a bijection onto a square grid. Repeat if every point lies on the line through the first two. Raw timing records include seeds. The quality dataset also stores both cycles.')
section('5    Performance experiment','On Linux x86-64 with Python 3.14.11, we warmed up once per size and timed 60 independent seeded inputs using perf_counter_ns. Timing covers the heuristic alone, including input checks. For mean a and sample deviation s, use a two-sided 90% Student interval a ± b with b = 1.672 s / sqrt(60) (59 degrees of freedom). Each b/a is below 0.1.')
table(['Points','Mean ms','Lower ms','Upper ms','b/a'],[[t['n']]+[f'{float(t[key]):.4f}' for key in ['mean_ms','lower','upper','relative']] for t in times])
exhibit('time',88,cursor-165,.74)
cursor-=190
section('Empirical scaling',f'Least squares gives ln(time in ms) = {k:.3f} + {m:.3f} ln(n), with R² = {correlation(x,y)**2:.4f}. Thus {fit}. The fit describes these eight means. Fixed overhead matters most at small sizes, and a logarithmic factor can be hard to distinguish over a finite range.')
c.showPage()
page('6    Solution quality')
section('Paired experiment','For each size we compared 20 independent sets with identical inputs for both solvers. The gap is 100 times (heuristic area / optimal area - 1). A hit means equal areas. Both outputs passed the geometric validator in every trial.')
table(['Points','Hits / 20','Mean %','Median %','Max %'],[[str(n),str(v.count(0)),f'{mean(v):.2f}',f'{median(v):.2f}',f'{max(v):.2f}'] for n,v in gaps.items()])
exhibit('gap',54,cursor-200,.89)
cursor-=220
section('A five-point failure',f'Seed {case["seed"]} gives a {float(worst["gap_pct"]):.1f}% gap. The optimum uses narrow triangles around the interior vertices. The heuristic includes a broad lower triangle. This single outlier accounts for over 40 percentage points of the five-point mean. The median there is zero.')
exhibit('pair',85,cursor-162,.75)
c.showPage()
page('7–8    Testing and interpretation')
section('7    Boundary values and equivalence classes','Five automated test methods passed. Both solvers rejected empty and two-point inputs, duplicates, collinear sets and a fractional coordinate. The exact solver returned areas 0.5, 16 and 10 for the triangle, square and square with an interior point. The validator rejected a bow tie, an adjacent overlap and a nonadjacent touch.')
section('Exhaustive small-grid testing','Of 512 subsets of a 3 by 3 grid, 46 have fewer than three points and eight more are collinear triples. For all 458 remaining sets, each of the eight directions produced a valid polygon. These 3,664 checks exercise tied projections and points on the dividing chord. The validator checks intersections without relying on the sweep proof.')
section('Metamorphic testing','For 100 seeded sets of 15 points, reversing input order preserved the deterministic heuristic result. Reversing cycle traversal preserved area. Scaling both axes by three and translating the x coordinate multiplied the area by nine. These relations detect dependence on input order and errors in area calculation.')
section('8    Discussion',f'The heuristic matched {hits} of 120 optima. Hits fell from 19 of 20 at four points to none at nine. A fixed set of directions examines at most eight cycles even as the exact search reaches 20,160 undirected orders at nine points. The mean gap fluctuates because a single small optimum can dominate a percentage average.')
section('Limits of the evidence',f'The heuristic averaged {last:.1f} ms at 30,000 points. Timing intervals estimate variability on one machine and assume roughly independent runs. System load may correlate successive timings. Uniform samples tell us little about clustered inputs. We measured exact gaps only through nine points, so no large-input accuracy claim follows.')
section('Next experiment','Try more directions or local edge reversals that preserve simplicity. Compare on the same seeds and record the extra time per improvement. Adding directions while retaining all current candidates cannot increase the returned area.')
c.showPage()
c.save()

start('Presentation',960,540)
c.setFillColor(HexColor(ink))
c.rect(0,0,W,H,fill=1,stroke=0)
label(60,420,'CS301     GROUP 058',18,bold,'#70DFCD')
label(60,287,'Minimum Area Polygonization',54,bold,'#FFFFFF')
label(60,216,'Exact search and an eight-direction heuristic',25,normal,'#FFFFFF')
label(60,78,names,18,normal,'#FFFFFF')
c.showPage()

def slide(title,sub,kind,body):
    label(46,466,title,32,bold)
    lines(46,420,852,sub,21)
    if kind:
        exhibit(kind,35,97,1.16)
        bottom=lines(633,322,278,body,19)
    else:
        bottom=335
        for head,detail in body:
            label(46,bottom,head,21,bold,teal)
            bottom=lines(270,bottom,620,detail,20)-29
    assert bottom>32,(title,bottom)
    label(46,26,'CS301     GROUP 058',11,bold,teal)
    label(910,26,str(c.getPageNumber()),12,bold,align='right')
    c.showPage()

slide('How small can a simple polygon be?', 'Visit each point exactly once and close the cycle without crossing or retracing any edge.',None,[
('Example','Start with a square of side 4 and an extra point at (1,2). The lower left corner is at the origin.'),
('Left edge','A detour through the extra point removes a triangle of area 2. The polygon keeps 14 square units.'),
('Right edge','The same detour on the opposite side removes 6 square units. The remaining area is 10.')])
slide('Exact search grows factorially','The exact solver provides a benchmark for small inputs.',None,[
('Enumeration','Fix one starting vertex and keep one direction per cycle. Nine points yield 20,160 candidate cycles.'),
('Validation','Reject crossings, contacts between nonadjacent edges and any edge that doubles back.'),
('Minimum area','Evaluate every valid cycle with the shoelace formula. The smallest area is optimal because every cycle has a representative.')])
slide('Eight sweeps produce eight candidate cycles','Each sweep orders the points along a different direction.',None,[
('Split','Connect the first and last points with a dividing line. Group the remaining points by side.'),
('Build','Follow one side in sorted order and return along the other. Keep points on the line together on the return path.'),
('Guarantee','Each chain advances in projection. The chains occupy separate half-planes and meet only at their ends. Sorting costs O(n log n) per sweep.')])
slide('Runtime reached %.0f ms at 30,000 points'%last,'Across 60 trials per size, all 90% intervals had relative half-widths below 10%.','time',f'The fitted power law is {fit}. Fixed costs affect the smallest inputs. This finite range cannot establish linear growth.')
slide(f'The heuristic matched {hits} of 120 optima','Each size includes 20 comparisons against exhaustive search on the same points.','gap','At four points, 19 cases reached the minimum. At nine points, none did. A few large errors pull the five-point average up.')
slide('One five-point case explains the spike','The shaded regions show two ways to connect the same five points.','pair',f'For seed {case["seed"]}, the heuristic encloses {float(worst["gap_pct"])/100+1:.2f} times the minimum area. The broad lower triangle accounts for much of the difference.')
slide('When should we use each solver?','Every sweep passed the validity checks on all 458 feasible subsets of a 3 by 3 grid.',None,[
('Small inputs','Use exhaustive search when the minimum matters and the number of permutations is manageable.'),
('Large inputs','Use the heuristic for a fast feasible solution. We have no accuracy guarantee beyond the measured instances.'),
('Next test','Add more sweep directions and compare the area improvement against the extra runtime on the same seeds.')])
c.save()
