"""Shared dependencies: the app's settings and library (set by create_app / startup)."""

from fastapi import Request

from app.config import Settings
from app.data import Library


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_library(request: Request) -> Library:
    return request.app.state.library


def public_url(settings: Settings, path: str) -> str:
    return settings.public_base_url.rstrip("/") + path if settings.public_base_url else path
