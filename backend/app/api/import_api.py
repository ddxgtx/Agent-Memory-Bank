"""导入管理 API。"""

import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select

from app.core.database import SessionDep
from app.importers.json_importer import JsonImporter
from app.importers.jsonl_importer import JsonlImporter
from app.importers.markdown_importer import MarkdownImporter
from app.models import AgentSession, Workspace

router = APIRouter(prefix="/import", tags=["导入管理"])

# 导入器实例
_importers = {
    "json": JsonImporter(),
    "jsonl": JsonlImporter(),
    "markdown": MarkdownImporter(),
}


class ImportResponse(BaseModel):
    """导入响应。"""
    success: bool
    session_id: str
    total_records: int
    imported_events: int
    skipped_records: int
    errors: list[str]


@router.post("/file", response_model=ImportResponse)
async def import_file(
    session: SessionDep,
    file: UploadFile = File(...),
    workspace_id: str = Form(...),
    agent_type: str = Form(default="auto"),
) -> ImportResponse:
    """导入单个文件。"""
    # 验证工作空间存在
    ws_result = await session.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    if not ws_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="工作空间不存在")

    # 保存上传的文件到临时目录
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename or "").suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # 自动检测格式
        importer = None
        if agent_type == "auto":
            for imp in _importers.values():
                if imp.detect_format(tmp_path):
                    importer = imp
                    break
        else:
            importer = _importers.get(agent_type)

        if not importer:
            raise HTTPException(status_code=400, detail="无法识别文件格式")

        # 执行导入
        result = await importer.import_file(tmp_path, workspace_id)

        # 保存事件到数据库
        if result.imported_events > 0:
            # 创建会话记录
            new_session = AgentSession(
                id=result.session_id or str(uuid.uuid4()),
                workspace_id=workspace_id,
                agent_type=importer.agent_type,
                external_session_id=file.filename or "",
                started_at=datetime.now(UTC),
                status="completed",
                event_count=result.imported_events,
                summary=f"从 {file.filename} 导入的会话",
            )
            session.add(new_session)
            await session.commit()

        return ImportResponse(
            success=result.imported_events > 0,
            session_id=result.session_id,
            total_records=result.total_records,
            imported_events=result.imported_events,
            skipped_records=result.skipped_records,
            errors=result.errors,
        )
    finally:
        # 清理临时文件
        Path(tmp_path).unlink(missing_ok=True)


@router.post("/directory", response_model=ImportResponse)
async def import_directory(
    session: SessionDep,
    directory_path: str = Form(...),
    workspace_id: str = Form(...),
    format_type: str = Form(default="auto"),
) -> ImportResponse:
    """导入目录中的所有文件。"""
    # 验证工作空间存在
    ws_result = await session.execute(
        select(Workspace).where(Workspace.id == workspace_id)
    )
    if not ws_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="工作空间不存在")

    # 验证目录存在
    path = Path(directory_path)
    if not path.is_dir():
        raise HTTPException(status_code=400, detail="目录不存在")

    # 选择导入器
    importer = _importers.get(format_type)
    if not importer:
        # 自动检测：尝试所有导入器
        total_imported = 0
        total_errors = []
        session_id = ""

        for imp in _importers.values():
            result = await imp.import_directory(directory_path, workspace_id)
            total_imported += result.imported_events
            total_errors.extend(result.errors)
            if result.session_id:
                session_id = result.session_id

        return ImportResponse(
            success=total_imported > 0,
            session_id=session_id,
            total_records=total_imported,
            imported_events=total_imported,
            skipped_records=0,
            errors=total_errors,
        )

    # 使用指定导入器
    result = await importer.import_directory(directory_path, workspace_id)

    return ImportResponse(
        success=result.imported_events > 0,
        session_id=result.session_id,
        total_records=result.total_records,
        imported_events=result.imported_events,
        skipped_records=result.skipped_records,
        errors=result.errors,
    )


@router.get("/formats", response_model=list[str])
async def get_supported_formats() -> list[str]:
    """获取支持的导入格式。"""
    return list(_importers.keys())
