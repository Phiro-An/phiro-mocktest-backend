from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import FileResponse

from app.data import Library
from app.deps import get_library
from app.errors import ApiError, ErrorResponse

router = APIRouter(prefix="/img", tags=["images"])

IMMUTABLE = "public, max-age=31536000, immutable"


def image_response(request: Request, path: Path) -> Response:
    stat = path.stat()
    etag = f'"{stat.st_size:x}-{stat.st_mtime_ns:x}"'
    headers = {"Cache-Control": IMMUTABLE, "ETag": etag}
    sent = {
        tag.strip().removeprefix("W/")
        for tag in request.headers.get("if-none-match", "").split(",")
    }
    if etag in sent:
        return Response(status_code=304, headers=headers)
    return FileResponse(path, media_type="image/png", headers=headers)


@router.get(
    "/assets/{asset_id}.png",
    response_class=FileResponse,
    summary="Asset image",
    description=(
        "The asset's PNG. Each asset has its own URL. Cached for a year (`immutable`) with an "
        "`ETag`. No delay and no rate limit."
    ),
    responses={
        200: {"content": {"image/png": {}}, "description": "PNG image"},
        404: {"model": ErrorResponse, "description": "Unknown asset id"},
    },
)
async def asset_image(
    asset_id: str, request: Request, library: Annotated[Library, Depends(get_library)]
) -> Response:
    asset = library.assets_by_id.get(asset_id)
    if asset is None:
        raise ApiError(404, "not_found", f"Asset {asset_id} not found.")
    return image_response(request, library.asset_dir / asset.source_file)
