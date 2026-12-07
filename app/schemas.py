"""Pydantic request/response models."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"status": "ok", "assets_loaded": 10000}}
    )

    status: str
    assets_loaded: int


AssetStatus = Literal["draft", "review", "approved", "archived"]

ASSET_EXAMPLE = {
    "id": "ast_00042",
    "name": "Bauhaus poster 0042",
    "project": "Sunrise Tower",
    "status": "approved",
    "created_at": "2026-03-14T08:21:00Z",
    "width": 200,
    "height": 200,
    "url": "/img/assets/ast_00042.png",
}


class AssetOut(BaseModel):
    model_config = ConfigDict(json_schema_extra={"example": ASSET_EXAMPLE})

    id: str
    name: str
    project: str
    status: AssetStatus
    created_at: datetime
    width: int
    height: int
    url: str


class AssetPage(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"items": [ASSET_EXAMPLE], "next_cursor": "NTAuM2E1ZjE...", "total": 10000}
        }
    )

    items: list[AssetOut]
    next_cursor: str | None
    total: int
