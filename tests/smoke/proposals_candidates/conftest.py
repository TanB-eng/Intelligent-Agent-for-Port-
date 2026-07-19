import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
for value in (
    ROOT / "server",
    ROOT / "tests" / "unit" / "proposals_candidates",
    ROOT / "tests" / "integration" / "proposals_candidates",
):
    if str(value) not in sys.path:
        sys.path.insert(0, str(value))
