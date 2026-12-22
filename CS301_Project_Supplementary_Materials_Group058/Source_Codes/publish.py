"""Build the Group 058 PDFs from the measured CSV files with ReportLab 4."""
import csv
import os
import sys
import subprocess
import json
from math import log, exp
from statistics import stdev, mean, median, linear_regression, correlation
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor

from math import sqrt
from measure import ROOT, CRITICAL, BATCH

root = Path(__file__).resolve().parents[2]
run = sys.argv[1] if len(sys.argv)>1 else 'paired'
if not run.isidentifier():
    raise ValueError(run)
results = ROOT/run
# Verify calculations before writing any claims about the selected run.
test = subprocess.run(
    [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
    cwd=Path(__file__).resolve().parent, env=dict(os.environ, CS301_RUN=run),
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
print(test.stdout)
test.check_returncode()
(results/'tests.txt').write_text(test.stdout)

names = os.getenv('CS301_NAMES','Person1, Person2, Person3')
ink, teal, orange = '#122E46', '#00786D', '#BC4B25'
bold, normal = 'Helvetica-Bold', 'Helvetica'


def rows(name):
    with (results/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


times = rows('timing')
quality = rows('quality')
methods = ['baseline','improved']
data = {name:[r for r in times if r['method']==name] for name in methods}
sizes = sorted({int(r['n']) for r in quality})
gaps = {name:{n:[float(r[name+'_gap']) for r in quality if int(r['n'])==n]
              for n in sizes} for name in methods}
hits = [sum(v.count(0) for v in gaps[name].values()) for name in methods]
averages = [mean(float(r[name+'_gap']) for r in quality) for name in methods]
total = len(quality)
count = len(gaps['baseline'][sizes[0]])
worst = max(quality,key=lambda r:float(r['baseline_gap']))
case = next(d for d in map(json.loads,(results/'quality.jsonl').read_text().splitlines())
            if d['seed']==int(worst['seed']))
blocks = int(times[0]['samples'])
precision = max(float(t['relative']) for t in times)
lag = max(abs(float(t['lag1'])) for t in times)
if precision >= .1:
    raise ValueError('Intervals too wide')
def sensitivity(width):
    # Conservative two-sided 95% t multipliers for the available batch counts.
    multiplier = {5:2.777,10:2.263,20:2.094}[blocks//width]
    raw = rows('raw')
    fractions = []
    for series in times:
        values = [int(r['ns']) for r in raw if r['method']==series['method']
                  and r['n']==series['n']]
        groups = [mean(values[i:i+width]) for i in range(0,blocks,width)]
        fractions.append(multiplier*stdev(groups)/sqrt(len(groups))/mean(groups))
    return max(fractions)


environment = (results/'environment.txt').read_text().strip()
# Restrict scaling comparisons to the constant move budget regime.
large = [r for r in data['improved'] if int(r['n'])>16]
ns = [int(r['n']) for r in large]
ms = [float(r['mean_ms']) for r in large]
x,y = [list(map(log,seq)) for seq in (ns,ms)]
m,k = linear_regression(x,y)
fit = f'T(n) = {exp(k):.5f} n^{m:.3f} ms'
last = ms[-1]
old = float(data['baseline'][-1]['mean_ms'])
models = []
for title,features in [('Linear',ns),('n ln(n)',[n*log(n) for n in ns])]:
    a,b = linear_regression(features,ms)
    models.append((title,f'{a:.6g} x {b:+.3f}',[a*z+b for z in features]))
models.append(('Power',fit,[exp(k)*n**m for n in ns]))
def rmse(pred):
    return sqrt(mean((p-t)**2 for p,t in zip(pred,ms)))
winner = min(models,key=lambda r:rmse(r[2]))[0]
graphs = results/'graphs'
graphs.mkdir(exist_ok=True)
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
    runtime = mode == 'time'
    xx = x if runtime else sizes
    ticks = list(range(-2,9,2)) if runtime else list(range(0,151,30))
    X = lambda z: 45+395*(z-xx[0])/(xx[-1]-xx[0])
    Y = lambda z: 38+155*(z-ticks[0])/(ticks[-1]-ticks[0])
    label(10,211,'ln(mean ms)' if runtime else 'Mean excess area (%)',11,bold)
    if runtime:
        label(447,211,'Improved solver with 95% intervals and fitted line',10,normal,orange,'right')
    else:
        label(300,211,'Baseline',11,bold,orange)
        label(368,211,'Improved',11,bold,teal)
    for t in ticks:
        label(32,Y(t)-3,str(t),10,align='right')
        c.setStrokeColor(HexColor('#D3DFE2'))
        c.setLineWidth(.65)
        c.line(40,Y(t),450,Y(t))
    if runtime:
        c.setStrokeColor(HexColor(orange))
        c.setLineWidth(1.8)
        c.line(X(x[0]),Y(m*x[0]+k),X(x[-1]),Y(m*x[-1]+k))
    for i,a in enumerate(xx):
        label(X(a),22,f'{a:.1f}' if runtime else str(a),10,align='center')
        if runtime:
            lo,hi = [Y(log(float(large[i][key]))) for key in ['lower','upper']]
            c.setStrokeColor(HexColor(teal))
            c.setLineWidth(1.5)
            c.line(X(a),lo,X(a),hi)
            for h in [lo,hi]:
                c.line(X(a)-5,h,X(a)+5,h)
        else:
            for name,offset,color in [('baseline',-15,orange),('improved',15,teal)]:
                b = mean(gaps[name][a])
                c.setFillColor(HexColor(color))
                c.rect(X(a)+offset-11,Y(0),22,Y(b)-Y(0),stroke=0,fill=1)
                label(X(a)+offset,Y(b)+5,f'{b:.1f}',9,bold,color,'center')
    label(245,4,'ln(point count)' if runtime else 'Point count',10,align='center')


def drawing(kind):
    for j,key in enumerate(methods):
        color = [orange,teal][j]
        if kind=='pair':
            coords=[(20+j*240+a*.002,20+b*.002) for a,b in case[key]]
            caption=key.capitalize()+f' area {float(worst[key]):,.0f}'
        elif kind=='square':
            order = 'ABCDE' if not j else 'ABECD'
            pts = dict(zip('ABCDE',[(0,0),(4,0),(4,4),(0,4),(1,2)]))
            coords=[(48+j*240+pts[t][0]*36,50+pts[t][1]*36) for t in order]
            caption=order+'A   Area '+str([14,10][j])
        else:
            coords=[(22+j*240+a,105+b) for a,b in
                    [(0,0),(46,70),(112,32),(160,85),(198,0),(143,-50),(58,-62)]]
            caption=['Split at the chord AB','Join the two chains'][j]
        if kind!='sweep' or j:
            path=c.beginPath()
            path.moveTo(*coords[0])
            for point in coords[1:]:
                path.lineTo(*point)
            path.close()
            c.setStrokeColor(HexColor(color))
            c.setLineWidth(1.6)
            c.setFillColor(HexColor(['#FBE0D2','#CDECE4'][j]))
            c.drawPath(path,fill=1)
        if kind=='sweep':
            c.setDash(4,3)
            c.setStrokeColor(HexColor(ink))
            c.line(*coords[0],*coords[4])
            c.setDash()
        for i,(a,b) in enumerate(coords):
            c.setFillColor(HexColor(color))
            c.circle(a,b,3,fill=1,stroke=0)
            if kind=='square':
                label(a+6,b+5,order[i],12,bold)
            if kind=='sweep':
                label(a-4,b+10,'A123B54'[i],11,bold)
        label(120+j*240,10,caption,11,bold,color,'center')


def exhibit(kind,x,y,scale=1):
    c.saveState()
    c.translate(x,y)
    c.scale(scale,scale)
    if kind in ['pair','sweep','square']:
        drawing(kind)
    else:
        graph(kind)
    c.restoreState()


for kind in ['pair','time','gap','sweep','square']:
    W=480
    c=Canvas(str(graphs/(kind+'.pdf')),pagesize=(480,225),invariant=1)
    exhibit(kind,0,0)
    c.save()

def start(kind,width,height):
    global c,W,H
    W,H=width,height
    c=Canvas(str(root/f'CS301_Project_{kind}_Group058.pdf'),pagesize=(W,H),invariant=1)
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
    cursor=lines(52,cursor-23,W-104,text,11.5)-14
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
section('1.1    Problem overview','A polygonization visits every input point once and closes the cycle. Only consecutive edges may meet, and only at their common endpoint. We allow straight continuation through a vertex. We require at least three distinct integer pairs, no duplicates and at least one noncollinear triple.')
section('1.2    Decision problem','Given points P and a rational threshold K, does any simple cycle on P enclose area at most K?')
section('1.3    Optimization problem','Optimization asks for a cycle minimizing area. For cyclic vertices (x_i, y_i), the shoelace formula gives half the absolute sum of x_i y_(i+1) - y_i x_(i+1). Integer arithmetic and rational division preserve half units exactly.')
section('1.4    Example illustrations','A triangle with vertices (0,0), (1,0) and (0,1) has only one undirected cycle and area 0.5. A square of side 4 with an extra vertex at (1,2) offers a choice. Inserting it along the left edge removes a triangle of area 2, leaving 14. Inserting it along the right removes 6, leaving 10. Only the latter meets K = 10 among these two choices.')
exhibit('square',90,cursor-185,.86)
c.showPage()
page('Applications and hardness')
section('1.5    Potential applications','When all surveyed landmarks must lie on a boundary, the minimum gives a lower bound on enclosed land area across feasible orders. A designer would also need to check practical constraints such as minimum width. Thin indentations can make the mathematical optimum unsuitable. A second example is reconstructing a closed contour from unordered boundary samples. A minimum-area contour supplies a conservative area estimate under this vertex constraint, but it can cut deeply across the true shape.')
section('1.6    Hardness theorem [1]','Minimum area polygonization is NP-hard. Fekete proves GRID-EMPTY NP-complete in Theorem 3.1. For integer points, Pick’s theorem bounds area below by n/2 - 1 because at least n lattice points lie on the boundary. Testing that threshold therefore decides GRID-EMPTY. A vertex order is a polynomially verifiable certificate, so the threshold problem is NP-complete.')
section('Why the threshold is decisive','Pick’s formula gives area I + B/2 - 1 for I interior and B boundary lattice points. Equality at n/2 - 1 forces I = 0 and B = n. Thus the only lattice points inside or on the cycle are its input vertices. Testing for a smaller or equal area solves precisely the empty grid polygon problem.')
section('What the two solvers guarantee','The exact search supplies a reference minimum on small inputs. The sweep algorithm constructs a simple polygon, and the local search accepts only strict improvements. Neither heuristic has a proven approximation ratio. The comparison uses identical point sets, so differences reflect the algorithms rather than different draws.')
section('How quickly the search grows','Fixing the starting vertex and removing reverse orders leaves the following numbers of cycles before any geometric checks.')
table(['Points','5','7','9','12'],[['Cycles','12','360','20,160','19,958,400']])
c.showPage()
page('2    Algorithm design')
section('2.1.1    Exhaustive search','Fix the lexicographically first point to remove rotations. Use the order of its two neighbors to retain one orientation of each cycle. Reject invalid cycles as soon as a violation appears.')
section('2.1.2    Enumeration pseudocode','Keep only the best feasible order so far.')
code("""best = infinity
for each permutation R of all points except the first:
    if first(R) > last(R): continue
    Q = [fixed point] followed by R
    if simple(Q) and area(Q) < best:
        save Q and set best = area(Q)
return saved cycle and best""")
section('Geometric checks','For each adjacent collinear triple, the middle vertex must lie strictly between the others. For every nonadjacent pair of edges, first compare bounding boxes. If boxes overlap and each segment straddles or touches the supporting line of the other, reject the cycle. Signed cross products determine sides exactly. This also catches endpoint contacts and collinear overlap.')
section('2.2.1    Eight directional sweeps','The heuristic constructs two monotone chains per direction. It uses directions (1,0), (0,1), (1,1), (1,-1), (2,1), (2,-1), (1,2) and (1,-2). These sample different orders cheaply. All chord points stay on one chain to avoid overlapping the return edge.')
section('2.2.2    Sweep pseudocode','Keep the smallest cycle as the starting solution.')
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
c.showPage()
page('2.2    From sweeps to local search')
exhibit('sweep',57,cursor-190,.96)
cursor-=226
section('A horizontal sweep','Sort by horizontal projection from A to B. Travel through 1, 2 and 3 in increasing order, then return through 5 and 4 in decreasing order. The dashed chord only determines the two sides.')
section('Bounded best improvement','For n up to 16, try every cyclic start and lengths 2 through min(7,n-2). Reverse the segment (2-opt), or for lengths over two move its first vertex to its end. For larger inputs, sample eight starts at floor(i n/8) for i from 0 to 7 and try length two only. This caps large-input work but sacrifices search coverage.')
code("""P = smallest sweep cycle
repeat at most 3 times:
    best = P
    for each proposed reversal or relocation of P:
        if area decreases below best and new edges are valid:
            best = proposed cycle
    if best equals P: stop
    P = best
return P and its area""")
section('Why moves preserve simplicity','Each move permutes vertices. Reversals replace two edges and relocations replace three. Every other undirected edge was already valid. Check each new edge against all edges except itself, including other new edges and adjacent overlap checks. This excludes every new violation. Induction from a simple sweep cycle proves feasibility throughout.')
c.showPage()
page('3    Correctness and complexity')
section('3.1.1    Exactness','Every feasible cycle has a rotation starting at the fixed vertex. Its two neighbors differ, so exactly one of its orientations passes the ordering test. The edge tests exclude exactly the forbidden intersections. After each iteration the saved cycle has minimum area among feasible cycles seen so far, by the update rule. Exhaustion proves optimality. The construction below ensures a feasible cycle exists.')
section('3.1.2    Cost of enumeration','There are (n-1)! permutations and (n-1)! / 2 orientations to validate. A cycle has n(n-3)/2 nonadjacent edge pairs. Validation costs at most O(n²), and area costs O(n). This yields an O(n² (n-1)!) time bound. Early exits prevent assuming every cycle incurs quadratic work. Copying candidate orders alone costs at least order n (n-1)! time.')
section('3.1.3    Space','Streaming permutations, the saved cycle and current candidate need O(n) space.')
section('3.2.1    Feasibility of each sweep','The two sort keys form an invertible transformation. For a finite set, adding a sufficiently small positive multiple of the second key to the first reproduces the lexicographic order with distinct projections. Thus every edge along each A-to-B chain strictly advances in one linear coordinate. Nonconsecutive edges on that chain have disjoint projection intervals.')
section('Separation of the chains','The outward chain has a nonempty list of vertices strictly on one side of AB. Except for its endpoints, the whole chain stays strictly on that side by linearity of signed distance. The return chain lies in the opposite closed half-plane, including any chord points. Hence they meet only at A and B. The partition assigns every point once. Choosing the least area among these cycles preserves simplicity.')
section('3.2.2    Running time','Eight comparison sorts dominate the linear scans and shoelace sums. Under unit-cost arithmetic and standard constant expected hash operations the worst sorting order costs Theta(n log n) time. Python sets for duplicate checks and chord merging can take O(n²) time under adversarial hash collisions. Each of the bounded number of moves copies and scores O(n) vertices and checks at most three new edges against n edges.')
section('3.2.3    Space','All arrays and sets together take O(n) auxiliary space. Very large coordinates add integer arithmetic costs.')
c.showPage()
page('4–5    Sampling and experimental design')
section('4    Random instance generator','Each grid location corresponds to one integer, so uniform sampling without replacement gives distinct points. Rejecting collinear sets conditions the distribution on feasibility. We record seeds and store the full small instances and all three cycles.')
code("""rng = Random(seed)
repeat:
    ids = sample n distinct integers from [0, 10^10)
    P = [divmod(i, 100000) for i in ids]
until some point lies off the line through P[0] and P[1]
return P""")
section('5.1    Paired randomized blocks',f'{environment}. After four warm-up passes, each block visits all {len(data["baseline"])} sizes in random order. Each size gets a fresh seeded instance. Both algorithms solve that instance in random order. We measure elapsed time with perf_counter_ns, including input validation but excluding generation and disk access. We take {blocks} observations per size and solver.')
section('5.2    Confidence intervals',f'Average every {BATCH} consecutive blocks within each series to reduce short-term dependence. With r = {blocks//BATCH} batch means, sample standard deviation s and overall mean a, use b = {CRITICAL[blocks]} s / sqrt(r). The multiplier rounds up the two-sided 95% Student critical value with {blocks//BATCH-1} degrees of freedom. Report [a - b, a + b] and require b/a below 0.1.')
section('Stopping rule and assumptions',f'Check after {min(CRITICAL)} blocks and extend to {max(CRITICAL)} if any interval misses the target. Two planned 95% checks give at least 90% nominal coverage per series by the union bound under the model. This is not simultaneous coverage across all sizes. The largest observed absolute lag-one correlation of batch means was {lag:.2f}. Batching reduces but cannot rule out dependence. The intervals assume approximately independent, nearly normal batch means.')
section('Sensitivity to dependence',f'As a diagnostic, regrouping the same records into batches of eight and sixteen gives maximum relative half-widths of {sensitivity(8):.2%} and {sensitivity(16):.2%}, respectively, using 95% Student intervals. These checks use the same observations and are not independent replications.')
section('Which measurements count?','Only the paired run supplies the tables that follow. Earlier sequential timings and the randomized pilot remain separate. Mixing them would combine different timing protocols.')
c.showPage()
page('5    Timing results')
for name,title in zip(methods,['Baseline sweeps','Sweeps with local search']):
    section(title,'Times and interval endpoints are in milliseconds. The final column gives the relative half-width.')
    table(['Points','Mean','Lower','Upper','b/a'],[[r['n']]+[f'{float(r[key]):.4f}' for key in ['mean_ms','lower','upper','relative']] for r in data[name]])
section('Precision check',f'The largest relative half-width was {precision:.2%}. The improved algorithm switches to eight short reversals above 16 points. This explains the drop between 16 and 17 points.')
c.showPage()
page('5    Comparing runtime models')
section('5.3    Regression over the same search budget',f'We fit the improved solver from {ns[0]} to {ns[-1]:,} points. The two smaller sizes use a wider search. The graph shows natural logarithms of means and interval endpoints. Short error bars reflect narrow intervals on a log scale.')
exhibit('time',55,cursor-215,.98)
cursor-=244
section('Power law',f'Least squares gives ln(time in ms) = {k:.4f} + {m:.4f} ln(n), with log-scale R² = {correlation(x,y)**2:.4f}. Exponentiating yields {fit}. This exponent summarizes a finite range and does not establish asymptotic complexity.')
section('Model comparison','For the first two fits, x means n and n ln(n), respectively. Both use least squares on mean milliseconds. We score all three predictions in milliseconds on the same sizes with root mean squared error (RMSE).')
for name,formula,pred in models:
    label(55,cursor,name,11,bold)
    label(140,cursor,formula,11)
    label(540,cursor,f'RMSE {rmse(pred):.3f} ms',11,align='right')
    cursor-=21
cursor-=10
section('Interpretation',f'The {winner.lower()} model has the lowest in-sample RMSE. Large sizes dominate this metric. The power model instead minimizes log-scale residuals, which emphasize relative differences. Sorting still has an n log n comparison bound.')
c.showPage()
page('6    Solution quality')
section('6.1    Paired comparison',f'We used {count} sets per size and the exact minimum on each set. The gap is 100 times (returned area / minimum area - 1). Each hit has zero gap. B denotes baseline and L denotes local search.')
table(['Points','B hits','L hits','B mean %','L mean %'],[[str(n)]+[str(gaps[t][n].count(0)) for t in methods]+[f'{mean(gaps[t][n]):.2f}' for t in methods] for n in sizes])
exhibit('gap',55,cursor-215,.98)
cursor-=240
section('6.2    How much does local search help?',f'Across {total} cases, hits rose from {hits[0]} to {hits[1]}. Mean excess area fell from {averages[0]:.2f}% to {averages[1]:.2f}%. At nine points the largest remaining gap was {max(gaps["improved"][9]):.2f}%. The mean can hide individual failures.')
table(['Points','B median %','L median %','B max %','L max %'],[[str(n)]+[f'{fn(gaps[t][n]):.2f}' for fn in (median,max) for t in methods] for n in sizes])
c.showPage()
page('6–7    A failure case and validation')
section('6.3    Largest baseline gap',f'Seed {case["seed"]} has an optimum of {float(worst["exact"]):,.0f} square units. The baseline gap of {float(worst["baseline_gap"]):.2f}% falls to {float(worst["improved_gap"]):.2f}% after local search. Both diagrams use identical axes and the same points.')
exhibit('pair',55,cursor-210,.96)
cursor-=236
section('7    Functional testing','Boundary tests cover the minimum feasible size and invalid input classes. Known optima test the exact solver. We compare incremental edge checks with full validation on both sides of the search cutoff.')
for i,row in enumerate([('Input or check','Expected','Observed'),('Triangle, square, inset','0.5, 16, 10','0.5, 16, 10'),('Duplicates or collinearity','Reject','Rejected'),('Crossing or overlap','Invalid','Invalid'),('JSON coordinate lists','Valid triangle','Valid'),('Scale by three, translate','Area times nine','Area times nine'),('Local vs full validation','Agreement','Agreement')]):
    for pos,value in zip([53,269,419],row):
        label(pos,cursor,value,11,bold if not i else normal)
    cursor-=20
cursor-=11
section('Grid and regression tests','All 458 feasible subsets of a 3 by 3 grid pass the eight sweep checks and final validation. For 100 random sets we test input reversal, traversal reversal and coordinate transformations. Regression tests replay the stored cycles and reconcile areas, gaps and timing summaries with the raw files.')
c.showPage()
page('8    Discussion and references')
section('When quality matters',f'At nine points local search reached {gaps["improved"][9].count(0)} of {count} optima. The remaining failures show that the best available short move can lead to a local minimum. A better cycle may require a longer reversal, an intermediate increase or more rounds. Exact enumeration remains appropriate for small inputs when a certificate of optimality matters.')
section('What the speed cost buys',f'At {ns[-1]:,} points the mean increased from {old:.2f} to {last:.2f} ms, a factor of {last/old:.2f}. For large instances the search tries only eight adjacent swaps per round. The small-instance gains cannot be extrapolated to this budget. The baseline is preferable when speed matters and the benefit of polishing is unknown.')
section('Limits and next experiment','All measured inputs come from a uniform square grid. Clusters, contour samples and strong collinearity may produce different results. For larger instances we would compare paired area reductions against added time and vary the move budget. Without exact minima, these reductions cannot establish approximation ratios.')
section('References','[1] S. P. Fekete (2000). On Simple Polygonalizations with Optimal Area. Discrete & Computational Geometry 23, 73-110. Theorem 3.1. https://doi.org/10.1007/s004549910005')
section('Course specification','[2] CS301, Fall 2026-2027. Project Report Template, sections 1 through 8 and submission instructions.')
section('Reproduction',f'Run {run} contains raw.csv, timing.csv, quality.csv and quality.jsonl. The supplied RUN.md gives demo, validation and reproduction commands. The two heuristic variants share the same geometry routines.')
c.showPage()
c.save()
start('Presentation',960,540)
c.setFillColor(HexColor(ink))
c.rect(0,0,W,H,fill=1,stroke=0)
label(60,420,'CS301     GROUP 058',18,bold,'#70DFCD')
label(60,287,'Minimum Area Polygonization',54,bold,'#FFFFFF')
label(60,216,'Exact search, directional sweeps and local improvement',25,normal,'#FFFFFF')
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

slide('How small can a simple polygon be?', 'Use each point once and close the cycle without crossing or retracing any edge.', 'square','The square has area 16. A detour through E at (1,2) removes 2 square units on the left or 6 on the right. Only the second cycle meets a threshold of 10.')
slide('Why exact search gets expensive','Minimum area polygonization is NP-hard. Fekete’s grid reduction establishes the decision problem’s hardness.',None,[
('Threshold','Pick’s theorem gives a lower bound of n/2 - 1 for lattice points. Attaining it solves GRID-EMPTY [Fekete, 2000, Theorem 3.1].'),
('Enumeration','Fix one vertex and discard reverse duplicates. Nine points still give 20,160 candidate cycles.'),
('Optimality','Reject crossings and overlaps. The least shoelace area among all remaining cycles is the exact minimum.')])
slide('Each sweep constructs two monotone chains','We try eight directions and keep the smallest simple polygon.','sweep','Walk from A through 1, 2 and 3 to B. Return through 5 and 4. The two chains stay on opposite sides of the chord and advance in projection.')
slide('Local search reduces area without crossings','The best sweep gives a valid starting polygon.',None,[
('Moves','Reverse a short segment or move its first vertex to its end. Check each new edge against the entire cycle.'),
('Budget','Keep the best strict improvement for up to three rounds. Above 16 points, try only eight adjacent swaps per round.'),
('Cost','A fixed number of linear scans follows sorting. With standard hashing, sorting dominates at O(n log n).')])
slide(f'Local search reached {hits[1]} of {total} optima',f'Each point count has {count} paired comparisons against the exact minimum.','gap',f'The baseline reached {hits[0]} optima. Across all inputs, local search reduced mean excess area from {averages[0]:.1f}% to {averages[1]:.1f}%.')
slide('Reordering vertices reduces excess area',f'Seed {case["seed"]} produced the largest baseline error.','pair',f'The gap fell from {float(worst["baseline_gap"]):.1f}% to {float(worst["improved_gap"]):.1f}%. The exact area is {float(worst["exact"]):,.0f} square units.')
slide('How reliable are the timings?',f'We ran {blocks} randomized blocks after four warm-up passes.',None,[
('Pairing','Each block shuffles input sizes and solver order. Both solvers see the same fresh points at each size.'),
('Intervals',f'We use {blocks//BATCH} batch means per series and 95% Student intervals at each of two planned checks.'),
('Precision',f'The largest relative half-width was {precision:.2%}. Batching helps with correlated timings, but dependence can remain.')])
slide('Search depth changes the runtime curve',f'The fit covers {ns[0]} to {ns[-1]:,} points, where each round tries eight swaps.','time',f'{fit}. The {winner.lower()} fit had the smallest error in milliseconds. At {ns[-1]:,} points local search took {last:.1f} ms versus {old:.1f} ms for sweeps alone.')
slide('Choosing between speed and accuracy','All 458 feasible subsets of a 3 by 3 grid passed the validity checks.',None,[
('Exact search','Use enumeration on small inputs when the minimum must be certain.'),
('Local search',f'At nine points it found {gaps["improved"][9].count(0)} of {count} optima. The largest remaining gap was {max(gaps["improved"][9]):.1f}%.'),
('Larger inputs','The sweep alone is faster. Exact comparisons stop at nine points, so we cannot quantify large-input optimality.')])
c.save()
