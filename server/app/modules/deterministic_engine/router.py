from fastapi import APIRouter

from app.core.router_registry import RouterDescriptor


ROUTER_DESCRIPTOR = RouterDescriptor(
    module_id="deterministic-engine",
    router=APIRouter(),
    prefix="/api/v1/deterministic-engine",
)
