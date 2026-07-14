from pathlib import Path

import pytest

from app.core.config import Settings
from app.main import create_app
from test_app import get


def settings(web_dist_dir: Path, *, serve_static: bool) -> Settings:
    return Settings(
        serve_static=serve_static,
        web_dist_dir=web_dist_dir,
        _env_file=None,
    )


def test_disabled_static_hosting_does_not_require_build(tmp_path: Path) -> None:
    app = create_app(settings(tmp_path / "missing", serve_static=False))

    response = get(app, "/api/v1/health")

    assert response.status_code == 200


def test_enabled_static_hosting_requires_index(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="index.html"):
        create_app(settings(tmp_path / "missing", serve_static=True))


def test_enabled_static_hosting_serves_assets_and_spa_fallback(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text("<main>frontend shell</main>", encoding="utf-8")
    (assets / "app.js").write_text("console.log('shell')", encoding="utf-8")
    app = create_app(settings(dist, serve_static=True))

    asset_response = get(app, "/assets/app.js")
    spa_response = get(app, "/scenarios")
    health_response = get(app, "/api/v1/health")

    assert asset_response.status_code == 200
    assert asset_response.text == "console.log('shell')"
    assert spa_response.status_code == 200
    assert "frontend shell" in spa_response.text
    assert health_response.json() == {
        "status": "ok",
        "api_version": "v1",
        "engine_version": None,
    }
