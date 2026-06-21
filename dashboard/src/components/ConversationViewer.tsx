import { useQuery } from "@tanstack/react-query";
import "./ConversationViewer.css";

const API_BASE_URL = "http://127.0.0.1:8000";

/** 事件类型 */
interface ConversationEvent {
  id: string;
  session_id: string;
  event_type: string;
  content: string;
  occurred_at: string;
}

/** 对话数据 */
interface Conversation {
  session_id: string;
  agent_type: string;
  summary: string;
  event_count: number;
  events: ConversationEvent[];
}

/** 获取对话内容 */
async function fetchConversation(sessionId: string): Promise<Conversation> {
  const response = await fetch(`${API_BASE_URL}/api/conversations/${sessionId}`);
  if (!response.ok) {
    throw new Error(`获取对话失败: ${response.status}`);
  }
  return response.json();
}

/** 对话查看器组件 */
export function ConversationViewer({
  sessionId,
  onClose,
}: {
  sessionId: string;
  onClose: () => void;
}) {
  const { data: conversation, isLoading, error } = useQuery({
    queryKey: ["conversation", sessionId],
    queryFn: () => fetchConversation(sessionId),
  });

  return (
    <div className="conversation-overlay" onClick={onClose}>
      <div className="conversation-panel" onClick={(e) => e.stopPropagation()}>
        <div className="conversation-header">
          <div className="conversation-title">
            <span className="conversation-icon">💬</span>
            <h3>对话详情</h3>
          </div>
          <button className="btn-close" onClick={onClose}>×</button>
        </div>

        {isLoading ? (
          <div className="conversation-loading">正在加载对话内容...</div>
        ) : error ? (
          <div className="conversation-error">
            <span className="error-icon">⚠️</span>
            <p>加载失败: {(error as Error).message}</p>
          </div>
        ) : conversation ? (
          <div className="conversation-content">
            <div className="conversation-meta">
              <span className="meta-item">
                <span className="meta-icon">🤖</span>
                Agent: {conversation.agent_type}
              </span>
              <span className="meta-item">
                <span className="meta-icon">💬</span>
                {conversation.event_count} 条消息
              </span>
            </div>

            {conversation.summary && (
              <div className="conversation-summary">
                <h4>会话摘要</h4>
                <p>{conversation.summary}</p>
              </div>
            )}

            <div className="messages-container">
              {conversation.events.length > 0 ? (
                conversation.events.map((event) => (
                  <MessageBubble key={event.id} event={event} />
                ))
              ) : (
                <div className="no-messages">
                  <span className="empty-icon">📭</span>
                  <p>暂无对话内容</p>
                </div>
              )}
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}

/** 消息气泡组件 */
function MessageBubble({ event }: { event: ConversationEvent }) {
  const isUser = event.event_type === "user.prompt";
  const isAssistant = event.event_type === "assistant.message";

  const formatTime = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleString("zh-CN", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      });
    } catch {
      return "";
    }
  };

  const formatContent = (content: string) => {
    // 处理代码块
    const parts = content.split(/(```[\s\S]*?```)/);
    return parts.map((part, index) => {
      if (part.startsWith("```")) {
        const code = part.replace(/```\w*\n?/, "").replace(/\n?```$/, "");
        return (
          <pre key={index} className="code-block">
            <code>{code}</code>
          </pre>
        );
      }
      // 处理行内代码
      const inlineParts = part.split(/(`[^`]+`)/);
      return (
        <span key={index}>
          {inlineParts.map((inline, i) => {
            if (inline.startsWith("`") && inline.endsWith("`")) {
              return <code key={i} className="inline-code">{inline.slice(1, -1)}</code>;
            }
            return inline;
          })}
        </span>
      );
    });
  };

  return (
    <div className={`message-bubble ${isUser ? "user" : "assistant"}`}>
      <div className="message-header">
        <span className="message-role">
          {isUser ? "👤 用户" : isAssistant ? "🤖 助手" : "⚙️ 系统"}
        </span>
        <span className="message-time">
          {formatTime(event.occurred_at)}
        </span>
      </div>
      <div className="message-content">
        {formatContent(event.content)}
      </div>
    </div>
  );
}
