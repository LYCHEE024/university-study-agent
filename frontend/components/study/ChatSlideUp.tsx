"use client";

import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Send, Loader2 } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import { AppleButton } from "@/components/ui/AppleButton";
import { AppleInput } from "@/components/ui/AppleInput";
import { api } from "@/lib/api";
import { ChatMessage } from "@/types";

interface ChatSlideUpProps {
  isOpen: boolean;
  onClose: () => void;
  docId: string;
  uploadId: string;
  selectedText: string | null;
  currentPage: number;
}

export function ChatSlideUp({
  isOpen,
  onClose,
  docId,
  uploadId,
  selectedText,
  currentPage,
}: ChatSlideUpProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Initialize chat session (UNCHANGED BUSINESS LOGIC)
  useEffect(() => {
    if (!uploadId || !isOpen) {
      console.log("=== WAITING FOR UPLOAD ID OR PANEL CLOSED ===");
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

        setSessionId(session.chat_id);
      } catch (error) {
        console.error("=== FAILED TO CREATE CHAT SESSION ===");
        console.error("Error:", error);
      } finally {
        setInitializing(false);
      }
    };

    initSession();
  }, [docId, uploadId, isOpen]);

  // Auto-fill input when text is selected (UNCHANGED BUSINESS LOGIC)
  useEffect(() => {
    if (selectedText) {
      setInput(`Can you explain this: "${selectedText}"`);
    }
  }, [selectedText]);

  // Scroll to bottom when messages change (UNCHANGED BUSINESS LOGIC)
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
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

      const errorMessage: ChatMessage = {
        role: "assistant",
        content: `Sorry, I encountered an error: ${
          error instanceof Error ? error.message : "Unknown error"
        }. Please check the console for details.`,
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

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="fixed inset-0 bg-black/20 z-40"
            onClick={onClose}
          />

          {/* Slide-up Panel */}
          <motion.div
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{
              type: "spring",
              damping: 30,
              stiffness: 300,
            }}
            className="fixed inset-x-0 bottom-0 h-[70vh] bg-white rounded-t-apple-lg shadow-apple-lg z-50 flex flex-col"
          >
            {/* Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-apple-gray-200 flex-shrink-0">
              <div>
                <h2 className="text-2xl font-semibold text-apple-gray-900">Magic Tutor</h2>
                <p className="text-sm text-apple-gray-600 mt-1">
                  Ask questions about page {currentPage}
                </p>
              </div>
              <AppleButton variant="ghost" size="md" onClick={onClose}>
                <X className="w-5 h-5" />
              </AppleButton>
            </div>

            {/* Messages Area */}
            <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
              {initializing ? (
                <div className="flex items-center justify-center h-full">
                  <div className="text-center">
                    <Loader2 className="h-10 w-10 animate-spin text-apple-blue-500 mx-auto mb-3" />
                    <p className="text-apple-gray-600">Initializing chat...</p>
                  </div>
                </div>
              ) : messages.length === 0 ? (
                <div className="text-center text-apple-gray-500 mt-12">
                  <p className="text-lg mb-2">Ask me anything about the content!</p>
                  <p className="text-sm">
                    You can also select text from the Magic Learning panel.
                  </p>
                </div>
              ) : (
                messages.map((message, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3 }}
                    className={`flex ${
                      message.role === "user" ? "justify-end" : "justify-start"
                    }`}
                  >
                    <div
                      className={`max-w-[80%] rounded-apple-lg px-5 py-3 ${
                        message.role === "user"
                          ? "bg-apple-blue-500 text-white"
                          : "bg-apple-gray-100 text-apple-gray-900"
                      }`}
                    >
                      {message.role === "assistant" ? (
                        <div className="text-apple-gray-900">
                          <ReactMarkdown
                            remarkPlugins={[remarkGfm, remarkMath]}
                            rehypePlugins={[rehypeKatex]}
                            components={{
                              p: ({ node, ...props }) => (
                                <p
                                  className="mb-2 last:mb-0 text-base text-apple-gray-900"
                                  {...props}
                                />
                              ),
                              h3: ({ node, ...props }) => (
                                <h3
                                  className="text-lg font-semibold mt-3 mb-2 first:mt-0 text-apple-gray-900"
                                  {...props}
                                />
                              ),
                              h4: ({ node, ...props }) => (
                                <h4
                                  className="text-base font-semibold mt-2 mb-1 text-apple-gray-900"
                                  {...props}
                                />
                              ),
                              ul: ({ node, ...props }) => (
                                <ul
                                  className="list-disc ml-4 mb-2 text-base text-apple-gray-900"
                                  {...props}
                                />
                              ),
                              ol: ({ node, ...props }) => (
                                <ol
                                  className="list-decimal ml-4 mb-2 text-base text-apple-gray-900"
                                  {...props}
                                />
                              ),
                              li: ({ node, ...props }) => (
                                <li className="mb-1 text-apple-gray-900" {...props} />
                              ),
                              code: ({ node, className, children, ...props }: any) => {
                                const isInline = !className;
                                return isInline ? (
                                  <code
                                    className="bg-apple-gray-200 px-1.5 py-0.5 rounded text-sm text-apple-gray-900 font-mono"
                                    {...props}
                                  >
                                    {children}
                                  </code>
                                ) : (
                                  <code
                                    className="block bg-apple-gray-900 text-white p-3 rounded-apple my-2 text-sm overflow-x-auto font-mono"
                                    {...props}
                                  >
                                    {children}
                                  </code>
                                );
                              },
                              strong: ({ node, ...props }) => (
                                <strong className="font-semibold text-apple-gray-900" {...props} />
                              ),
                            }}
                          >
                            {message.content}
                          </ReactMarkdown>
                        </div>
                      ) : (
                        <p className="text-base whitespace-pre-wrap">{message.content}</p>
                      )}
                    </div>
                  </motion.div>
                ))
              )}

              {loading && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="flex justify-start"
                >
                  <div className="bg-apple-gray-100 rounded-apple-lg px-5 py-3">
                    <Loader2 className="h-5 w-5 animate-spin text-apple-gray-600" />
                  </div>
                </motion.div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* Input Area */}
            <div className="border-t border-apple-gray-200 px-6 py-4 flex-shrink-0">
              <div className="flex gap-3">
                <AppleInput
                  type="text"
                  value={input}
                  onChange={setInput}
                  onEnter={handleSend}
                  placeholder="Ask a question..."
                  disabled={loading || initializing}
                  className="flex-1"
                />
                <AppleButton
                  variant="primary"
                  size="md"
                  onClick={handleSend}
                  disabled={!input.trim() || loading || initializing}
                >
                  <Send className="w-5 h-5" />
                </AppleButton>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
