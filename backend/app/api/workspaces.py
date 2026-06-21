"""工作空间管理 API。"""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.core.database import SessionDep
from app.models import Workspace

router = APIRouter(prefix="/workspaces", tags=["工作空间管理"])


class WorkspaceResponse(BaseModel):
    """工作空间响应。"""
    id: str
    name: str
    root_path: str
    description: str
    created_at: datetime
    updated_at: datetime


class WorkspaceCreate(BaseModel):
    """创建工作空间请求。"""
    name: str
    root_path: str
    description: str = ""


class WorkspaceUpdate(BaseModel):
    """更新工作空间请求。"""
    name: str | None = None
    description: str | None = None


@router.get("")
async def list_workspaces(session: SessionDep) -> list[WorkspaceResponse]:
    """列出所有工作空间。"""
    result = await session.execute(select(Workspace).order_by(Workspace.created_at.desc()))
    workspaces = result.scalars().all()
    return [
        WorkspaceResponse(
            id=ws.id,
            name=ws.name,
            root_path=ws.root_path,
            description=ws.description,
            created_at=ws.created_at,
            updated_at=ws.updated_at,
        )
        for ws in workspaces
    ]


@router.post("", status_code=201)
async def create_workspace(
    workspace: WorkspaceCreate, session: SessionDep
) -> WorkspaceResponse:
    """创建工作空间。"""
    now = datetime.now(UTC)
    new_workspace = Workspace(
        id=str(uuid.uuid4()),
        name=workspace.name,
        root_path=workspace.root_path,
        description=workspace.description,
        created_at=now,
        updated_at=now,
    )
    session.add(new_workspace)
    await session.commit()
    await session.refresh(new_workspace)

    return WorkspaceResponse(
        id=new_workspace.id,
        name=new_workspace.name,
        root_path=new_workspace.root_path,
        description=new_workspace.description,
        created_at=new_workspace.created_at,
        updated_at=new_workspace.updated_at,
    )


@router.get("/{workspace_id}")
async def get_workspace(workspace_id: str, session: SessionDep) -> WorkspaceResponse:
    """获取工作空间详情。"""
    result = await session.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    workspace = result.scalar_one_or_none()
    if not workspace:
        raise HTTPException(status_code=404, detail="工作空间不存在")

    return WorkspaceResponse(
        id=workspace.id,
        name=workspace.name,
        root_path=workspace.root_path,
        description=workspace.description,
        created_at=workspace.created_at,
        updated_at=workspace.updated_at,
    )


@router.patch("/{workspace_id}")
async def update_workspace(
    workspace_id: str, update: WorkspaceUpdate, session: SessionDep
) -> WorkspaceResponse:
    """更新工作空间。"""
    result = await session.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    workspace = result.scalar_one_or_none()
    if not workspace:
        raise HTTPException(status_code=404, detail="工作空间不存在")

    if update.name is not None:
        workspace.name = update.name
    if update.description is not None:
        workspace.description = update.description
    workspace.updated_at = datetime.now(UTC)

    await session.commit()
    await session.refresh(workspace)

    return WorkspaceResponse(
        id=workspace.id,
        name=workspace.name,
        root_path=workspace.root_path,
        description=workspace.description,
        created_at=workspace.created_at,
        updated_at=workspace.updated_at,
    )


@router.delete("/{workspace_id}", status_code=204)
async def delete_workspace(workspace_id: str, session: SessionDep) -> None:
    """删除工作空间。"""
    result = await session.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    workspace = result.scalar_one_or_none()
    if not workspace:
        raise HTTPException(status_code=404, detail="工作空间不存在")

    await session.delete(workspace)
    await session.commit()
