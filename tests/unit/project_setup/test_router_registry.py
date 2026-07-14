from types import SimpleNamespace

import pytest
from fastapi import APIRouter, FastAPI

from app.core.router_registry import (
    RouterDescriptor,
    load_router_descriptors,
    register_router_descriptors,
)


def descriptor(module_id: str, path: str = "/items") -> RouterDescriptor:
    router = APIRouter()

    @router.get(path)
    def endpoint() -> dict[str, bool]:
        return {"ok": True}

    return RouterDescriptor(module_id=module_id, router=router, prefix="/api/v1")


def test_descriptors_load_in_normalized_import_path_order() -> None:
    modules = {
        "app.modules.zeta.router": SimpleNamespace(
            ROUTER_DESCRIPTOR=descriptor("module-zeta")
        ),
        "app.modules.alpha.router": SimpleNamespace(
            ROUTER_DESCRIPTOR=descriptor("module-alpha")
        ),
    }

    loaded = load_router_descriptors(
        ["app.modules.zeta.router", "app.modules.alpha.router"],
        importer=modules.__getitem__,
    )

    assert [item.module_id for item in loaded] == ["module-alpha", "module-zeta"]


def test_duplicate_module_id_fails_with_both_import_paths() -> None:
    modules = {
        "app.modules.alpha.router": SimpleNamespace(
            ROUTER_DESCRIPTOR=descriptor("module-shared")
        ),
        "app.modules.beta.router": SimpleNamespace(
            ROUTER_DESCRIPTOR=descriptor("module-shared")
        ),
    }

    with pytest.raises(ValueError) as error:
        load_router_descriptors(modules, importer=modules.__getitem__)

    message = str(error.value)
    assert "app.modules.alpha.router" in message
    assert "app.modules.beta.router" in message


def test_duplicate_method_path_fails_against_core_route() -> None:
    app = FastAPI()

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    conflicting = descriptor("module-conflict", "/health")

    with pytest.raises(ValueError) as error:
        register_router_descriptors(app, [conflicting])

    message = str(error.value)
    assert "GET /api/v1/health" in message
    assert "module-conflict" in message
    assert "core" in message
