"""Pydantic request/response models."""

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"status": "ok", "assets_loaded": 10000}}
    )

    status: str
    assets_loaded: int
