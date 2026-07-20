import os
from pathlib import Path

from support import build_app

database_path = Path(os.environ.get("PORT_AGENT_APP_DB", "app.db"))
app = build_app(database_path)
