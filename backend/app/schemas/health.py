"""健康检查响应模型。"""

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """健康检查响应。"""

    model_config = ConfigDict(frozen=True)

    status: str
    version: str
