import importlib
import pkgutil
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from types import ModuleType
from typing import Any

from fastapi import APIRouter, FastAPI


ENTITY_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


@dataclass(frozen=True)
class RouterDescriptor:
    module_id: str
    router: APIRouter
    prefix: str

    def __post_init__(self) -> None:
        if ENTITY_ID_PATTERN.fullmatch(self.module_id) is None:
            raise ValueError(f"invalid module_id: {self.module_id!r}")
        if not isinstance(self.router, APIRouter):
            raise TypeError("router must be a FastAPI APIRouter")
        if not self.prefix.startswith("/api/v1") or self.prefix.endswith("/"):
            raise ValueError("prefix must start with /api/v1 and not end with /")


def load_router_descriptors(
    import_paths: Iterable[str],
    *,
    importer: Callable[[str], Any] = importlib.import_module,
) -> list[RouterDescriptor]:
    loaded: list[RouterDescriptor] = []
    sources: dict[str, str] = {}

    for import_path in sorted(import_paths, key=_normalized_import_path):
        module = importer(import_path)
        try:
            descriptor = module.ROUTER_DESCRIPTOR
        except AttributeError as error:
            raise ValueError(f"{import_path} does not export ROUTER_DESCRIPTOR") from error
        if not isinstance(descriptor, RouterDescriptor):
            raise TypeError(f"{import_path}.ROUTER_DESCRIPTOR must be RouterDescriptor")
        if descriptor.module_id in sources:
            raise ValueError(
                f"duplicate module_id {descriptor.module_id!r}: "
                f"{sources[descriptor.module_id]} and {import_path}"
            )
        sources[descriptor.module_id] = import_path
        loaded.append(descriptor)

    return loaded


def discover_router_descriptors(
    package_name: str = "app.modules",
) -> list[RouterDescriptor]:
    package = importlib.import_module(package_name)
    if not isinstance(package, ModuleType) or not hasattr(package, "__path__"):
        raise TypeError(f"{package_name} must be a package")

    import_paths = [
        f"{item.name}.router"
        for item in pkgutil.iter_modules(package.__path__, f"{package_name}.")
        if item.ispkg and not item.name.rsplit(".", 1)[-1].startswith("_")
    ]
    return load_router_descriptors(import_paths)


def register_router_descriptors(
    application: FastAPI,
    descriptors: Iterable[RouterDescriptor],
) -> None:
    occupied: dict[tuple[str, str], str] = {}
    for route in application.routes:
        for method in getattr(route, "methods", set()):
            occupied[(method.upper(), route.path)] = "core"

    for descriptor in descriptors:
        for route in descriptor.router.routes:
            absolute_path = f"{descriptor.prefix}{route.path}"
            for method in getattr(route, "methods", set()):
                key = (method.upper(), absolute_path)
                if key in occupied:
                    method_path = f"{key[0]} {key[1]}"
                    raise ValueError(
                        f"duplicate route {method_path}: "
                        f"{occupied[key]} and {descriptor.module_id}"
                    )
                occupied[key] = descriptor.module_id
        application.include_router(descriptor.router, prefix=descriptor.prefix)


def _normalized_import_path(import_path: str) -> str:
    return import_path.replace("\\", "/").casefold()
