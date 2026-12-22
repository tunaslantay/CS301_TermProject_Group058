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
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from decimal import Decimal
from unicodedata import normalize
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor

from measure import lecture_intervals
from math import sqrt
from config import (ROOT, CRITICAL, BATCH, RUN, LOCAL_LIMIT, MAX_LENGTH,
                    ROUND_FACTOR, SHAPES, SHAPE_SIZE, WARMUPS, PRECISION)
from math import ceil, floor

root = Path(__file__).resolve().parents[2]
run = sys.argv[1] if len(sys.argv)>1 else RUN
if not run.isidentifier():
    raise ValueError(run)
results = ROOT/run
# Verify calculations before writing any claims about the selected run.
subprocess.run([sys.executable, 'check_coverage.py', run],
               cwd=Path(__file__).resolve().parent, check=True)
coverage_data = json.loads((results/'coverage.json').read_text())
coverage_rows = {name:details['summary'] for name,details in coverage_data['files'].items()}
coverage_rows['Total'] = coverage_data['totals']
tests_run = (results/'tests.txt').read_text().split('Ran ')[-1].split()[0]


def fraction(row, branch=False):
    numerator, denominator = (('covered_branches','num_branches') if branch
                              else ('covered_lines','num_statements'))
    return f"{row[numerator]}/{row[denominator]}"


def coverage_pct(row, branch=False):
    numerator, denominator = map(int, fraction(row,branch).split('/'))
    return f'{numerator/denominator:.1%}'


names = normalize('NFC', os.getenv('CS301_NAMES','Person1, Person2, Person3'))
ink, teal, orange = '#122E46', '#00786D', '#BC4B25'
bold, normal = 'LiberationSans-Bold', 'LiberationSans-Regular'
for font in (bold, normal):
    font_file = Path(__file__).with_name('fonts') / (font + '.ttf')
    pdfmetrics.registerFont(TTFont(font, str(font_file)))


def format_area(value):
    # CSV values are integer or half-integer areas. Preserve the exact fraction.
    return f'{Decimal(str(value)):,f}'.removesuffix('.0')


def rows(name):
    with (results/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


times = rows('timing')
all_cases = rows('quality')
quality = [t for t in all_cases if t['group']=='quality']
stress = {g:[t for t in all_cases if t['group']==g] for g in SHAPES}
caps = sum(t['stop']=='round cap' for t in all_cases)
raw = rows('raw')
direct = list(lecture_intervals(raw))
with (results/'direct.csv').open('w', newline='') as out:
    writer = csv.DictWriter(out, fieldnames=direct[0], lineterminator='\n')
    writer.writeheader()
    writer.writerows(direct)
direct_max = max(t['relative'] for t in direct)
example = direct[-1]
areas = {}
for row in raw:
    areas.setdefault((int(row['n']),row['seed']),{})[row['method']] = float(row['area'])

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
if precision >= PRECISION:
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
# Fit only the chain dynamic programming regime.
large = [r for r in data['improved'] if int(r['n'])>LOCAL_LIMIT]
ns = [int(r['n']) for r in large]
ms = [float(r['mean_ms']) for r in large]
x,y = [list(map(log,seq)) for seq in (ns,ms)]
m,k = linear_regression(x,y)
fit = f'T(n) = {exp(k):.5f} n^{m:.3f} ms'
last = ms[-1]
old = float(data['baseline'][-1]['mean_ms'])
reductions = {n:[100*(1-p['improved']/p['baseline']) for (size,_),p in areas.items()
                 if size==n] for n in ns}
ratio = {int(v['n']):float(v['mean_ms'])/float(u['mean_ms'])
         for u,v in zip(data['baseline'],data['improved'])}
models = []
for title,features in [('Linear',ns),('n ln(n)',[n*log(n) for n in ns])]:
    a,b = linear_regression(features,ms)
    if a < 0:
        a,b = 0,mean(ms)
    elif b < 0:
        a,b = sum(z*t for z,t in zip(features,ms))/sum(z*z for z in features),0
    models.append((title,f'{a:.6g} x {b:+.5g}',[a*z+b for z in features]))
models.append(('Power',fit,[exp(k)*n**m for n in ns]))
def rmse(pred):
    return sqrt(mean((p-t)**2 for p,t in zip(pred,ms)))
winner = min(models,key=lambda r:rmse(r[2]))[0]
def relative(pred):
    return [100*(p/t-1) for p,t in zip(pred,ms)]


def mape(pred):
    return mean(map(abs,relative(pred)))


relative_winner = min(models,key=lambda r:mape(r[2]))[0]
with (results/'models.csv').open('w', newline='') as out:
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['model','n','mean_ms','prediction_ms','relative_error_pct'])
    for title,_,pred in models:
        for n,t,p,e in zip(ns,ms,pred,relative(pred)):
            writer.writerow([title,n,t,p,e])
