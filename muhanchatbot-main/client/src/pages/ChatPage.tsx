import { useState, useEffect, useRef, useMemo } from "react";
import { ChatMessage, ChatMessageProps } from "@/components/ChatMessage";
import { QuickSuggestions } from "@/components/QuickSuggestions";
import { ChatInput } from "@/components/ChatInput";
import { WelcomeScreen } from "@/components/WelcomeScreen";
import { Button } from "@/components/ui/button";
import { Moon, Sun, Home } from "lucide-react";

/** =========================
 *  카테고리 목록
 ========================= */
const CATEGORIES = [
  { id: "campus_map", label: "🗺️ 캠퍼스맵" },
  { id: "schedule", label: "📆 학사일정" },
  { id: "course", label: "💻 수강신청" },
  { id: "contacts", label: "☎️ 교내연락처" },
  { id: "tuition", label: "💰 등록금" },
  { id: "facilities", label: "🏪 편의시설" },
  { id: "library", label: "📖 도서관" },
];

/** =========================
 *  /api/ask 응답 타입 (프론트 기준)
 ========================= */
type AskResponse = {
  type: "category" | "rag" | "fallback";
  reply: string;
  suggestions?: string[];
  contexts?: Array<{
    title?: string;
    url?: string;
    snippet?: string;
    score?: number;
    meta_id?: string;
  }>;
};

/** =========================
 *  메시지 타입 확장: suggestions를 메시지에 붙여서 "말풍선 아래"에도 표시
 ========================= */
