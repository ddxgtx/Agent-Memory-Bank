import { useState, useEffect } from "react";
import { invoke } from "@tauri-apps/api/core";
import "./SystemInfo.css";

interface SystemData {
  platform: string;
  arch: string;
  hostname: string;
  os_version: string;
  memory_total: string;
}

/** 显示系统信息的组件 */
export function SystemInfo() {
  const [systemData, setSystemData] = useState<SystemData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const getSystemInfo = async () => {
      try {
        // 尝试通过 Tauri 获取系统信息
        const info = await invoke<SystemData>("get_system_info");
        setSystemData(info);
      } catch {
        // 回退到浏览器 API
        setSystemData({
          platform: navigator.platform,
          arch: "未知",
          hostname: "本地",
          os_version: navigator.userAgent,
          memory_total: "未知",
        });
      } finally {
        setLoading(false);
      }
    };

    getSystemInfo();
  }, []);

  if (loading) {
    return <div className="system-loading">正在获取系统信息...</div>;
  }

  if (!systemData) {
    return <div className="system-error">无法获取系统信息</div>;
  }

  return (
    <div className="system-info">
      <div className="info-row">
        <span className="info-label">操作系统</span>
        <span className="info-value">{systemData.platform}</span>
      </div>
      <div className="info-row">
        <span className="info-label">系统架构</span>
        <span className="info-value">{systemData.arch}</span>
      </div>
      <div className="info-row">
        <span className="info-label">主机名</span>
        <span className="info-value">{systemData.hostname}</span>
      </div>
      <div className="info-row">
        <span className="info-label">系统版本</span>
        <span className="info-value">{systemData.os_version}</span>
      </div>
      <div className="info-row">
        <span className="info-label">内存总量</span>
        <span className="info-value">{systemData.memory_total}</span>
      </div>
    </div>
  );
}
