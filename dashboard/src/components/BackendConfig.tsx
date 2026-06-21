import { useState, useEffect } from "react";
import "./BackendConfig.css";

interface ConfigItem {
  key: string;
  label: string;
  value: string;
  sensitive?: boolean;
}

/** 显示后端配置的组件 */
export function BackendConfig() {
  const [configs, setConfigs] = useState<ConfigItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // 从后端获取配置信息
    const fetchConfig = async () => {
      try {
        const response = await fetch("/api/config");
        if (response.ok) {
          const data = await response.json();
          setConfigs(data.configs || []);
        } else {
          // 使用默认配置显示
          setConfigs(getDefaultConfigs());
        }
      } catch {
        setConfigs(getDefaultConfigs());
      } finally {
        setLoading(false);
      }
    };

    fetchConfig();
  }, []);

  if (loading) {
    return <div className="config-loading">正在加载配置...</div>;
  }

  return (
    <div className="backend-config">
      {configs.map((config) => (
        <div key={config.key} className="config-item">
          <span className="config-label">{config.label}</span>
          <span className="config-value">
            {config.sensitive ? "******" : config.value}
          </span>
        </div>
      ))}
    </div>
  );
}

function getDefaultConfigs(): ConfigItem[] {
  return [
    {
      key: "app_name",
      label: "应用名称",
      value: "Agent Memory Bank",
    },
    {
      key: "version",
      label: "版本",
      value: "0.1.0",
    },
    {
      key: "database",
      label: "数据库",
      value: "SQLite",
    },
    {
      key: "port",
      label: "服务端口",
      value: "8000",
    },
  ];
}
