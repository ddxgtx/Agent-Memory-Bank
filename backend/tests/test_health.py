"""健康检查接口测试。"""

from httpx import AsyncClient


async def test_health_returns_ok(client: AsyncClient) -> None:
    """测试 /health 返回 200 和正确结构。"""
    response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["version"] == "0.1.0"