with (results/'savings.csv').open('w', newline='') as out:
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['n','pairs','mean_pct','median_pct','time_ratio'])
    for n,v in reductions.items():
        writer.writerow([n,len(v),mean(v),median(v),ratio[n]])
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
    if runtime:
        bounds = [log(float(t[key])) for t in large for key in ('lower','upper')]
        bounds.extend(m*z+k for z in x)
        ticks = list(range(floor(min(bounds)),ceil(max(bounds))+2,2))
    else:
        step = max(1,ceil(max(mean(v) for g in gaps.values() for v in g.values())/5))
        ticks = [i*step for i in range(6)]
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
            caption=key.capitalize()+f' area {format_area(worst[key])}'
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


def comparison(kind):
    residual = kind=='residual'
    series = ([(name,relative(pred)) for name,_,pred in models] if residual
              else [('Area reduction',[mean(reductions[n]) for n in ns])])
    step = max(1,ceil(max(abs(v) for _,vs in series for v in vs)/(2 if residual else 4)))
    X = lambda i: 52+392*i/(len(ns)-1)
    Y = lambda v: (112 if residual else 40)+v*36/step
    label(6,210,'Prediction error (%)' if residual else 'Mean area reduction from baseline (%)',11,bold)
    for i in range(-2 if residual else 0,3 if residual else 5):
        label(38,Y(i*step)-3,str(i*step),10,align='right')
        c.setStrokeColor(HexColor('#99AEB5' if i==0 else '#D3DFE2'))
        c.line(45,Y(i*step),451,Y(i*step))
    for i,n in enumerate(ns):
        label(X(i),23,f'{n:,}',10,align='center')
    label(245,5,'Point count (equal spacing by size)',10,align='center')
    for j,(name,values) in enumerate(series):
        color=[teal,orange,ink][j]
        c.setFillColor(HexColor(color))
        c.setStrokeColor(HexColor(color))
        if residual:
            label(230+j*81,210,name,10,bold,color)
        for i,v in enumerate(values):
            if residual:
                if i:
                    c.line(X(i-1),Y(values[i-1]),X(i),Y(v))
                c.circle(X(i),Y(v),3,fill=1,stroke=0)
            else:
                c.rect(X(i)-14,Y(0),28,Y(v)-Y(0),stroke=0,fill=1)
                label(X(i),Y(v)+6,f'{v:.1f}',10,bold,color,'center')


def chain_example():
    # The seven points use the same coordinates as test_dp_example.
    ys = [9,4,6,6,2,9,9]
    for j,order in enumerate([[0,1,2,3,4,5,6],[0,2,1,3,5,4,6]]):
        points = [(24+j*240+31*i,22+17*y) for i,y in enumerate(ys)]
        col = [orange,teal][j]
        c.setStrokeColor(HexColor(col))
        c.setLineWidth(2)
        for u,v in zip(order,order[1:]):
            c.line(*points[u],*points[v])
        for i,(a,b) in enumerate(points):
            c.setFillColor(HexColor(col))
            c.circle(a,b,3,fill=1,stroke=0)
            label(a,b+10,str(i),11,bold,ink,'center')
        label(120+240*j,16,['Original chain','Two compatible swaps'][j],12,bold,col,'center')


def exhibit(kind,x,y,scale=1):
    c.saveState()
    c.translate(x,y)
    c.scale(scale,scale)
    if kind=='chain':
        chain_example()
    elif kind in ['residual','savings']:
        comparison(kind)
    elif kind in ['pair','sweep','square']:
        drawing(kind)
    else:
        graph(kind)
    c.restoreState()


for kind in ['pair','time','gap','sweep','square','residual','savings','chain']:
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
label(52,cursor,names,min(13,490/c.stringWidth(names,bold,1)),bold)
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
section('2.1.3    Orientation and segment intersection [6]','For points A, B and C, let D(A,B,C) = (Bx - Ax)(Cy - Ay) - (By - Ay)(Cx - Ax). Positive means counterclockwise, negative means clockwise and zero means collinear. Lecture 15 uses this determinant for segment tests.')
code('''intersect(A,B,C,D):
    if x or y bounding intervals are disjoint: return false
    u = cross(A,B,C) * cross(A,B,D)
    v = cross(C,D,A) * cross(C,D,B)
    return u <= 0 and v <= 0''')
section('Boundary cases','The bounding boxes reject separated collinear segments. Zero products retain endpoint contact or overlap. A nonadjacent contact invalidates the polygon. Consecutive edges may share their endpoint, so they use the separate middle-vertex test above.')
c.showPage()
page('2.2    Sweep construction')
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

