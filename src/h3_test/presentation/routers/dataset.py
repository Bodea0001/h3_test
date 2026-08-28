from typing import Annotated

from fastapi import APIRouter, Query, Response

from presentation.dependencies import DatasetServiceDependency
from presentation.schemas.dataset import HexQuery, AvgQuery, BboxQuery

router = APIRouter(tags=["dataset"])


@router.get("/hex", response_model=list[tuple[str, int, int]])
async def hex(
    filters: Annotated[HexQuery, Query()],
    dataset_service: DatasetServiceDependency,
):
    result = dataset_service.hex(filters.hex)
    return result


@router.get("/avg", response_model=list[tuple[str, int, int]])
async def avg(
    filters: Annotated[AvgQuery, Query()],
    dataset_service: DatasetServiceDependency,
):
    result = dataset_service.avg(filters.resolution)
    return result


@router.get("/bbox", response_model=list[tuple[str, int, int]])
async def bbox(
    filters: Annotated[BboxQuery, Query()],
    dataset_service: DatasetServiceDependency,
):
    result = dataset_service.bbox(filters.border)
    return result


@router.get("/bbox_kml", response_model=list[tuple[str, int, int]])
async def bbox_kml(
    filters: Annotated[BboxQuery, Query()],
    dataset_service: DatasetServiceDependency,
):
    result = dataset_service.bbox_kml(filters.border)
    return Response(
        content=result,
        media_type="application/vnd.google-earth.kml+xml",
        headers={"Content-Disposition": 'attachment; filename="bbox.kml"'},
    )
