from app.core.router_registry import RouterDescriptor
from app.modules.deterministic_engine.router import ROUTER_DESCRIPTOR


def test_router_descriptor_is_empty_and_discovery_compatible() -> None:
    assert isinstance(ROUTER_DESCRIPTOR, RouterDescriptor)
    assert ROUTER_DESCRIPTOR.module_id == "deterministic-engine"
    assert ROUTER_DESCRIPTOR.prefix == "/api/v1/deterministic-engine"
    assert ROUTER_DESCRIPTOR.router.routes == []
