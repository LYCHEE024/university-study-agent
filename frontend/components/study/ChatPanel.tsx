"use client";

import { useState, useEffect, useRef } from "react";
import { Send, Loader2 } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import { api } from "@/lib/api";
import { ChatMessage } from "@/types";
import { useLanguage } from "@/context/LanguageContext";

interface ChatPanelProps {
  docId: string;
  uploadId: string;
  selectedText: string | null;
  currentPage: number;
}

export function ChatPanel({
  docId,
  uploadId,
  selectedText,
  currentPage,
}: ChatPanelProps) {
  const { t } = useLanguage();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);

  // Initialize chat session
  useEffect(() => {
    // Don't create session until uploadId is available
    if (!uploadId) {
      console.log("=== WAITING FOR UPLOAD ID ===");
      return;
    }

    const initSession = async () => {
      try {
        console.log("=== INITIALIZING CHAT SESSION ===");
        console.log("Doc ID:", docId);
        console.log("Upload ID:", uploadId);

        const session = await api.createChatSession(docId, uploadId);

        console.log("=== SESSION CREATED ===");
        console.log("Session:", session);

        setSessionId(session.chat_id);  // Backend returns 'chat_id', not 'session_id'
      } catch (error) {
        console.error("=== FAILED TO CREATE CHAT SESSION ===");
        console.error("Error:", error);
      } finally {
        setInitializing(false);
      }
    };

    initSession();
  }, [docId, uploadId]);

  // Auto-fill input when text is selected
  useEffect(() => {
    if (selectedText) {
      setInput(`Can you explain this: "${selectedText}"`);
    }
  }, [selectedText]);

  // Scroll to bottom when messages change (only scroll the chat panel, not the entire page)
  useEffect(() => {
    if (messagesContainerRef.current) {
      messagesContainerRef.current.scrollTop = messagesContainerRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || !sessionId || loading) return;

    console.log("=== SENDING MESSAGE ===");
    console.log("Session ID:", sessionId);
    console.log("Doc ID:", docId);
    console.log("Upload ID:", uploadId);
    console.log("Message:", input);
    console.log("Current Page:", currentPage);
    console.log("Selected Text:", selectedText);

    const userMessage: ChatMessage = {
      role: "user",
      content: input,
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    const messageToSend = input;
    setInput("");
    setLoading(true);

    try {
      const response = await api.sendChatMessage(
        sessionId,
        docId,
        uploadId,
        messageToSend,
        currentPage,
        selectedText
      );

      console.log("=== RECEIVED RESPONSE ===");
      console.log("Response:", response);

      const assistantMessage: ChatMessage = {
        role: "assistant",
        content: response.response,
        timestamp: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error("=== ERROR SENDING MESSAGE ===");
      console.error("Error:", error);

      let errorContent: string;
      if (error instanceof Error && error.message === 'INSUFFICIENT_BALANCE') {
        errorContent = t(
          "Your page balance is empty. Please top up to continue chatting.",
          "您的页面余额已用完。请充值后继续使用。"
        );
      } else {
        errorContent = t(
          "Sorry, I encountered an error. Please try again.",
          "抱歉，遇到了一个错误。请再试一次。"
        );
      }

      const errorMessage: ChatMessage = {
        role: "assistant",
        content: errorContent,
        timestamp: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (initializing) {
    return (
      <div className="h-full flex items-center justify-center bg-white">
        <Loader2 className="h-8 w-8 animate-spin text-green-500" />
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-white">
      {/* Messages Area */}
      <div ref={messagesContainerRef} className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-gray-500 mt-8">
            <p className="font-semibold text-gray-700">{t('Your Magic Tutor is ready!', '你的魔法导师已准备就绪！')}</p>
            <p className="text-sm mt-3">{t('You can:', '你可以：')}</p>
            <p className="text-sm mt-1">• {t('Highlight text in Magic Learning panel, then ask about it', '在魔法学习面板中选中文字，然后提问')}</p>
            <p className="text-sm mt-1">• {t('Or just type your question directly below', '或者直接在下方输入你的问题')}</p>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            key={index}
            className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] rounded-lg px-4 py-3 ${
                message.role === "user"
                  ? "bg-blue-500 text-white"
                  : "bg-gray-100 text-gray-900"
              }`}
            >
              {message.role === "assistant" ? (
                <div className="text-gray-900">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm, remarkMath]}
                    rehypePlugins={[rehypeKatex]}
                    components={{
                      p: ({ node, ...props }) => <p className="mb-2 last:mb-0 text-sm text-gray-900" {...props} />,
                      h3: ({ node, ...props }) => <h3 className="text-base font-bold mt-3 mb-2 first:mt-0 text-gray-900" {...props} />,
                      h4: ({ node, ...props }) => <h4 className="text-sm font-semibold mt-2 mb-1 text-gray-900" {...props} />,
                      ul: ({ node, ...props }) => <ul className="list-disc ml-4 mb-2 text-sm text-gray-900" {...props} />,
                      ol: ({ node, ...props }) => <ol className="list-decimal ml-4 mb-2 text-sm text-gray-900" {...props} />,
                      li: ({ node, ...props }) => <li className="mb-1 text-gray-900" {...props} />,
                      code: ({ node, className, children, ...props }: any) => {
                        const isInline = !className;
                        return isInline ? (
                          <code className="bg-gray-200 px-1 py-0.5 rounded text-xs text-gray-900" {...props}>{children}</code>
                        ) : (
                          <code className="block bg-gray-800 text-white p-2 rounded my-2 text-xs overflow-x-auto" {...props}>{children}</code>
                        );
                      },
                      strong: ({ node, ...props }) => <strong className="font-bold text-gray-900" {...props} />,
                    }}
                  >
                    {message.content}
                  </ReactMarkdown>
                </div>
              ) : (
                <p className="text-sm whitespace-pre-wrap">{message.content}</p>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-lg px-4 py-2">
              <Loader2 className="h-4 w-4 animate-spin text-gray-600" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="border-t border-gray-200 p-4">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask a question..."
            disabled={loading}
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 disabled:bg-gray-100 text-gray-900 placeholder:text-gray-400"
          />
          <button
            onClick={() => {
              console.log("=== SEND BUTTON CLICKED ===");
              console.log("Input:", input);
              console.log("Input trimmed:", input.trim());
              console.log("Session ID:", sessionId);
              console.log("Loading:", loading);
              console.log("Button should be disabled:", !input.trim() || loading);
              handleSend();
            }}
            disabled={!input.trim() || loading}
            className="px-4 py-2 bg-green-500 text-white rounded-lg hover:bg-green-600 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
          >
            <Send className="h-5 w-5" />
          </button>
        </div>
      </div>
    </div>
  );
}
