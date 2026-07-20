import os
from pathlib import Path

from support import build_app


app = build_app(Path(os.environ["PORT_AGENT_APP_DB"]))
