import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import geometry

problems = []
if not math.isclose(geometry.disc_area(2.0), math.pi * 4.0):
    problems.append("disc_area(2.0) is wrong")
if geometry.describe(1.0) != "area=3.14 circumference=6.28":
    problems.append("describe(1.0) is wrong")
if geometry.summary([1.0, 2.0]) != [3.14, 12.57]:
    problems.append("summary([1.0, 2.0]) is wrong")
if geometry.rectangle_perimeter(2, 3) != 10:
    problems.append("rectangle_perimeter(2, 3) is wrong")

if problems:
    print("FAIL: " + "; ".join(problems), file=sys.stderr)
    sys.exit(1)
print("OK")
