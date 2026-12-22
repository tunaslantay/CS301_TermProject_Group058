# Reproducing Group 058

From Source_Codes, use Python 3.11 or newer. The recorded experiments ran on 3.14.11. Only the PDF builder requires ReportLab (tested with 4.4.10).

```sh
python3 polygon.py 5 --seed 58509 --exact
python3 -m unittest discover -s tests -v
python3 measure.py
python3 publish.py
```

The demo prints area followed by cyclic order. Omit --exact for large inputs. For custom integer pairs import heuristic or brute_force from polygon. Both return (cycle, area) with exact fractional area and implicit closure.

The final two commands overwrite data and PDFs. Run them in a copy to preserve the submitted measurements. Timings vary. If the precision check fails, collect a larger fixed sample and update the Student critical value and trial count in measure.py and publish.py. Review the interpretation after changing data. Edit names in publish.py before rebuilding.
