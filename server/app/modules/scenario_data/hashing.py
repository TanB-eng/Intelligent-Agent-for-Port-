import hashlib
import json
import unicodedata
from typing import Any

from .errors import ScenarioDataError


def _normalize_json(value: Any, path: str = "$") -> Any:
    if value is None or isinstance(value, bool) or isinstance(value, int):
        return value
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, (list, tuple)):
        return [
            _normalize_json(item, f"{path}[{index}]")
            for index, item in enumerate(value)
        ]
    if isinstance(value, dict):
        normalized: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise _validation_error(path, "object keys must be strings")
            normalized_key = unicodedata.normalize("NFC", key)
            if normalized_key in normalized:
                raise _validation_error(path, "object keys collide after NFC")
            normalized[normalized_key] = _normalize_json(
                item, f"{path}.{normalized_key}"
            )
        return {key: normalized[key] for key in sorted(normalized)}
    raise _validation_error(path, f"unsupported value type: {type(value).__name__}")


def _validation_error(path: str, reason: str) -> ScenarioDataError:
    return ScenarioDataError(
        "VALIDATION_ERROR",
        "规范化 JSON 校验失败",
        {"path": path, "reason": reason},
    )


def canonical_json_bytes(value: Any) -> bytes:
    normalized = _normalize_json(value)
    return json.dumps(
        normalized,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def canonical_json_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()
