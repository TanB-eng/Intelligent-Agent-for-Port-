from fastapi import APIRouter

from app.core.router_registry import RouterDescriptor
from app.modules.run_api_frontend.router import get_default_run_service

from .runtime import build_default_runtime


_run_service = get_default_run_service()
_runtime = build_default_runtime(_run_service.persistence, _run_service.events)
_run_service.register_strategy_executor(
    "multi_agent",
    _runtime,
    _runtime,
    priority=6,
    owner_module="module-06-concessions-fallback",
)

ROUTER_DESCRIPTOR = RouterDescriptor(
    module_id="concessions-fallback",
    router=APIRouter(),
    prefix="/api/v1",
)