exhibit('sweep',57,cursor-190,.96)
cursor-=226
section('A horizontal sweep','Sort by horizontal projection from A to B. Travel through 1, 2 and 3 in increasing order, then return through 5 and 4 in decreasing order. The dashed chord only determines the two sides.')
c.showPage()
page('2.2    Improving a sweep polygon')
section('Deterministic search [7]','For fixed coordinates, sorting keys, directions and tie rules determine the result. A heuristic can be deterministic and still miss the minimum. Seeded randomness creates test inputs and shuffles the benchmark schedule. It does not choose solver moves.')
section('Bounded best improvement',f'For n up to {LOCAL_LIMIT}, try every cyclic start and lengths 2 through min({MAX_LENGTH},n-2). Reverse the segment (a 2-opt move [3]), or for lengths above two move its first vertex to its end. The objective here is area. Larger inputs use the chain algorithm on the next page.')
code(f"""P = smallest sweep cycle
repeat at most {ROUND_FACTOR}n times:
    best = P
    for each reversal or relocation of P:
        if area is below best and new edges are valid:
            best = proposed cycle
    if best equals P: return P, local optimum
    P = best
return P, round cap""")
section('Why moves preserve simplicity','Each move permutes vertices. Reversals replace two edges and relocations replace three. Every other undirected edge was already valid. Check each new edge against all edges except itself, including other new edges and adjacent overlap checks. This excludes every new violation. Induction from a simple sweep cycle proves feasibility throughout.')
c.showPage()
page('2.2    Optimizing both chains')
section('Why switch algorithms?',f'With a fixed move length limit, testing every start costs O(n²) per round, up to O(n³) with {ROUND_FACTOR}n rounds. We allow two changes per vertex on average as a safety budget. We chose {LOCAL_LIMIT} to keep this wider search on small instances. This is a tunable engineering choice. We measure both sides of the cutoff.')
section('Disjoint windows','On each chain of the best sweep, consider every consecutive four vertices a,b,c,d. Swapping b and c keeps both endpoints fixed. Reject the swap if edges ac and bd intersect or either new interior turn is collinear. Use signed triangle areas to calculate the saving in constant time.')
section('Area calculation','Let C(a,b,c) denote the cross product of b-a and c-a. Let s be the sign of the original shoelace sum. The decrease in twice the area is s times [C(a,b,c) + C(a,c,d) - C(a,c,b) - C(a,b,d)]. Orientation stays fixed because each chain stays on its side and the endpoints stay fixed.')
section('Dynamic programming','G[i] is the greatest saving through vertex i. The last window is either absent, giving G[i-1], or present, leaving the best prefix through i-3. Windows may share an endpoint. Induction proves optimality among these disjoint swaps only.')
code("""for each chain in cycle order:
    initialize G to zeros
    for i from 3 through the final index:
        G[i] = G[i-1]
        if valid and G[i-3] + saving > G[i]:
            G[i] = G[i-3] + saving
            mark i
    backtrack from the end, stepping 3 at a selected
    swap and 1 otherwise
join the two chains at their original endpoints""")
section('Why it stays simple','Every changed path stays inside its original projection interval. Different windows can meet only at a shared endpoint. The local tests exclude crossings and overlaps within a window. The two chains remain in separate half-planes as proved next. The scan and backtracking take O(n) time and space.')
c.showPage()
page('2.2    A dynamic programming example')
section('Overlapping choices [5]','Lecture 12 builds larger solutions from saved subproblems. Here G[i] stores the best saving through vertex i. Each legal four-vertex window competes with earlier windows that use any of its three edges. We measure savings in twice-area units to keep arithmetic exact.')
exhibit('chain',58,cursor-196,.96)
cursor-=227
section('A seven-vertex chain','Vertex i has x coordinate i. The y values are 9, 4, 6, 6, 2, 9 and 9. For positive orientation the legal improving windows ending at 3, 5 and 6 save 5, 7 and 4 units. The window ending at 4 offers no accepted improvement.')
table(['End i','Saving','Skip','Take','G[i]'],[['3','5','0','5','5'],['4','-','5','-','5'],['5','7','5','7','7'],['6','4','7','9','9']])
section('Backtracking','At i = 6, choose 4 + G[3] = 9 over G[5] = 7. Swap vertices 4 and 5, then 1 and 2. The windows share vertex 3 but no edge. Together they remove 4.5 area units. Taking only the largest single saving would remove 3.5.')
section('Scope of the result','The recurrence finds the best disjoint set of these swaps. The example isolates one chain to show the subroutine. A full seven-point input takes the small-instance search branch.')
c.showPage()
page('3    Correctness and complexity')
section('3.1.1    Exactness','Every feasible cycle has a rotation starting at the fixed vertex. Its two neighbors differ, so exactly one of its orientations passes the ordering test. The edge tests exclude exactly the forbidden intersections. After each iteration the saved cycle has minimum area among feasible cycles seen so far, by the update rule. Exhaustion proves optimality. The construction below ensures a feasible cycle exists.')
section('3.1.2    Cost of enumeration','There are (n-1)! permutations and (n-1)! / 2 orientations to validate. A cycle has n(n-3)/2 nonadjacent edge pairs. Validation costs at most O(n²), and area costs O(n). This yields an O(n² (n-1)!) time bound. Early exits prevent assuming every cycle incurs quadratic work. Copying candidate orders alone costs at least order n (n-1)! time.')
section('3.1.3    Space','Streaming permutations, the saved cycle and current candidate need O(n) space.')
section('3.2.1    Feasibility of each sweep','The two sort keys form an invertible transformation. For a finite set, adding a sufficiently small positive multiple of the second key to the first reproduces the lexicographic order with distinct projections. Thus every edge along each A-to-B chain strictly advances in one linear coordinate. Nonconsecutive edges on that chain have disjoint projection intervals.')
section('Separation of the chains','The outward chain has a nonempty list of vertices strictly on one side of AB. Except for its endpoints, the whole chain stays strictly on that side by linearity of signed distance. The return chain lies in the opposite closed half-plane, including any chord points. Hence they meet only at A and B. The partition assigns every point once. Choosing the least area among these cycles preserves simplicity.')
section('3.2.2    Running time','Eight comparison sorts dominate the linear scans and shoelace sums. Under unit-cost arithmetic and standard constant expected hash operations the worst sorting order costs Theta(n log n) time. Python sets for duplicate checks and chord merging can take O(n²) time under adversarial hash collisions. The fixed small-input cutoff bounds the cubic branch. The large branch adds only a linear scan.')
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
section('5.1    Paired randomized blocks',f'{environment}. After {WARMUPS} warm-up passes, each block visits all {len(data["baseline"])} sizes in random order. Each size gets a fresh seeded instance. Both algorithms solve that instance in random order. We measure elapsed time with perf_counter_ns, including input validation but excluding generation and disk access. We take {blocks} observations per size and solver.')
section('5.2    Direct Student interval [4]',f'Lecture 10 uses the Central Limit Theorem to motivate an approximately normal sample mean for sufficiently many independent observations with finite variance. For N = {blocks} raw calls per series, let m be the sample mean and sd the sample standard deviation with divisor N - 1. The estimated standard error is s_m = sd / sqrt(N).')
code(f'''95% interval = [m - b, m + b]
b = t * s_m,  t = {example["t"]:.5f},  df = {blocks-1}
relative half-width = b / m''')
section('Worked example',f'For the improved solver at {example["n"]:,} points, m = {example["mean_ms"]:.4f} ms, sd = {example["sd_ms"]:.4f} ms and s_m = {example["se_ms"]:.4f} ms. The direct interval is [{example["lower"]:.4f}, {example["upper"]:.4f}] ms. Successive calls may be correlated, so we also calculate intervals using batch means.')
c.showPage()
page('5    Direct intervals from raw calls')
for name,title in zip(methods,['Baseline sweeps','Improved solver']):
    section(title,'Mean and direct 95% interval endpoints in milliseconds. The last column gives b/m.')
    table(['Points','Mean','Lower','Upper','b/m'],[[str(t['n'])]+[f'{t[key]:.4f}' for key in ['mean_ms','lower','upper','relative']] for t in direct if t['method']==name])
