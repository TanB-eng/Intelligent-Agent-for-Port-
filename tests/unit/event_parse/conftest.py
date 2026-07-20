import sys
from pathlib import Path

import pytest


SERVER_ROOT = Path(__file__).resolve().parents[3] / "server"
if str(SERVER_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVER_ROOT))


@pytest.fixture
def scenario_directory() -> Path:
    return SERVER_ROOT / "data" / "scenarios"