type ChatMessageWithSuggestions = ChatMessageProps & {
  suggestions?: string[];
};

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessageWithSuggestions[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [isDark, setIsDark] = useState(false);
  const [isSending, setIsSending] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);

  /** =========================
   *  sessionId: 브라우저에 고정 저장
   ========================= */
  const sessionId = useMemo(() => {
    const stored = localStorage.getItem("sessionId");
    if (stored) return stored;
    const id = crypto.randomUUID();
    localStorage.setItem("sessionId", id);
    return id;
  }, []);

  /* =========================
     테마 처리
  ========================= */
  useEffect(() => {
    if (isDark) document.documentElement.classList.add("dark");
    else document.documentElement.classList.remove("dark");
  }, [isDark]);

  /* =========================
     자동 스크롤
  ========================= */
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  /** =========================
   *  메시지 추가 헬퍼
   ========================= */
  const pushAssistant = (
    content: string,
    opts?: { suggestions?: string[] }
  ) => {
    const aiMessage: ChatMessageWithSuggestions = {
      role: "assistant",
      content,
      timestamp: new Date().toLocaleTimeString("ko-KR", {
        hour: "2-digit",
        minute: "2-digit",
      }),
      suggestions: opts?.suggestions,
    };
    setMessages((prev) => [...prev, aiMessage]);
  };

  const pushUser = (content: string) => {
    const userMessage: ChatMessageWithSuggestions = {
      role: "user",
      content,
      timestamp: new Date().toLocaleTimeString("ko-KR", {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };
    setMessages((prev) => [...prev, userMessage]);
  };

  /** =========================
   *  🔥 핵심: FastAPI /api/ask 연동
   ========================= */
  const handleSendMessage = async (content: string) => {
    const question = content.trim();
    if (!question) return;
    if (isSending) return;

    pushUser(question);

    // ✅ 새 질문 보내면 기존 suggestions 비우기(하단 바용)
    setSuggestions([]);
    setIsSending(true);

    try {
      const res = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, sessionId }),
      });

      if (!res.ok) {
        const text = await res.text().catch(() => "");
        throw new Error(`HTTP ${res.status} ${res.statusText} ${text}`);
      }

      const data = (await res.json()) as AskResponse;

      // ✅ 디버깅 (필요 없으면 지워도 됨)
      console.log("ASK RESP =", data);
      console.log("ASK suggestions =", data.suggestions);

      const sug = Array.isArray(data.suggestions) ? data.suggestions : [];

      // 1) reply 출력 + suggestions를 "메시지 자체"에 붙이기 (말풍선 아래에 무조건 뜨게)
      pushAssistant(data.reply ?? "응답이 비어있습니다.", { suggestions: sug });

      // 2) 하단 QuickSuggestions도 계속 쓰고 싶으면 유지
      setSuggestions(sug);

      // 3) contexts가 있으면 참고 근거를 별도 메시지로 추가
      if (
        data.type === "rag" &&
        Array.isArray(data.contexts) &&
        data.contexts.length > 0
      ) {
        const lines = data.contexts.slice(0, 5).map((c, i) => {
          const title = c.title ?? c.meta_id ?? `근거 ${i + 1}`;
          const url = c.url ? `\n${c.url}` : "";
          const snippet = c.snippet ? `\n- ${c.snippet}` : "";
          return `📎 ${title}${snippet}${url}`;
        });

        pushAssistant(
          `참고한 근거(상위 ${Math.min(
            5,
            data.contexts.length
          )}개)\n\n${lines.join("\n\n")}`
        );
      }
    } catch (error: any) {
      pushAssistant("서버 연결 중 오류가 발생했어요 😢");
      console.error("[/api/ask] error:", error);
    } finally {
      setIsSending(false);
    }
  };

  /* =========================
     홈 버튼
  ========================= */
  const handleGoHome = () => {
    setMessages([]);
    setSuggestions([]);
  };

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <header className="h-16 border-b flex items-center justify-between px-4">
        <div>
          {messages.length > 0 && (
            <Button
              size="icon"
              variant="ghost"
              onClick={handleGoHome}
              aria-label="Home"
            >
              <Home className="h-5 w-5" />
            </Button>
          )}
        </div>

        <h1 className="text-xl font-bold">무한 Assistant</h1>

        <Button
          size="icon"
          variant="ghost"
          onClick={() => setIsDark(!isDark)}
          aria-label="Toggle theme"
        >
          {isDark ? <Sun /> : <Moon />}
        </Button>
      </header>

      {/* Welcome 화면 */}
      {messages.length === 0 ? (
        <main className="flex-1 overflow-y-auto">
          <WelcomeScreen
            categories={CATEGORIES}
            onSearch={handleSendMessage}
            onCategorySelect={(id) => {
              const category = CATEGORIES.find((c) => c.id === id);
              if (category) handleSendMessage(category.label);
            }}
          />
        </main>
      ) : (
        <div className="flex-1 flex flex-col">
          <main
            ref={messagesContainerRef}
            className="flex-1 overflow-y-auto px-4 py-6"
          >
            {messages.map((msg, idx) => (
              <div key={idx} className="mb-3">
                <ChatMessage {...msg} />

                {/* ✅ 말풍선 아래 suggestions: 무조건 눈에 보이게 */}
                {msg.role === "assistant" &&
                  Array.isArray(msg.suggestions) &&
                  msg.suggestions.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-2">
                      {msg.suggestions.map((s) => (
                        <button
                          key={s}
                          className="px-3 py-1 rounded-full border text-sm hover:bg-gray-50 dark:hover:bg-slate-700 dark:border-slate-700"
                          onClick={() => handleSendMessage(s)}
                        >
                          {s}
                        </button>
                      ))}
                    </div>
                  )}
              </div>
            ))}
            <div ref={messagesEndRef} />
          </main>

          {/* ✅ 하단 QuickSuggestions (보조) */}
          {suggestions.length > 0 && (
            <div className="px-4 pb-2">
              <QuickSuggestions
                suggestions={suggestions}
                onSelect={(s) => handleSendMessage(s)}
              />
            </div>
          )}

          {/* 입력창 */}
          <ChatInput onSendMessage={handleSendMessage} disabled={isSending} />
        </div>
      )}
    </div>
  );
}