section('Precision',f'The largest direct b/m was {direct_max:.2%}. The batch calculation gives a maximum of {precision:.2%}. Both are below {PRECISION:.0%}. The two calculations use the same observations.')
c.showPage()
page('5    Checking timing dependence')
section('Why use batches?','Independently generated inputs do not make successive timings independent. Scheduling or other activity on the machine can affect several consecutive calls. Grouping adjacent observations lets us assess how sensitive the interval is to that dependence.')
section('Batch confidence intervals',f'Average every {BATCH} consecutive blocks within each series to reduce short-term dependence. With r = {blocks//BATCH} batch means, sample standard deviation s and overall mean a, use b = {CRITICAL[blocks]} s / sqrt(r). The multiplier rounds up the two-sided 95% Student critical value with {blocks//BATCH-1} degrees of freedom. Report [a - b, a + b] and require b/a below {PRECISION}.')
section('Stopping rule and assumptions',f'We checked {min(CRITICAL)} blocks and used {blocks} for the final estimates. Two planned 95% checks give at least 90% nominal coverage per series by the union bound under the model. This is not simultaneous coverage across all sizes. The largest observed absolute lag-one correlation of batch means was {lag:.2f}. Batching reduces but cannot rule out dependence. The intervals assume approximately independent, nearly normal batch means.')
section('Sensitivity to dependence',f'As a diagnostic, regrouping the same records into batches of eight and sixteen gives maximum relative half-widths of {sensitivity(8):.2%} and {sensitivity(16):.2%}, respectively, using 95% Student intervals. These checks use the same observations and are not independent replications.')
section('Execution environment','The benchmark ran one solver at a time in a single Python thread. We timed the solver call only. Verification workers replayed saved inputs separately and did not contribute timings.')
host = results/'verification_host.txt'
if host.exists():
    section('Hardware observed during verification',host.read_text().strip())
