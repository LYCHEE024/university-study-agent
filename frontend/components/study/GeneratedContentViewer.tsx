"use client";

import { useState, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Loader2, Info } from "lucide-react";
import { api } from "@/lib/api";

interface GeneratedContentViewerProps {
  docId: string;
  currentPage: number;
  onTextSelect: (text: string) => void;
  fontSize?: number; // percentage, 100 = normal
  uploadId?: string;
  onMaxGeneratedPage?: (page: number) => void;
}

export function GeneratedContentViewer({
  docId,
  currentPage,
  onTextSelect,
  fontSize = 100,
  uploadId,
  onMaxGeneratedPage,
}: GeneratedContentViewerProps) {
  const [fullContent, setFullContent] = useState<string>("");
  const [pageContent, setPageContent] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [firstPageWithContent, setFirstPageWithContent] = useState<number>(1);
  const [hasPrerequisites, setHasPrerequisites] = useState<boolean>(false);
  const [maxGeneratedPage, setMaxGeneratedPage] = useState<number>(0);

  // Fetch full document content once
  useEffect(() => {
    const fetchContent = async () => {
      try {
        setLoading(true);
        setError(null);
        const data = await api.getDocument(docId);
        setFullContent(data.content);

        // Find the first page with detailed content
        const pageMatch = data.content.match(/## Page (\d+):/);
        if (pageMatch) {
          const firstPage = parseInt(pageMatch[1]);
          setFirstPageWithContent(firstPage);

          // Check if there's content before the first page (prerequisites)
          const beforeFirstPage = data.content.substring(0, data.content.indexOf(`## Page ${firstPage}:`));
          const hasContent = beforeFirstPage.trim().length > 100;
          setHasPrerequisites(hasContent && firstPage > 1);
        } else {
          setFirstPageWithContent(1);
          setHasPrerequisites(false);
        }

        // Find the max generated page number
        const allPageMatches = data.content.match(/## Page (\d+):/g);
        if (allPageMatches) {
          const pageNumbers = allPageMatches.map((m: string) => {
            const num = m.match(/\d+/);
            return num ? parseInt(num[0]) : 0;
          });
          const maxPage = Math.max(...pageNumbers);
          setMaxGeneratedPage(maxPage);
          if (onMaxGeneratedPage) onMaxGeneratedPage(maxPage);
        }
      } catch (err) {
        console.error("Error fetching document:", err);
        setError(err instanceof Error ? err.message : "Failed to load content");
      } finally {
        setLoading(false);
      }
    };

    fetchContent();
  }, [docId]);

  // Extract content for current page
  useEffect(() => {
    if (!fullContent) return;

    const pagePattern = new RegExp(
      `## Page ${currentPage}:([\\s\\S]*?)(?=## Page \\d+:|$)`,
      "i"
    );
    const match = fullContent.match(pagePattern);

    if (match) {
      setPageContent(`## Page ${currentPage}:${match[1]}`);
    } else {
      if (currentPage < firstPageWithContent) {
        const beforePattern = new RegExp(
          `([\\s\\S]*?)(?=## Page ${firstPageWithContent}:|$)`,
          "i"
        );
        const beforeMatch = fullContent.match(beforePattern);
        setPageContent(beforeMatch ? beforeMatch[1] : "");
      } else if (maxGeneratedPage > 0 && currentPage > maxGeneratedPage) {
        // This is a locked page beyond generated content - paywall handled in render
        setPageContent("");
      } else {
        setPageContent("This page does not have detailed explanations.");
      }
    }
  }, [fullContent, currentPage, firstPageWithContent, maxGeneratedPage]);

  if (loading) {
    return (
      <div style={{
        height: '100%',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#ffffff',
      }}>
        <div style={{ textAlign: 'center' }}>
          <Loader2 style={{ width: 32, height: 32, color: '#fbbf24', margin: '0 auto 8px' }} className="animate-spin" />
          <p style={{ fontSize: '14px', color: '#64748b' }}>Loading magic learning content...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{
        height: '100%',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#ffffff',
        padding: '16px',
      }}>
        <div style={{ textAlign: 'center' }}>
          <p style={{ color: '#ef4444', fontWeight: 600, marginBottom: '8px' }}>Error Loading Content</p>
          <p style={{ fontSize: '14px', color: '#64748b' }}>{error}</p>
        </div>
      </div>
    );
  }

  if (!fullContent) {
    return (
      <div style={{
        height: '100%',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#ffffff',
        padding: '16px',
      }}>
        <p style={{ color: '#94a3b8' }}>No content available</p>
      </div>
    );
  }

  const isPrerequisitePage = currentPage < firstPageWithContent && hasPrerequisites;
  const isLockedPage = maxGeneratedPage > 0 && currentPage > maxGeneratedPage && !pageContent;

  const handleTextSelection = () => {
    const selection = window.getSelection();
    const selectedText = selection?.toString().trim();
    if (selectedText && selectedText.length > 0) {
      onTextSelect(selectedText);
    }
  };

  return (
    <div style={{
      height: '100%',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#ffffff',
    }}>
      {/* Info banner */}
      {isPrerequisitePage && (
        <div style={{
          backgroundColor: '#fef3c7',
          borderBottom: '1px solid #fcd34d',
          padding: '12px 16px',
          display: 'flex',
          alignItems: 'flex-start',
          gap: '12px',
          flexShrink: 0,
        }}>
          <Info style={{ width: 18, height: 18, color: '#f59e0b', flexShrink: 0, marginTop: 2 }} />
          <div style={{ fontSize: '13px', color: '#92400e' }}>
            <strong>Note:</strong> Pages 1-{firstPageWithContent - 1} show prerequisites and foundation concepts.
            Detailed explanations start from <strong>Page {firstPageWithContent}</strong>.
          </div>
        </div>
      )}

      {/* Paywall section for locked pages */}
      {isLockedPage && (
        <div style={{
          flex: 1,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '40px 24px',
        }}>
          <div style={{
            maxWidth: '420px',
            width: '100%',
            textAlign: 'center',
          }}>
            {/* Lock icon */}
            <div style={{ marginBottom: '20px' }}>
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ margin: '0 auto' }}>
                <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                <path d="M7 11V7a5 5 0 0 1 10 0v4" />
              </svg>
            </div>

            <h3 style={{ fontSize: '18px', fontWeight: 700, color: '#1e293b', marginBottom: '8px' }}>
              免费版仅包含前{maxGeneratedPage}页
            </h3>
            <p style={{ fontSize: '14px', color: '#64748b', marginBottom: '24px' }}>
              扫码充值解锁完整内容，充值后重新生成即可获得全部页面
            </p>

            {/* QR Code section */}
            <div style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '16px',
              padding: '16px 20px',
              backgroundColor: '#fffbeb',
              border: '1px solid #fcd34d',
              borderRadius: '12px',
              textAlign: 'left',
              marginBottom: '20px',
            }}>
              <img
                src="/images/alipay-qr.png"
                alt="Alipay QR Code"
                style={{ width: '120px', height: '120px', borderRadius: '8px', background: '#fff', padding: '4px' }}
              />
              <div>
                <p style={{ color: '#92400e', fontWeight: 700, fontSize: '15px', margin: '0 0 6px 0' }}>
                  用支付宝扫码充值
                </p>
                <p style={{ color: '#78350f', fontSize: '14px', margin: '0 0 4px 0', fontWeight: 600 }}>
                  ¥39.9 = 100页
                </p>
                <p style={{ color: '#92400e', fontSize: '12px', margin: 0, opacity: 0.8 }}>
                  备注填写注册邮箱
                </p>
              </div>
            </div>

            {/* Continue generation button */}
            {uploadId && (
              <div>
                <a
                  href={`/generate/${uploadId}`}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '12px 28px',
                    background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                    color: '#1e293b',
                    fontSize: '15px',
                    fontWeight: 700,
                    borderRadius: '10px',
                    textDecoration: 'none',
                    transition: 'transform 0.2s',
                  }}
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
                    <circle cx="12" cy="13" r="4" />
                  </svg>
                  充值后继续生成
                </a>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Content area */}
      {!isLockedPage && (
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          backgroundColor: '#ffffff',
        }}
        onMouseUp={handleTextSelection}
      >
        <div style={{
          maxWidth: '720px',
          margin: '0 auto',
          padding: '32px 40px',
          fontSize: `${fontSize}%`,
        }}>
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              // Page headings (H2)
              h2: ({ node, children, ...props }) => (
                <h2
                  style={{
                    fontSize: '1.5em',
                    fontWeight: 700,
                    color: '#1e293b',
                    marginTop: '0',
                    marginBottom: '24px',
                    paddingBottom: '12px',
                    borderBottom: '2px solid #fbbf24',
                    lineHeight: 1.3,
                  }}
                  {...props}
                >
                  {children}
                </h2>
              ),
              // Subheadings (H3)
              h3: ({ node, children, ...props }) => (
                <h3
                  style={{
                    fontSize: '1.25em',
                    fontWeight: 700,
                    color: '#334155',
                    marginTop: '32px',
                    marginBottom: '16px',
                    lineHeight: 1.4,
                  }}
                  {...props}
                >
                  {children}
                </h3>
              ),
              // Sub-subheadings (H4)
              h4: ({ node, children, ...props }) => (
                <h4
                  style={{
                    fontSize: '1.1em',
                    fontWeight: 700,
                    color: '#475569',
                    marginTop: '24px',
                    marginBottom: '12px',
                    lineHeight: 1.4,
                  }}
                  {...props}
                >
                  {children}
                </h4>
              ),
              h5: ({ node, children, ...props }) => (
                <h5
                  style={{
                    fontSize: '1em',
                    fontWeight: 700,
                    color: '#64748b',
                    marginTop: '20px',
                    marginBottom: '10px',
                  }}
                  {...props}
                >
                  {children}
                </h5>
              ),
              h6: ({ node, children, ...props }) => (
                <h6
                  style={{
                    fontSize: '0.95em',
                    fontWeight: 600,
                    color: '#64748b',
                    marginTop: '16px',
                    marginBottom: '8px',
                  }}
                  {...props}
                >
                  {children}
                </h6>
              ),
              // Paragraphs - Clear spacing
              p: ({ node, children, ...props }) => {
                const text = children?.toString() || '';
                const isAnalogy =
                  text.includes('就像') ||
                  text.includes('类似于') ||
                  text.includes('比如') ||
                  text.includes('类比') ||
                  text.includes("It's like") ||
                  text.includes('Similar to');

                return (
                  <p
                    style={{
                      fontSize: '1em',
                      lineHeight: 1.8,
                      color: '#374151',
                      marginBottom: '20px',
                      ...(isAnalogy ? {
                        backgroundColor: '#fef3c7',
                        borderLeft: '3px solid #f59e0b',
                        paddingLeft: '16px',
                        paddingTop: '12px',
                        paddingBottom: '12px',
                        paddingRight: '12px',
                        borderRadius: '0 6px 6px 0',
                      } : {}),
                    }}
                    {...props}
                  >
                    {children}
                  </p>
                );
              },
              strong: ({ node, children, ...props }) => (
                <strong style={{ fontWeight: 700, color: '#1e293b' }} {...props}>
                  {children}
                </strong>
              ),
              em: ({ node, children, ...props }) => (
                <em style={{ fontStyle: 'italic', color: '#475569' }} {...props}>
                  {children}
                </em>
              ),
              // Code blocks
              code: ({ node, className, children, ...props }: any) => {
                const isInline = !className;
                if (isInline) {
                  return (
                    <code
                      style={{
                        padding: '2px 6px',
                        backgroundColor: '#f1f5f9',
                        color: '#1e293b',
                        borderRadius: '4px',
                        fontFamily: 'monospace',
                        fontSize: '0.9em',
                      }}
                      {...props}
                    >
                      {children}
                    </code>
                  );
                }
                return (
                  <code
                    style={{
                      display: 'block',
                      backgroundColor: '#1e293b',
                      color: '#e2e8f0',
                      padding: '16px',
                      borderRadius: '8px',
                      overflowX: 'auto',
                      fontSize: '0.9em',
                      fontFamily: 'monospace',
                      marginTop: '16px',
                      marginBottom: '16px',
                      lineHeight: 1.6,
                    }}
                    {...props}
                  >
                    {children}
                  </code>
                );
              },
              // Lists
              ul: ({ node, children, ...props }) => (
                <ul
                  style={{
                    marginTop: '16px',
                    marginBottom: '20px',
                    marginLeft: '24px',
                    listStyleType: 'disc',
                  }}
                  {...props}
                >
                  {children}
                </ul>
              ),
              ol: ({ node, children, ...props }) => (
                <ol
                  style={{
                    marginTop: '16px',
                    marginBottom: '20px',
                    marginLeft: '24px',
                    listStyleType: 'decimal',
                  }}
                  {...props}
                >
                  {children}
                </ol>
              ),
              li: ({ node, children, ...props }) => (
                <li
                  style={{
                    fontSize: '1em',
                    lineHeight: 1.8,
                    color: '#374151',
                    marginBottom: '8px',
                    paddingLeft: '4px',
                  }}
                  {...props}
                >
                  {children}
                </li>
              ),
              // Blockquotes
              blockquote: ({ node, children, ...props }) => (
                <blockquote
                  style={{
                    borderLeft: '4px solid #cbd5e1',
                    paddingLeft: '20px',
                    paddingTop: '12px',
                    paddingBottom: '12px',
                    marginTop: '20px',
                    marginBottom: '20px',
                    fontStyle: 'italic',
                    color: '#64748b',
                    backgroundColor: '#f8fafc',
                    borderRadius: '0 8px 8px 0',
                  }}
                  {...props}
                >
                  {children}
                </blockquote>
              ),
              // Tables
              table: ({ node, children, ...props }) => (
                <div style={{
                  overflowX: 'auto',
                  marginTop: '20px',
                  marginBottom: '20px',
                  borderRadius: '8px',
                  border: '1px solid #e2e8f0',
                }}>
                  <table
                    style={{
                      minWidth: '100%',
                      borderCollapse: 'collapse',
                    }}
                    {...props}
                  >
                    {children}
                  </table>
                </div>
              ),
              thead: ({ node, children, ...props }) => (
                <thead style={{ backgroundColor: '#f8fafc' }} {...props}>
                  {children}
                </thead>
              ),
              th: ({ node, children, ...props }) => (
                <th
                  style={{
                    padding: '12px 16px',
                    textAlign: 'left',
                    fontSize: '0.9em',
                    fontWeight: 600,
                    color: '#1e293b',
                    borderBottom: '2px solid #e2e8f0',
                  }}
                  {...props}
                >
                  {children}
                </th>
              ),
              tbody: ({ node, children, ...props }) => (
                <tbody {...props}>{children}</tbody>
              ),
              tr: ({ node, children, ...props }) => (
                <tr style={{ borderBottom: '1px solid #e2e8f0' }} {...props}>
                  {children}
                </tr>
              ),
              td: ({ node, children, ...props }) => (
                <td
                  style={{
                    padding: '12px 16px',
                    fontSize: '0.95em',
                    color: '#475569',
                  }}
                  {...props}
                >
                  {children}
                </td>
              ),
              hr: ({ node, ...props }) => (
                <hr
                  style={{
                    marginTop: '32px',
                    marginBottom: '32px',
                    border: 'none',
                    borderTop: '2px solid #e2e8f0',
                  }}
                  {...props}
                />
              ),
              a: ({ node, children, ...props }) => (
                <a
                  style={{
                    color: '#f59e0b',
                    textDecoration: 'underline',
                    fontWeight: 500,
                  }}
                  {...props}
                >
                  {children}
                </a>
              ),
            }}
          >
            {pageContent}
          </ReactMarkdown>
        </div>
      </div>
      )}
    </div>
  );
}
