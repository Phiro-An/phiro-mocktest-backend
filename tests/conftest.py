from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def app(tmp_path: Path) -> FastAPI:
    return create_app(Settings(asset_dir=tmp_path / "assets"))


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)
