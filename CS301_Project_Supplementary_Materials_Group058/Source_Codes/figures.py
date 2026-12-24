"""Load the results of one run and draw the figures of the report and slides."""
import csv
import json
import os
import sys
from decimal import Decimal
from math import ceil, exp, floor, log
from pathlib import Path
from statistics import correlation, linear_regression, mean, median
from unicodedata import normalize

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from config import LOCAL_LIMIT, ROOT, RUN, SHAPES
from measure import lecture_intervals

run = sys.argv[1] if len(sys.argv) > 1 else RUN
if not run.isidentifier():
    raise ValueError(run)
results = ROOT/run
names = normalize('NFC', os.getenv(
    'CS301_NAMES', 'Mehmet Tuna Aslantay, Barış Mert Türegün, Helin Yağmur Çağine'))

ink, teal, orange, gold = '#122E46', '#00786D', '#BC4B25', '#C99A2E'
bold, normal = 'LiberationSans-Bold', 'LiberationSans-Regular'
for font in (bold, normal):
    pdfmetrics.registerFont(TTFont(font, str(Path(__file__).with_name('fonts')/(font+'.ttf'))))
pdfmetrics.registerFontFamily(normal, normal=normal, bold=bold, italic=normal, boldItalic=bold)


# ---------- data ----------

