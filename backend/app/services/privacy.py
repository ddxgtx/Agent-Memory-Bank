"""隐私过滤服务。

检测和过滤敏感信息。
"""

import re
from typing import Any


class PrivacyFilter:
    """隐私过滤器。"""

    # 默认排除的路径模式
    EXCLUDED_PATHS = [
        r"\.env",
        r"\.env\..*",
        r"\.pem$",
        r"\.key$",
        r"\.p12$",
        r"\.pfx$",
        r"credentials\..*",
        r"secrets\..*",
        r"\.git/",
        r"node_modules/",
        r"dist/",
        r"build/",
        r"target/",
    ]

    # 敏感信息模式
    SENSITIVE_PATTERNS = [
        # API Key
        (r"(?:api[_-]?key|apikey)\s*[:=]\s*['\"]?([a-zA-Z0-9_-]{20,})", "[API_KEY_REDACTED]"),
        # Access Token
        (r"(?:access[_-]?token|token)\s*[:=]\s*['\"]?([a-zA-Z0-9_.-]{20,})", "[TOKEN_REDACTED]"),
        # Password
        (r"(?:password|passwd|pwd)\s*[:=]\s*['\"]?([^\s'\"]+)", "[PASSWORD_REDACTED]"),
        # JWT
        (r"eyJ[a-zA-Z0-9_-]*\.eyJ[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*", "[JWT_REDACTED]"),
        # Private Key
        (r"-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----", "[PRIVATE_KEY_REDACTED]"),
        # Database Connection String
        (r"(?:mysql|postgres|mongodb|redis)://[^\s]+", "[DB_CONNECTION_REDACTED]"),
        # AWS Access Key
        (r"AKIA[0-9A-Z]{16}", "[AWS_KEY_REDACTED]"),
        # Generic Secret
        (r"(?:secret|credential)\s*[:=]\s*['\"]?([^\s'\"]{20,})", "[SECRET_REDACTED]"),
    ]

    def is_path_excluded(self, file_path: str) -> bool:
        """检查路径是否应被排除。"""
        for pattern in self.EXCLUDED_PATHS:
            if re.search(pattern, file_path, re.IGNORECASE):
                return True
        return False

    def filter_content(self, content: str) -> str:
        """过滤内容中的敏感信息。"""
        filtered = content

        for pattern, replacement in self.SENSITIVE_PATTERNS:
            filtered = re.sub(pattern, replacement, filtered, flags=re.IGNORECASE)

        return filtered

    def filter_event(self, event: dict[str, Any]) -> dict[str, Any]:
        """过滤事件中的敏感信息。"""
        filtered_event = event.copy()

        # 过滤内容
        if "content" in filtered_event:
            filtered_event["content"] = self.filter_content(filtered_event["content"])

        # 过滤命令
        if "command" in filtered_event:
            filtered_event["command"] = self.filter_content(filtered_event["command"])

        # 过滤文件路径
        if "file_paths" in filtered_event:
            filtered_event["file_paths"] = [
                fp for fp in filtered_event["file_paths"]
                if not self.is_path_excluded(fp)
            ]

        # 过滤元数据
        if "metadata" in filtered_event:
            filtered_metadata = {}
            for key, value in filtered_event["metadata"].items():
                if isinstance(value, str):
                    filtered_metadata[key] = self.filter_content(value)
                else:
                    filtered_metadata[key] = value
            filtered_event["metadata"] = filtered_metadata

        return filtered_event

    def filter_memory(self, memory: dict[str, Any]) -> dict[str, Any]:
        """过滤记忆中的敏感信息。"""
        filtered_memory = memory.copy()

        if "content" in filtered_memory:
            filtered_memory["content"] = self.filter_content(filtered_memory["content"])

        if "subject" in filtered_memory:
            filtered_memory["subject"] = self.filter_content(filtered_memory["subject"])

        return filtered_memory

    def has_sensitive_content(self, content: str) -> bool:
        """检查内容是否包含敏感信息。"""
        for pattern, _ in self.SENSITIVE_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                return True
        return False

    def get_sensitive_types(self, content: str) -> list[str]:
        """获取内容中包含的敏感信息类型。"""
        types = []
        for pattern, replacement in self.SENSITIVE_PATTERNS:
            if re.search(pattern, content, re.IGNORECASE):
                # 从 replacement 中提取类型
                type_name = replacement.replace("[", "").replace("_REDACTED]", "")
                types.append(type_name)
        return types
