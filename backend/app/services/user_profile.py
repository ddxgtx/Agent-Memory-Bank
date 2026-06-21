"""用户画像服务。

汇总所有平台的用户画像和全局记忆。
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AgentSession, MemoryItem


class UserProfileService:
    """用户画像服务。"""

    # 用户画像维度
    PROFILE_DIMENSIONS = {
        "coding_style": "编码风格",
        "preferences": "偏好设置",
        "expertise": "专业领域",
        "workflow": "工作流程",
        "tools": "工具使用",
        "conventions": "编码规范",
        "communication": "沟通风格",
    }

    async def extract_user_profile(
        self,
        session: AsyncSession,
        workspace_id: str,
    ) -> dict[str, Any]:
        """提取用户画像。"""
        # 获取所有会话
        sessions_result = await session.execute(
            select(AgentSession).where(
                AgentSession.workspace_id == workspace_id,
            )
        )
        sessions = sessions_result.scalars().all()

        # 获取所有记忆
        memories_result = await session.execute(
            select(MemoryItem).where(
                MemoryItem.workspace_id == workspace_id,
                MemoryItem.status == "active",
            )
        )
        memories = memories_result.scalars().all()

        # 分析用户画像
        profile = {
            "workspace_id": workspace_id,
            "total_sessions": len(sessions),
            "total_memories": len(memories),
            "agents_used": list({s.agent_type for s in sessions}),
            "dimensions": {},
        }

        # 按维度分析
        for dim_key, dim_label in self.PROFILE_DIMENSIONS.items():
            dim_memories = [
                m for m in memories
                if self._matches_dimension(m.memory_type, m.content, dim_key)
            ]
            if dim_memories:
                profile["dimensions"][dim_key] = {
                    "label": dim_label,
                    "count": len(dim_memories),
                    "items": [
                        {
                            "subject": m.subject,
                            "content": m.content[:200],
                            "confidence": m.confidence,
                        }
                        for m in dim_memories[:5]
                    ],
                }

        # 生成用户画像摘要
        profile["summary"] = self._generate_profile_summary(profile)

        return profile

    async def get_global_context(
        self,
        session: AsyncSession,
        workspace_id: str,
        agent_type: str,
        token_budget: int = 3000,
    ) -> str:
        """获取全局上下文（包含用户画像）。"""
        # 获取用户画像
        profile = await self.extract_user_profile(session, workspace_id)

        # 获取相关记忆
        memories_result = await session.execute(
            select(MemoryItem).where(
                MemoryItem.workspace_id == workspace_id,
                MemoryItem.status == "active",
            ).order_by(
                MemoryItem.importance.desc(),
            ).limit(20)
        )
        memories = memories_result.scalars().all()

        # 构建上下文
        context_parts = [
            "=== 用户画像与项目记忆 ===",
            "",
            f"目标 Agent: {agent_type}",
            "",
        ]

        # 用户画像摘要
        if profile.get("summary"):
            context_parts.extend([
                "## 用户画像",
                profile["summary"],
                "",
            ])

        # 编码风格
        if "coding_style" in profile.get("dimensions", {}):
            coding = profile["dimensions"]["coding_style"]
            context_parts.extend([
                "## 编码风格",
                *[f"- {item['subject']}" for item in coding["items"][:3]],
                "",
            ])

        # 偏好设置
        if "preferences" in profile.get("dimensions", {}):
            prefs = profile["dimensions"]["preferences"]
            context_parts.extend([
                "## 偏好设置",
                *[f"- {item['subject']}" for item in prefs["items"][:3]],
                "",
            ])

        # 项目约束
        constraints = [m for m in memories if m.memory_type == "environment_constraint"]
        if constraints:
            context_parts.extend([
                "## 项目约束",
                *[f"- {m.subject}" for m in constraints[:3]],
                "",
            ])

        # 架构决策
        decisions = [m for m in memories if m.memory_type == "architecture_decision"]
        if decisions:
            context_parts.extend([
                "## 架构决策",
                *[f"- {m.subject}" for m in decisions[:3]],
                "",
            ])

        # 问题解决经验
        solutions = [m for m in memories if m.memory_type == "bug_solution"]
        if solutions:
            context_parts.extend([
                "## 问题解决经验",
                *[f"- {m.subject}" for m in solutions[:3]],
                "",
            ])

        context_parts.extend([
            "========================",
            "",
            f"（来自 {len(profile.get('agents_used', []))} 个 Agent 的全局记忆）",
        ])

        return "\n".join(context_parts)

    def _matches_dimension(self, memory_type: str, content: str, dimension: str) -> bool:
        """判断记忆是否匹配画像维度。"""
        content_lower = content.lower()

        if dimension == "coding_style":
            return memory_type == "coding_convention" or any(
                kw in content_lower
                for kw in ["风格", "style", "格式", "format", "缩进", "indent"]
            )
        if dimension == "preferences":
            return memory_type == "user_preference" or any(
                kw in content_lower
                for kw in ["偏好", "preference", "喜欢", "like", "习惯", "habit"]
            )
        if dimension == "expertise":
            return memory_type == "project_fact" or any(
                kw in content_lower
                for kw in ["专业", "expertise", "擅长", "good at", "技术栈", "stack"]
            )
        if dimension == "workflow":
            return memory_type == "workflow" or any(
                kw in content_lower
                for kw in ["流程", "workflow", "步骤", "step", "工作流"]
            )
        if dimension == "tools":
            return any(
                kw in content_lower
                for kw in ["工具", "tool", "插件", "plugin", "扩展", "extension"]
            )
        if dimension == "conventions":
            return memory_type == "coding_convention" or any(
                kw in content_lower
                for kw in ["规范", "convention", "标准", "standard", "规则", "rule"]
            )
        if dimension == "communication":
            return any(
                kw in content_lower
                for kw in ["沟通", "communication", "风格", "style", "语言", "language"]
            )
        return False

    def _generate_profile_summary(self, profile: dict[str, Any]) -> str:
        """生成用户画像摘要。"""
        parts = []

        # Agent 使用情况
        agents = profile.get("agents_used", [])
        if agents:
            parts.append(f"使用 {len(agents)} 个 AI 助手: {', '.join(agents)}")

        # 记忆统计
        total = profile.get("total_memories", 0)
        if total > 0:
            parts.append(f"积累了 {total} 条项目记忆")

        # 主要维度
        dimensions = profile.get("dimensions", {})
        if dimensions:
            top_dims = sorted(
                dimensions.items(),
                key=lambda x: x[1]["count"],
                reverse=True,
            )[:3]
            dim_labels = [d[1]["label"] for d in top_dims]
            parts.append(f"主要关注: {', '.join(dim_labels)}")

        return "；".join(parts) if parts else "暂无足够数据生成画像"

    async def inject_profile_context(
        self,
        session: AsyncSession,
        workspace_id: str,
        agent_type: str,
        user_message: str,
    ) -> str:
        """注入用户画像上下文到用户消息。"""
        context = await self.get_global_context(
            session, workspace_id, agent_type
        )

        if not context or "共 0 条" in context:
            return user_message

        return f"{context}\n\n---\n\n用户消息：\n{user_message}"


# 全局实例
user_profile_service = UserProfileService()
