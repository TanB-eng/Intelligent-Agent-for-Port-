import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
for value in (
    ROOT / "server",
    ROOT / "tests" / "smoke" / "concessions_fallback",
    ROOT / "tests" / "unit" / "proposals_candidates",
):
    if str(value) not in sys.path:
        sys.path.insert(0, str(value))
