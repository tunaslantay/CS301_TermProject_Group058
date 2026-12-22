"""Shared design for Group 058. Replications use the same paired instances."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'Experiment_Results'
RUN = 'evaluation'
LOCAL_LIMIT = 24
MAX_LENGTH = 7
ROUND_FACTOR = 2
SIZES = (10, 16, 17, LOCAL_LIMIT, LOCAL_LIMIT+1, 100, 300, 1000, 3000, 10000, 30000)
QUALITY_SIZES = tuple(range(4, 11))
TRIALS = 30
SHAPES = ('clustered', 'thin', 'convex', 'grid')
SHAPE_TRIALS = 10
SHAPE_SIZE = 8
WARMUPS = 4
ORDER_SEED = 58058
BATCH = 4
CRITICAL = {80: 2.094, 160: 2.023}
PRECISION = .10


def seed_for(group, n, trial):
    """Disjoint 32-bit fields for study, size, replicate."""
    groups = ('warmup', 'timing', 'quality', *SHAPES)
    if not (0 <= n < 2**32 and 0 <= trial < 2**32):
        raise ValueError('Seed field outside range')
    return ((groups.index(group)+1) << 64) | (n << 32) | trial

# Two-sided 95% t critical values, keyed by raw sample count (df = N-1).
DIRECT_T = {80: 1.99045021, 160: 1.97499621}
