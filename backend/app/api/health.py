"""健康检查 API 路由。"""

from fastapi import APIRouter

from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """健康检查接口。"""
    return HealthResponse(status="ok", version="0.1.0")


@router.get("/api/health", response_model=HealthResponse)
async def health_check_api() -> HealthResponse:
    """健康检查接口 (API 路径)。"""
    return HealthResponse(status="ok", version="0.1.0")
