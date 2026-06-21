import { useState } from "react";
import { useConfigQuery, useConfigMutation, type ConfigUpdate } from "../api/config";
import "./ConfigEditor.css";

/** 配置编辑器组件 */
export function ConfigEditor() {
  const { data: config, isLoading } = useConfigQuery();
  const updateMutation = useConfigMutation();

  const [editData, setEditData] = useState<ConfigUpdate>({});
  const [corsInput, setCorsInput] = useState("");

  const handleSave = async () => {
    await updateMutation.mutateAsync(editData);
    setEditData({});
  };

  const handleAddCors = () => {
    if (corsInput && config) {
      const currentCors = editData.cors_origins || config.cors_origins;
      setEditData({
        ...editData,
        cors_origins: [...currentCors, corsInput],
      });
      setCorsInput("");
    }
  };

  const handleRemoveCors = (index: number) => {
    if (config) {
      const currentCors = editData.cors_origins || config.cors_origins;
      setEditData({
        ...editData,
        cors_origins: currentCors.filter((_, i) => i !== index),
      });
    }
  };

  if (isLoading) {
    return <div className="config-loading">正在加载配置...</div>;
  }

  if (!config) {
    return <div className="config-error">无法加载配置</div>;
  }

  const currentCors = editData.cors_origins ?? config.cors_origins;
  const currentDebug = editData.debug ?? config.debug;
  const currentLogLevel = editData.log_level ?? config.log_level;
  const hasChanges = Object.keys(editData).length > 0;

  return (
    <div className="config-editor">
      <div className="config-section">
        <h3 className="section-title">基本信息</h3>
        <div className="config-readonly">
          <div className="config-row">
            <span className="config-label">应用名称</span>
            <span className="config-value">{config.app_name}</span>
          </div>
          <div className="config-row">
            <span className="config-label">版本</span>
            <span className="config-value">{config.version}</span>
          </div>
          <div className="config-row">
            <span className="config-label">数据库</span>
            <span className="config-value config-mono">{config.database_url}</span>
          </div>
        </div>
      </div>

      <div className="config-section">
        <h3 className="section-title">运行时配置</h3>
        <div className="config-form">
          <div className="form-group">
            <label className="form-label">
              <input
                type="checkbox"
                checked={currentDebug}
                onChange={(e) => setEditData({ ...editData, debug: e.target.checked })}
              />
              <span>调试模式</span>
            </label>
            <p className="form-help">启用详细的调试日志输出</p>
          </div>

          <div className="form-group">
            <label className="form-label">日志级别</label>
            <select
              value={currentLogLevel}
              onChange={(e) => setEditData({ ...editData, log_level: e.target.value })}
              className="form-select"
            >
              <option value="DEBUG">DEBUG</option>
              <option value="INFO">INFO</option>
              <option value="WARNING">WARNING</option>
              <option value="ERROR">ERROR</option>
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">CORS 允许来源</label>
            <div className="cors-input-group">
              <input
                type="text"
                value={corsInput}
                onChange={(e) => setCorsInput(e.target.value)}
                placeholder="http://localhost:3000"
                className="form-input"
              />
              <button className="btn btn-sm btn-secondary" onClick={handleAddCors}>
                添加
              </button>
            </div>
            <div className="cors-list">
              {currentCors.map((origin, index) => (
                <span key={index} className="cors-tag">
                  {origin}
                  <button
                    className="cors-remove"
                    onClick={() => handleRemoveCors(index)}
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      {hasChanges && (
        <div className="config-actions">
          <button
            className="btn btn-secondary"
            onClick={() => setEditData({})}
          >
            取消
          </button>
          <button
            className="btn btn-primary"
            onClick={handleSave}
            disabled={updateMutation.isPending}
          >
            {updateMutation.isPending ? "保存中..." : "保存配置"}
          </button>
        </div>
      )}

      {updateMutation.isSuccess && (
        <div className="config-success">配置已更新</div>
      )}
    </div>
  );
}