section('Which measurements count?',f'The final run includes the first {min(CRITICAL)} blocks once. Seeds encode the study, size and trial in separate 32-bit fields. Only paired solvers share a seed.')
c.showPage()
page('5    Intervals from batch means')
for name,title in zip(methods,['Baseline sweeps','Improved solver']):
    section(title,'Times and interval endpoints are in milliseconds. The final column gives the relative half-width.')
    table(['Points','Mean','Lower','Upper','b/a'],[[r['n']]+[f'{float(r[key]):.4f}' for key in ['mean_ms','lower','upper','relative']] for r in data[name]])
section('Precision check',f'The largest relative half-width was {precision:.2%}. The search switches from full local scans to chain optimization between {LOCAL_LIMIT} and {LOCAL_LIMIT+1} points.')
c.showPage()
page('5    Comparing runtime models')
section('5.3    Log-log regression [4]',f'We fit the improved solver from {ns[0]} to {ns[-1]:,} points. Smaller sizes use the wider search. The graph shows natural logarithms of means and interval endpoints. Changing both logarithms from base 2 to natural logs leaves the fitted slope unchanged.')
exhibit('time',55,cursor-215,.98)
cursor-=244
section('Power law',f'Least squares gives ln(time in ms) = {k:.4f} + {m:.4f} ln(n), with log-scale R² = {correlation(x,y)**2:.4f}. Exponentiating yields {fit}. This exponent summarizes a finite range and does not establish asymptotic complexity.')
section('Model comparison','The first two fits use x = n or n ln(n). Nonnegative least squares avoids negative times. When the intercept would be negative we refit through zero. We score all three predictions in milliseconds on the same sizes with root mean squared error (RMSE).')
for name,formula,pred in models:
    label(55,cursor,name,11,bold)
    label(140,cursor,formula,11)
    label(540,cursor,f'RMSE {rmse(pred):.3f} ms     MAPE {mape(pred):.1f}%',11,align='right')
    cursor-=21
cursor-=10
section('Interpretation',f'The {winner.lower()} model has the lowest in-sample RMSE. Large sizes dominate this metric. The power model instead minimizes log-scale residuals, which emphasize relative differences. Sorting still has an n log n comparison bound.')
c.showPage()
page('5    Where the models miss')
section('5.4    Relative errors','Signed prediction error is 100 times (prediction / observed mean - 1). Positive values indicate overestimation. MAPE averages the absolute percentages, giving each size equal weight regardless of runtime.')
exhibit('residual',55,cursor-218,1)
cursor-=253
table(['Points','Mean ms','Linear %','n ln(n) %','Power %'],[[f'{n:,}',f'{ms[i]:.3f}']+[f'{relative(pred)[i]:+.1f}' for _,_,pred in models] for i,n in enumerate(ns)])
section('What the metrics tell us',f'{relative_winner} has the lowest mean absolute percentage error. The lowest RMSE belongs to {winner}. We compare predictions on the same sizes used for fitting. These are descriptive fits, not estimates of out-of-sample performance.')
section('Range of use',f'Use these curves only over {ns[0]} to {ns[-1]:,} points on comparable hardware. Below this range, the solver tests a different neighborhood. Forcing a negative intercept to zero removes impossible predictions but may increase error near the lower end.')
c.showPage()
page('6    Solution quality')
section('6.1    Paired comparison',f'We used {count} fresh uniform sets per size and the exact minimum on each set. The gap is 100 times (returned area / minimum area - 1). Each hit has zero gap. B denotes baseline and L denotes local search.')
table(['Points','B hits','L hits','B mean %','L mean %'],[[str(n)]+[str(gaps[t][n].count(0)) for t in methods]+[f'{mean(gaps[t][n]):.2f}' for t in methods] for n in sizes])
exhibit('gap',55,cursor-215,.98)
cursor-=240
section('6.2    How much does local search help?',f'Across {total} cases, hits rose from {hits[0]} to {hits[1]}. Mean excess area fell from {averages[0]:.2f}% to {averages[1]:.2f}%. At {sizes[-1]} points the worst gap was {max(gaps["improved"][sizes[-1]]):.2f}%.')
table(['Points','B median %','L median %','B max %','L max %'],[[str(n)]+[f'{fn(gaps[t][n]):.2f}' for fn in (median,max) for t in methods] for n in sizes])
c.showPage()
page('6    Quality at larger sizes')
section('6.3    Reduction from the sweep baseline',f'Each timing block also records both output areas. For each size, we average 100 times (1 - improved area / sweep area) over {blocks} pairs. A larger value indicates greater savings. This does not measure distance from the unknown optimum.')
exhibit('savings',55,cursor-218,1)
cursor-=250
table(['Points','Mean %','Median %','Wins','Time ratio'],[[f'{n:,}',f'{mean(v):.2f}',f'{median(v):.2f}',str(sum(t>0 for t in v)),f'{ratio[n]:.2f}x'] for n,v in reductions.items()])
section('Cost of a smaller polygon',f'At {ns[-1]:,} points the mean reduction was {mean(reductions[ns[-1]]):.2f}% for a time ratio of {last/old:.2f}. The earlier fixed set of eight swaps touched a shrinking fraction of each chain. The new scan considers every four-vertex window and chooses compatible improvements together.')
section('Why we separate the comparisons','We compute the time ratio from mean times, and the area reduction from paired instances. Neither ratio compares different machines or old runs. The small-input solver instead searches across both chains, so its results need separate interpretation.')
c.showPage()
page('6    Generalization and termination')
section('6.4    Structured inputs',f'Each family has {len(stress[SHAPES[0]])} new sets of {SHAPE_SIZE} points. We also enumerate each minimum. Gaps are percentages above that minimum. We keep these families separate from the uniform evaluation.')
table(['Family','B hits','L hits','B mean %','L mean %'],[[g]+[str(sum(float(r[t+"_gap"])==0 for r in v)) for t in methods]+[f'{mean(float(r[t+"_gap"]) for r in v):.2f}' for t in methods] for g,v in stress.items()])
section('Geometry of the four families','Clustered sets alternate between two separated squares. Thin sets have small vertical jitter and a raised final point. Convex samples lie on a parabola, so every point is extreme and the boundary order is forced. The 4 by 4 lattice stresses ties and collinearity. These are diagnostics rather than estimates for all possible distributions.')
section('6.5    Did the search stop early?',f'Across all {len(all_cases)} small sets, {len(all_cases)-caps} stopped without an improving move and {caps} reached the round cap. We replay every reported local optimum and check its complete configured neighborhood. A local optimum can still miss a better global cycle.')
section('A separate exact check','The production solver enumerates permutations. A second search builds paths one vertex at a time, excluding edges that pass through another vertex or cross an existing edge. It sums signed triangle areas and checks the closing edge. Every saved minimum agrees with that search.')
section('Independence of the evaluation','The fresh uniform and structured samples use different seed domains from earlier development runs. Each size and trial has a unique seed. Reusing the same sets for both solvers is deliberate. Results on these samples do not guarantee accuracy on unrelated distributions.')
c.showPage()
page('6–7    A failure case and validation')
section('6.6    Largest uniform baseline gap',f'Seed {case["seed"]} has an optimum of {format_area(worst["exact"])} square units. The baseline gap of {float(worst["baseline_gap"]):.2f}% falls to {float(worst["improved_gap"]):.2f}% after local search. Both diagrams use identical axes and the same points.')
exhibit('pair',55,cursor-210,.96)
cursor-=236
section('7    Functional testing','Boundary tests cover the minimum feasible size and invalid input classes. Known optima test the exact solver. We compare local checks with full validation and test the chain algorithm against exhaustive window selection.')
for i,row in enumerate([('Input or check','Expected','Observed'),('Triangle, square, inset','0.5, 16, 10','0.5, 16, 10'),('Duplicates or collinearity','Reject','Rejected'),('Crossing or overlap','Invalid','Invalid'),('JSON coordinate lists','Valid triangle','Valid'),('Scale by three, translate','Area times nine','Area times nine'),('Local vs full validation','Agreement','Agreement')]):
    for pos,value in zip([53,269,419],row):
        label(pos,cursor,value,11,bold if not i else normal)
    cursor-=20
