import { useState } from "react";
import { HealthStatus } from "./components/HealthStatus";
import { ConnectionStatus } from "./components/ConnectionStatus";
import { ControlPanel } from "./components/ControlPanel";
import { MemoryBrowser } from "./components/MemoryBrowser";
import { MemoryTree } from "./components/MemoryTree";
import { UserProfile } from "./components/UserProfile";
import { SessionHistory } from "./components/SessionHistory";
import { ConfigEditor } from "./components/ConfigEditor";
import "./App.css";

type TabType = "overview" | "profile" | "memories" | "tree" | "sessions" | "config";

function App() {
  const [activeTab, setActiveTab] = useState<TabType>("overview");

  const tabs = [
    { id: "overview" as TabType, label: "概览", icon: "📊" },
    { id: "profile" as TabType, label: "用户画像", icon: "👤" },
    { id: "memories" as TabType, label: "记忆管理", icon: "🧠" },
    { id: "tree" as TabType, label: "记忆树", icon: "🌳" },
    { id: "sessions" as TabType, label: "会话历史", icon: "📝" },
    { id: "config" as TabType, label: "系统配置", icon: "⚙️" },
  ];

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-logo">
          <span className="logo-icon">🧠</span>
          <div>
            <h1 className="app-title">Agent Memory Bank</h1>
            <p className="app-subtitle">跨 AI 编程助手长期记忆系统</p>
          </div>
        </div>
      </header>

      <nav className="app-nav">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            className={`nav-tab ${activeTab === tab.id ? "active" : ""}`}
            onClick={() => setActiveTab(tab.id)}
          >
            <span className="nav-icon">{tab.icon}</span>
            <span className="nav-label">{tab.label}</span>
          </button>
        ))}
      </nav>

      <main className="app-main">
        {activeTab === "overview" && (
          <div className="dashboard-grid">
            <section className="card">
              <h2 className="card-title">
                <span className="card-icon">🔗</span>
                连接状态
              </h2>
              <ConnectionStatus />
            </section>

            <section className="card">
              <h2 className="card-title">
                <span className="card-icon">💓</span>
                服务健康
              </h2>
              <HealthStatus />
            </section>

            <section className="card full-width">
              <h2 className="card-title">
                <span className="card-icon">🎮</span>
                系统控制
              </h2>
              <ControlPanel />
            </section>
          </div>
        )}

        {activeTab === "profile" && (
          <section className="card">
            <h2 className="card-title">
              <span className="card-icon">👤</span>
              用户画像
            </h2>
            <UserProfile />
          </section>
        )}

        {activeTab === "memories" && (
          <section className="card">
            <h2 className="card-title">
              <span className="card-icon">🧠</span>
              记忆管理
            </h2>
            <MemoryBrowser />
          </section>
        )}

        {activeTab === "tree" && (
          <section className="card">
            <h2 className="card-title">
              <span className="card-icon">🌳</span>
              记忆树形图
            </h2>
            <MemoryTree />
          </section>
        )}

        {activeTab === "sessions" && (
          <section className="card">
            <h2 className="card-title">
              <span className="card-icon">📝</span>
              会话历史
            </h2>
            <SessionHistory />
          </section>
        )}

        {activeTab === "config" && (
          <section className="card">
            <h2 className="card-title">
              <span className="card-icon">⚙️</span>
              系统配置
            </h2>
            <ConfigEditor />
          </section>
        )}
      </main>

      <footer className="app-footer">
        <span>Agent Memory Bank v0.1.0</span>
        <span>本地优先 · 隐私安全 · MCP 协议</span>
      </footer>
    </div>
  );
}

export default App;
