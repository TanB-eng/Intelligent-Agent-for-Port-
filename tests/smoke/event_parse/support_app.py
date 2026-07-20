from fastapi import HTTPException

from app.core.config import Settings
from app.main import create_app
from app.modules.event_parse.router import get_event_parse_service

from support import FakeEventParseClient, create_parse_service


client = FakeEventParseClient()
service = create_parse_service(client)
app = create_app(Settings(llm_api_key=None, _env_file=None))
app.dependency_overrides[get_event_parse_service] = lambda: service


@app.post("/test/event-parse-mode/{mode}")
async def set_event_parse_mode(mode: str):
    if mode not in {"success", "unavailable"}:
        raise HTTPException(status_code=422, detail="unknown event parse mode")
    client.mode = mode
    return {"mode": mode}