cursor-=11
section('Grid and regression tests','All 458 feasible subsets of a 3 by 3 grid pass the eight sweep checks and final validation. For 100 random sets we test input reversal, traversal reversal and coordinate transformations. Regression tests replay the stored cycles and reconcile areas, gaps and timing summaries with the raw files.')
c.showPage()
page('7    Test design and measured coverage')
section('7.1    Black-box equivalence classes [4]','These tests use the specification to predict the outcome without inspecting internal state. The classes separate infeasible inputs, valid boundary cases and forbidden geometric contacts.')
for i,row in enumerate([('Input class','Representative','Expected result'),('Too few or repeated','Empty, two, duplicate','Reject'),('Degenerate','Collinear triple','Reject'),('Smallest feasible','Unit right triangle','Area 0.5'),('Convex or interior','Square, inset point','Valid cycle'),('Nonadjacent contact','Touch or overlap','Invalid cycle')]):
    for pos,value in zip([52,222,406],row):
        label(pos,cursor,value,11,bold if not i else normal)
    cursor-=19
cursor-=14
section('7.2    White-box decisions [4]',f'Tests enter both branches at {LOCAL_LIMIT} and {LOCAL_LIMIT+1} points. They force the round limit, retry after a collinear draw and compare the dynamic program with exhaustive choices. Fault injection exercises invalid solver outputs and timing failures. Synthetic clocks run only in temporary test folders.')
section('Measured coverage',f'coverage.py {coverage_data["meta"]["version"]} tracked {tests_run} tests. Counts show executed statements and branch destinations over their respective totals. The final columns report each percentage separately.')
for i,row in enumerate([('Module','Statements','Branches','Stmt %','Branch %')]+[(name,fraction(r),fraction(r,True),coverage_pct(r),coverage_pct(r,True)) for name,r in coverage_rows.items()]):
    for j,value in enumerate(row):
        label([52,230,332,428,538][j],cursor,value,11,bold if not i or row[0]=='Total' else normal,teal if not i else ink,'right' if j else 'left')
    cursor-=19
