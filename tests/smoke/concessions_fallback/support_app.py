import os
from pathlib import Path

from concessions_support import build_app


app = build_app(Path(os.environ["PORT_AGENT_APP_DB"]))
