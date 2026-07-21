from fastapi import APIRouter

from app.core.router_registry import RouterDescriptor


router = APIRouter()
ROUTER_DESCRIPTOR = RouterDescriptor(
    module_id="module-08-reliability",
    router=router,
    prefix="/api/v1",
)