cursor-=12
section('What coverage means','Branch destinations measure decision outcomes at the source-line level. Compound Boolean conditions can have additional combinations. These counts exclude tests, publishing and packaging. They do not establish full path coverage or prove correctness.')
section('7.3    Additional checks','The exhaustive grid, metamorphic transformations and independent search complement coverage. A test can visit a line without detecting an incorrect result, so each check also compares behavior with a known answer or invariant.')
c.showPage()
page('8    Discussion')
section('When quality matters',f'At {sizes[-1]} points local search reached {gaps["improved"][sizes[-1]].count(0)} of {count} uniform optima. A better cycle may require a longer reversal or a temporary increase in area. Use exhaustive search when a certificate of optimality matters.')
section('What the speed cost buys',f'At {ns[-1]:,} points the mean increased from {old:.2f} to {last:.2f} ms. The mean area reduction was {mean(reductions[ns[-1]]):.2f}%. These are paired measurements of speed and area. The chain algorithm optimizes disjoint swaps on one sweep ordering, not arbitrary permutations.')
section('Limits and next experiment','The switch to chain optimization changes the available moves abruptly. A future experiment could vary this cutoff while holding the inputs fixed. The timing study uses one machine, and the structured tests have small samples. There is no proven approximation ratio.')
section('How the fitted models differ',f'{winner} gives the lowest root mean squared error in milliseconds. Large inputs dominate this score. {relative_winner} gives the lowest mean absolute percentage error. That metric gives each input size equal weight. Both scores describe the measured range.')
section('Reading the evidence','Raw and batched timing intervals answer the same question under different assumptions. Exact comparisons establish gaps only on small inputs. The large-instance percentages instead describe savings over the sweep baseline.')
c.showPage()
page('References and reproduction')
section('References','[1] S. P. Fekete (2000). On Simple Polygonalizations with Optimal Area. Discrete & Computational Geometry 23, 73-110. Theorem 3.1. https://doi.org/10.1007/s004549910005')
section('Course specification','[2] CS301, Fall 2026-2027. Project Report Template, sections 1 through 8 and submission instructions.')
section('Local search','[3] G. A. Croes (1958). A Method for Solving Traveling-Salesman Problems. Operations Research 6(6), 791-812. https://doi.org/10.1287/opre.6.6.791. We adapt edge exchange to area minimization and explicitly enforce simplicity.')
section('CS301 lecture material','Hüsnü Yenigün, CS301 Algorithms, previous offerings. Slide numbers refer to the supplied course files.')
section('[4] Lecture 10, Test Design','Slides 3-8 distinguish functional and performance testing and introduce equivalence classes and statement, decision and path coverage. Slides 9-17 cover fitted lines, log-log plots and Student intervals.')
section('[5] Lecture 12, Shortest Path Problems','Slides 60-65 illustrate a recurrence over stored subproblems. The chain recurrence here uses a different objective and state.')
section('[6] Lecture 15, Computational Geometry','Pages 9-21 cover orientation, bounding boxes, segment crossing and boundary conditions.')
section('[7] Lecture 16, Randomized Algorithms','Slides 15-18 distinguish deterministic and randomized algorithms.')
section('Reproduction',f'Run {run} contains raw.csv, timing.csv, quality.csv and quality.jsonl. The supplied RUN.md gives demo, validation and reproduction commands. Run replay.py to regenerate every paired input and compare returned areas with the saved data.')
c.showPage()
c.save()
start('Presentation',960,540)
c.setFillColor(HexColor(ink))
c.rect(0,0,W,H,fill=1,stroke=0)
label(60,420,'CS301     GROUP 058',18,bold,'#70DFCD')
label(60,287,'Minimum Area Polygonization',54,bold,'#FFFFFF')
label(60,216,'Exact search, directional sweeps and local improvement',25,normal,'#FFFFFF')
label(60,78,names,min(18,840/c.stringWidth(names,normal,1)),normal,'#FFFFFF')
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
slide('When do two segments intersect?', 'Lecture 15, pages 13-21. A cross product gives the direction of a turn.',None,[
('Quick rejection','Reject the pair if the segments have disjoint horizontal or vertical ranges.'),
('Orientation','Check both endpoints against the other segment’s line. Opposite signs or a zero pass the test. Repeat in the other direction.'),
('Contact','Nonadjacent edges cannot touch. Adjacent edges may meet at their common endpoint but cannot overlap.')])
slide('Each sweep constructs two monotone chains','Eight fixed directions determine the candidates. The experiment randomizes inputs and timing order.','sweep','Walk from A through 1, 2 and 3 to B. Return through 5 and 4. The two chains stay on opposite sides of the chord and advance in projection.')
slide('Local search reduces area without crossings','The best sweep gives a valid starting polygon.',None,[
('Moves','Reverse a short segment or move its first vertex to its end. Check each new edge against the entire cycle.'),
('Budget',f'Up to {LOCAL_LIMIT} points, scan all cyclic starts for at most {ROUND_FACTOR}n rounds. Stop when no legal move improves area.'),
('Termination',f'{len(all_cases)-caps} of {len(all_cases)} small cases reached a local optimum. The round cap stopped {caps}.')])
slide('Large polygons allow many swaps at once',f'Above {LOCAL_LIMIT} points, we optimize disjoint windows on each chain.',None,[
('Candidate','For each four consecutive vertices, swap the middle two. Reject crossings and collinear turns.'),
('Choice','Keep the best prefix so far or take the swap and add the best saving three positions back.'),
('Cost','The scan takes linear time. Eight directional sorts dominate at O(n log n) with standard hashing.')])
slide('Two compatible swaps beat one larger swap','Each vertex keeps its original number. The diagram shows one chain in a larger polygon.','chain','The largest single swap saves 3.5 square units. Swapping 1 with 2 and 4 with 5 saves 4.5. The two windows share vertex 3 and no edges.')
slide(f'Local search reached {hits[1]} of {total} optima',f'Each point count has {count} paired comparisons against the exact minimum.','gap',f'The baseline reached {hits[0]} optima. On uniform sets, local search reduced mean excess area from {averages[0]:.1f}% to {averages[1]:.1f}%.')
slide('Reordering vertices reduces excess area',f'Seed {case["seed"]} produced the largest baseline error.','pair',f'The gap fell from {float(worst["baseline_gap"]):.1f}% to {float(worst["improved_gap"]):.1f}%. The exact area is {format_area(worst["exact"])} square units.')
slide('How we estimate mean runtime',f'Lecture 10, slides 13-17. Each solver and size has {blocks} timed observations.',None,[
('Standard error','The Central Limit Theorem motivates using the sample mean m. Estimate its standard error as sd / sqrt(N).'),
('95% interval',f'Use m ± t times the standard error, with t = {example["t"]:.4f} for {blocks-1} degrees of freedom.'),
('Example',f'At {example["n"]:,} points the improved solver averaged {example["mean_ms"]:.2f} ms. The direct interval runs from {example["lower"]:.2f} to {example["upper"]:.2f} ms.')])
slide('How reliable are the timings?',f'We ran {blocks} randomized blocks after {WARMUPS} warm-up passes.',None,[
('Pairing','Each block shuffles input sizes and solver order. Both solvers see the same fresh points at each size.'),
('Intervals',f'We use {blocks//BATCH} batch means per series and 95% Student intervals at each of two planned checks.'),
('Precision',f'Maximum relative half-widths were {direct_max:.2%} for raw calls and {precision:.2%} for batches. Dependence can remain.')])
slide('Runtime with chain optimization',f'The fit covers {ns[0]} to {ns[-1]:,} points, where we scan both chains.','time',f'{fit}. {winner} gave the lowest RMSE in milliseconds. {relative_winner} gave the lowest mean absolute percentage error (MAPE).')
slide('Area savings and runtime cost',f'We compared {blocks} paired results at each large input size.','savings',f'At {ns[-1]:,} points the solver reduced area by {mean(reductions[ns[-1]]):.1f}% on average. It took {last/old:.2f} times as long as the sweep alone.')
slide('How we checked correctness','The tests cover invalid inputs, known optima and both improvement strategies.',None,[
('Geometry','Reject crossings, overlapping edges and duplicate vertices. All 458 feasible small-grid subsets passed.'),
('Exact results',f'A separate path search confirmed the minimum areas for all {len(all_cases)} small sets, including four structured families.'),
('Chain swaps','On short chains we enumerated every compatible window selection and checked the dynamic program against the best.')])
slide('Black-box and white-box testing',f'Lecture 10, slides 6-8. We ran {tests_run} automated tests on the solver, measurement and configuration modules.',None,[
('Black box','Check equivalence classes such as duplicate inputs, valid triangles and polygons with forbidden contacts.'),
('White box',f'Exercise both sides of the {LOCAL_LIMIT}-point cutoff, retry logic and the search limit.'),
('Coverage',f'{fraction(coverage_rows["Total"])} statements and {fraction(coverage_rows["Total"],True)} branch destinations executed. These counts do not prove correctness or cover every path.')])
slide('Choosing between speed and accuracy','Each method offers a different guarantee.',None,[
('Exact search','Use enumeration on small inputs when the minimum must be certain.'),
('Local search',f'At {sizes[-1]} points it found {gaps["improved"][sizes[-1]].count(0)} of {count} uniform optima. The largest remaining gap was {max(gaps["improved"][sizes[-1]]):.1f}%.'),
('Larger inputs','The sweep alone is faster. Chain optimization reduces area, but the gap to the true minimum remains unknown.')])
c.save()
