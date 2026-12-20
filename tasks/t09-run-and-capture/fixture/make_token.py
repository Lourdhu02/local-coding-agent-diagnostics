import hashlib
from pathlib import Path

data = Path(__file__).resolve().with_name("data.txt").read_bytes()
print(hashlib.sha256(data).hexdigest()[:12])
