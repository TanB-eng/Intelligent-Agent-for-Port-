import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
for value in (ROOT / "server", ROOT / "tests/unit/evaluation"):
    if str(value) not in sys.path:
        sys.path.insert(0, str(value))
