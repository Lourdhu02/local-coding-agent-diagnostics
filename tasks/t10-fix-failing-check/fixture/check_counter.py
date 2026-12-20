import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from counter import count_up_to, total_up_to

result = count_up_to(3)
if result != [1, 2, 3]:
    print(f"FAIL: count_up_to(3) returned {result}, expected [1, 2, 3]", file=sys.stderr)
    sys.exit(1)
if total_up_to(4) != 10:
    print(f"FAIL: total_up_to(4) returned {total_up_to(4)}, expected 10", file=sys.stderr)
    sys.exit(1)
print("OK")
