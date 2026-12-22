"""Run from Source_Codes. Track application modules, excluding the PDF builder."""
import io
import os
import sys
import unittest
from pathlib import Path

import coverage

run = sys.argv[1]
if not run.isidentifier():
    raise ValueError(run)
os.environ['CS301_RUN'] = run
folder = Path('../Experiment_Results') / run
meter = coverage.Coverage(branch=True, data_file=None, config_file=False,
                          include=['polygon.py', 'measure.py', 'config.py'])
log = io.StringIO()
with meter.collect():
    suite = unittest.defaultTestLoader.discover('tests')
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
print(log.getvalue())
if not result.wasSuccessful():
    raise SystemExit(1)
(folder/'tests.txt').write_text(log.getvalue())
meter.json_report(outfile=str(folder/'coverage.json'), pretty_print=True)
with (folder/'coverage.txt').open('w') as report:
    meter.report(show_missing=True, file=report)
print((folder/'coverage.txt').read_text())
