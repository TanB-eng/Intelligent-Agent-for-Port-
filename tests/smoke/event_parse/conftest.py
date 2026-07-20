import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SERVER_ROOT = ROOT / "server"
for value in (SERVER_ROOT, Path(__file__).parent):
    if str(value) not in sys.path:
        sys.path.insert(0, str(value))
