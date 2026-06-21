"""用户画像 API。"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.database import SessionDep

router = APIRouter(prefix="/profile", tags=["用户画像"])


class UserProfileResponse(BaseModel):
    """用户画像响应。"""
    workspace_id: str
    total_sessions: int
    total_memories: int
    agents_used: list[str]
    dimensions: dict[str, dict]
    summary: str


class GlobalContextRequest(BaseModel):
    """全局上下文请求。"""
    workspace_id: str
    agent_type: str
    token_budget: int = 3000


class GlobalContextResponse(BaseModel):
    """全局上下文响应。"""
    context: str
    token_count: int


@router.get("/{workspace_id}", response_model=UserProfileResponse)
async def get_user_profile(
    workspace_id: str,
    session: SessionDep,
) -> UserProfileResponse:
    """获取用户画像。"""
    from app.services.user_profile import user_profile_service

    profile = await user_profile_service.extract_user_profile(
        session, workspace_id
    )

    return UserProfileResponse(**profile)


@router.post("/context", response_model=GlobalContextResponse)
async def get_global_context(
    request: GlobalContextRequest,
    session: SessionDep,
) -> GlobalContextResponse:
    """获取全局上下文。"""
    from app.services.user_profile import user_profile_service

    context = await user_profile_service.get_global_context(
        session,
        request.workspace_id,
        request.agent_type,
        request.token_budget,
    )

    # 简单估算 token 数
    token_count = len(context) * 2

    return GlobalContextResponse(
        context=context,
        token_count=token_count,
    )


@router.post("/inject")
async def inject_profile_context(
    request: dict,
    session: SessionDep,
) -> dict:
    """注入用户画像上下文到消息。"""
    from app.services.user_profile import user_profile_service

    workspace_id = request.get("workspace_id", "")
    agent_type = request.get("agent_type", "")
    user_message = request.get("user_message", "")

    if not workspace_id or not agent_type or not user_message:
        raise HTTPException(status_code=400, detail="缺少必要参数")

    injected = await user_profile_service.inject_profile_context(
        session,
        workspace_id,
        agent_type,
        user_message,
    )

    return {
        "original": user_message,
        "injected": injected,
        "token_count": len(injected) * 2,
    }


@router.get("/{workspace_id}/summary")
async def get_profile_summary(
    workspace_id: str,
    session: SessionDep,
) -> dict:
    """获取用户画像摘要。"""
    from app.services.user_profile import user_profile_service

    profile = await user_profile_service.extract_user_profile(
        session, workspace_id
    )

    return {
        "summary": profile.get("summary", ""),
        "total_sessions": profile.get("total_sessions", 0),
        "total_memories": profile.get("total_memories", 0),
        "agents_used": profile.get("agents_used", []),
        "top_dimensions": list(profile.get("dimensions", {}).keys())[:5],
    }