def rows(name):
    with (results/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def format_area(value):
    # Areas are integers or half integers.
    return f'{Decimal(str(value)):,f}'.removesuffix('.0')


methods = ('baseline', 'improved', 'chain')
titles = {'baseline': 'Sweep only', 'improved': 'Local search', 'chain': 'Chain DP'}
colors = {'baseline': orange, 'improved': teal, 'chain': gold}

all_cases = rows('quality')
for case_row, chain_row in zip(all_cases, rows('chain_quality'), strict=True):
    if case_row['seed'] != chain_row['seed']:
        raise ValueError('chain_quality.csv does not match quality.csv')
    case_row.update(chain=chain_row['chain'], chain_gap=chain_row['chain_gap'])
uniform = [r for r in all_cases if r['group'] == 'quality']
families = {g: [r for r in all_cases if r['group'] == g] for g in SHAPES}
quality_sizes = sorted({int(r['n']) for r in uniform})
trials = len(uniform)//len(quality_sizes)


def gap_list(case_rows, method):
    return [float(r[method+'_gap']) for r in case_rows]


gaps = {m: {n: gap_list([r for r in uniform if int(r['n']) == n], m)
            for n in quality_sizes} for m in methods}
hits = {m: gap_list(uniform, m).count(0) for m in methods}
averages = {m: mean(gap_list(uniform, m)) for m in methods}

# Uniform instance on which the local search is furthest from the optimum.
worst = max(uniform, key=lambda r: float(r['improved_gap']))
worst_case = next(d for d in map(json.loads, (results/'quality.jsonl').read_text().splitlines())
                  if d['seed'] == int(worst['seed']))

raw = rows('raw')
direct = list(lecture_intervals(raw))
timing = [t for t in direct if t['method'] == 'improved']
samples = timing[0]['samples']
sizes = [t['n'] for t in timing]
areas = {}
for r in raw:
    areas.setdefault((int(r['n']), r['block']), {})[r['method']] = float(r['area'])
savings = {n: [100*(1-p['improved']/p['baseline']) for (size, _), p in areas.items() if size == n]
           for n in sizes}
base_ms = {t['n']: t['mean_ms'] for t in direct if t['method'] == 'baseline'}
mean_ms = {t['n']: t['mean_ms'] for t in timing}

large = [t for t in timing if t['n'] > LOCAL_LIMIT]
small = [t for t in timing if t['n'] <= LOCAL_LIMIT]


def fit(series):
    """Least squares line through (ln n, ln mean time)."""
    x = [log(t['n']) for t in series]
    y = [log(t['mean_ms']) for t in series]
    slope, intercept = linear_regression(x, y)
    return slope, intercept, correlation(x, y)**2


slope, intercept, r2 = fit(large)
small_slope = fit(small)[0]
tail_slope = fit([t for t in large if t['n'] >= 1000])[0]
# Slope that a pure c*n*ln(n) function shows between the same end points.
def nlogn_slope(a, b):
    return 1 + log(log(b)/log(a))/log(b/a)


def write_csv(name, header, body):
    with (results/(name+'.csv')).open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(body)


write_csv('direct', direct[0], [t.values() for t in direct])
write_csv('savings', ['n', 'pairs', 'mean_pct', 'median_pct', 'time_ratio'],
          [[n, len(v), mean(v), median(v), mean_ms[n]/base_ms[n]] for n, v in savings.items()])


# ---------- drawing, every figure uses a 480 x 225 area ----------

WIDTH, HEIGHT = 480, 225


def text(c, x, y, s, size=11, font=normal, color=ink, align='left'):
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    {'left': c.drawString, 'right': c.drawRightString, 'center': c.drawCentredString}[align](x, y, s)


def shape(c, points, color, fill=None, close=True):
    path = c.beginPath()
    path.moveTo(*points[0])
    for p in points[1:]:
        path.lineTo(*p)
    if close:
        path.close()
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(1.6)
    if fill:
        c.setFillColor(HexColor(fill))
    c.drawPath(path, fill=1 if fill else 0)


def dots(c, points, color):
    c.setFillColor(HexColor(color))
    for a, b in points:
        c.circle(a, b, 3, fill=1, stroke=0)


def grid_lines(c, ticks, y_of, left, right):
    c.setLineWidth(.65)
    for t in ticks:
        text(c, left-6, y_of(t)-3, str(t), 10, align='right')
        c.setStrokeColor(HexColor('#D3DFE2'))
        c.line(left, y_of(t), right, y_of(t))


def draw_square(c):
    pts = dict(zip('ABCDE', [(0, 0), (4, 0), (4, 4), (0, 4), (1, 2)]))
    shift = {'A': (-13, -11), 'B': (6, -11), 'C': (6, 5), 'D': (-13, 5), 'E': (-14, -4)}
    for j, (order, area) in enumerate([('ABCDE', 14), ('ABECD', 10)]):
        color, fill = [(orange, '#FBE0D2'), (teal, '#CDECE4')][j]
        at = {k: (48+j*240+36*x, 50+36*y) for k, (x, y) in pts.items()}
        shape(c, [at[k] for k in order], color, fill)
        dots(c, at.values(), color)
        for k, (a, b) in at.items():
            dx, dy = (8, -4) if k == 'E' and j == 0 else shift[k]
            text(c, a+dx, b+dy, k, 12, bold)
        text(c, 120+j*240, 10, f'{order}A, area {area}', 11, bold, color, 'center')


convex_example = [(0, 0), (4, 0), (5, 3), (2, 5), (-1, 3)]


def draw_cases(c):
    pts = [(70+30*x, 45+30*y) for x, y in convex_example]
    shape(c, pts, teal, '#CDECE4')
    dots(c, pts, teal)
    text(c, 130, 10, 'Convex position: only one polygon', 11, bold, teal, 'center')
    pts = [(300+30*x, 45+30*y) for x, y in [(0, 0), (4, 4), (4, 0), (0, 4)]]
    shape(c, pts, orange)
    dots(c, pts, orange)
    text(c, 360, 10, 'Edges cross: not allowed', 11, bold, orange, 'center')


def draw_sweep(c):
    base = [(0, 0), (46, 70), (112, 32), (160, 85), (198, 0), (143, -50), (58, -62)]
    for j, caption in enumerate(['Split by the line AB', 'Join the two chains']):
        color = [orange, teal][j]
        pts = [(22+j*240+a, 105+b) for a, b in base]
        if j:
            shape(c, pts, color, '#CDECE4')
        c.setDash(4, 3)
        c.setStrokeColor(HexColor(ink))
        c.line(*pts[0], *pts[4])
        c.setDash()
        dots(c, pts, color)
        for (a, b), s in zip(pts, 'A123B54'):
            text(c, a, b+9 if s not in '54' else b-16, s, 11, bold, align='center')
        text(c, 120+j*240, 10, caption, 11, bold, color, 'center')


def draw_chain(c):
    # Same seven points as test_dp_example.
    ys = [9, 4, 6, 6, 2, 9, 9]
    for j, order in enumerate([[0, 1, 2, 3, 4, 5, 6], [0, 2, 1, 3, 5, 4, 6]]):
        color = [orange, teal][j]
        pts = [(24+j*240+31*i, 34+17*y) for i, y in enumerate(ys)]
        shape(c, [pts[i] for i in order], color, close=False)
        dots(c, pts, color)
        for i, (a, b) in enumerate(pts):
            text(c, a, b-15 if i in (1, 4) else b+9, str(i), 11, bold, align='center')
        text(c, 120+240*j, 10, ['Original chain', 'After the two chosen swaps'][j], 11, bold, color, 'center')


def draw_time(c):
    x = [log(t['n']) for t in large]
    ticks = list(range(floor(min(log(t['lower']) for t in large)),
                       ceil(max(log(t['upper']) for t in large))+2, 2))
    X = lambda v: 60+385*(v-x[0])/(x[-1]-x[0])
    Y = lambda v: 38+155*(v-ticks[0])/(ticks[-1]-ticks[0])
    text(c, 10, 211, 'ln(mean time in ms)', 11, bold)
    text(c, 455, 211, 'measured means with 95% intervals, fitted line', 10, normal, orange, 'right')
    grid_lines(c, ticks, Y, 45, 458)
    c.setStrokeColor(HexColor(orange))
    c.setLineWidth(1.6)
    c.line(X(x[0]), Y(slope*x[0]+intercept), X(x[-1]), Y(slope*x[-1]+intercept))
    for v, t in zip(x, large):
        text(c, X(v), 22, f'{v:.1f}', 10, align='center')
        lo, hi = Y(log(t['lower'])), Y(log(t['upper']))
        dots(c, [(X(v), Y(log(t['mean_ms'])))], teal)
        c.setStrokeColor(HexColor(teal))
        c.setLineWidth(1.2)
        c.line(X(v), lo, X(v), hi)
        for h in (lo, hi):
            c.line(X(v)-6, h, X(v)+6, h)
    text(c, 250, 6, 'ln(n)', 10, align='center')


def draw_gap(c):
    step = 25
    top = ceil(max(mean(v) for g in gaps.values() for v in g.values())/step)*step
    Y = lambda v: 38+150*v/top
    text(c, 10, 211, 'Mean gap to the optimum (%)', 11, bold)
    for j, m in enumerate(methods):
        text(c, 225+j*85, 211, titles[m], 11, bold, colors[m])
    grid_lines(c, range(0, top+1, step), Y, 42, 470)
    for i, n in enumerate(quality_sizes):
        x = 76+i*60.5
        text(c, x, 22, str(n), 10, align='center')
        for j, m in enumerate(methods):
            v = mean(gaps[m][n])
            c.setFillColor(HexColor(colors[m]))
            c.rect(x-27+18*j, Y(0), 16, Y(v)-Y(0), stroke=0, fill=1)
            text(c, x-19+18*j, Y(v)+4, f'{v:.0f}' if v >= 10 or not v else f'{v:.1f}',
                 8, bold, colors[m], 'center')
    text(c, 256, 6, 'Number of points', 10, align='center')


def draw_savings(c):
    top = 50
    Y = lambda v: 38+150*v/top
    text(c, 10, 211, 'Mean area reduction compared to sweep only (%)', 11, bold)
    text(c, 325, 211, 'Local search', 11, bold, teal)
    text(c, 408, 211, 'Chain DP', 11, bold, gold)
    grid_lines(c, range(0, top+1, 10), Y, 42, 470)
    for i, n in enumerate(sizes):
        x, v = 65+i*38.5, mean(savings[n])
        color = teal if n <= LOCAL_LIMIT else gold
        c.setFillColor(HexColor(color))
        c.rect(x-12, Y(0), 24, Y(v)-Y(0), stroke=0, fill=1)
        text(c, x, Y(v)+5, f'{v:.1f}', 9, bold, color, 'center')
        text(c, x, 22, f'{n:,}', 9, align='center')
    text(c, 256, 6, 'Number of points', 10, align='center')


def draw_worst(c):
    for j, (key, caption) in enumerate([('exact', 'Optimal'), ('improved', 'Local search')]):
        color, fill = [(teal, '#CDECE4'), (orange, '#FBE0D2')][j]
        pts = [(20+j*240+a*.002, 26+b*.0019) for a, b in worst_case[key]]
        shape(c, pts, color, fill)
        dots(c, pts, color)
        text(c, 120+j*240, 6, f'{caption}, area {format_area(worst[key])}', 11, bold, color, 'center')


drawings = dict(square=draw_square, cases=draw_cases, sweep=draw_sweep, chain=draw_chain,
                time=draw_time, gap=draw_gap, savings=draw_savings, worst=draw_worst)


def draw(c, kind, x, y, scale=1):
    c.saveState()
    c.translate(x, y)
    c.scale(scale, scale)
    drawings[kind](c)
    c.restoreState()
