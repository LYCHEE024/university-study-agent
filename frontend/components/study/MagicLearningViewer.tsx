"use client";

import { useState, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import { motion } from "framer-motion";
import { Loader2, Info } from "lucide-react";
import { api } from "@/lib/api";
import { slideUp } from "@/lib/animations";

interface MagicLearningViewerProps {
  docId: string;
  currentPage: number;
  onTextSelect: (text: string) => void;
}

export function MagicLearningViewer({
  docId,
  currentPage,
  onTextSelect,
}: MagicLearningViewerProps) {
  const [fullContent, setFullContent] = useState<string>("");
  const [pageContent, setPageContent] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [firstPageWithContent, setFirstPageWithContent] = useState<number>(1);
  const [hasPrerequisites, setHasPrerequisites] = useState<boolean>(false);

  // Fetch full document content once (UNCHANGED BUSINESS LOGIC)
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
          const beforeFirstPage = data.content.substring(
            0,
            data.content.indexOf(`## Page ${firstPage}:`)
          );
          const hasContent = beforeFirstPage.trim().length > 100;
          setHasPrerequisites(hasContent && firstPage > 1);
        } else {
          setFirstPageWithContent(1);
          setHasPrerequisites(false);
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

  // Extract content for current page (UNCHANGED BUSINESS LOGIC)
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
      } else {
        setPageContent("This page does not have detailed explanations.");
      }
    }
  }, [fullContent, currentPage, firstPageWithContent]);

  // Handle text selection (UNCHANGED BUSINESS LOGIC)
  const handleTextSelection = () => {
    const selection = window.getSelection();
    const selectedText = selection?.toString().trim();

    if (selectedText && selectedText.length > 0) {
      console.log("Text selected:", selectedText);
      onTextSelect(selectedText);
    }
  };

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center bg-white">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="text-center"
        >
          <Loader2 className="h-10 w-10 animate-spin text-apple-blue-500 mx-auto mb-3" />
          <p className="text-base text-apple-gray-600">Loading magic learning content...</p>
        </motion.div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="h-full flex items-center justify-center bg-white p-6">
        <div className="text-center max-w-md">
          <p className="text-lg font-semibold text-red-600 mb-2">Error Loading Content</p>
          <p className="text-sm text-apple-gray-600">{error}</p>
        </div>
      </div>
    );
  }

  if (!fullContent) {
    return (
      <div className="h-full flex items-center justify-center bg-white p-6">
        <p className="text-apple-gray-500">No content available</p>
      </div>
    );
  }

  const isPrerequisitePage = currentPage < firstPageWithContent && hasPrerequisites;

  return (
    <motion.div
      {...slideUp}
      className="h-full flex flex-col bg-white"
    >
      {/* Info banner for prerequisite pages */}
      {isPrerequisitePage && (
        <div className="bg-apple-blue-50 border-b border-apple-blue-200 px-6 py-4 flex items-start gap-3 flex-shrink-0">
          <Info className="h-5 w-5 text-apple-blue-500 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-apple-blue-900">
            <strong>Note:</strong> Pages 1-{firstPageWithContent - 1} show prerequisites and
            foundation concepts. Detailed page-by-page explanations start from{" "}
            <strong>Page {firstPageWithContent}</strong>.
          </div>
        </div>
      )}

      {/* Content area - Apple-styled with generous spacing */}
      <div
        className="flex-1 overflow-auto bg-white"
        onMouseUp={handleTextSelection}
      >
        <div className="max-w-4xl mx-auto px-12 py-16">
          <ReactMarkdown
            remarkPlugins={[remarkGfm, remarkMath]}
            rehypePlugins={[rehypeKatex]}
            components={{
              // Page headings (H2) - Apple-style large and bold
              h2: ({ node, children, ...props }) => (
                <h2
                  className="text-5xl font-semibold text-apple-gray-900 mt-20 mb-8 first:mt-0 leading-tight tracking-tight"
                  {...props}
                >
                  {children}
                </h2>
              ),
              // Subheadings (H3)
              h3: ({ node, children, ...props }) => (
                <h3
                  className="text-3xl font-semibold text-apple-gray-900 mt-16 mb-6"
                  {...props}
                >
                  {children}
                </h3>
              ),
              // Sub-subheadings (H4)
              h4: ({ node, children, ...props }) => (
                <h4
                  className="text-2xl font-semibold text-apple-gray-800 mt-12 mb-4"
                  {...props}
                >
                  {children}
                </h4>
              ),
              // H5 and H6
              h5: ({ node, children, ...props }) => (
                <h5
                  className="text-xl font-semibold text-apple-gray-800 mt-8 mb-3"
                  {...props}
                >
                  {children}
                </h5>
              ),
              h6: ({ node, children, ...props }) => (
                <h6
                  className="text-lg font-semibold text-apple-gray-700 mt-6 mb-2"
                  {...props}
                >
                  {children}
                </h6>
              ),
              // Paragraphs - Large, readable, generous line height
              p: ({ node, children, ...props }) => {
                const text = children?.toString() || "";
                const isAnalogy =
                  text.includes("就像") ||
                  text.includes("类似于") ||
                  text.includes("比如") ||
                  text.includes("例如") ||
                  text.includes("类比") ||
                  text.includes("It's like") ||
                  text.includes("Similar to") ||
                  text.includes("For example");

                return (
                  <p
                    className={`text-xl leading-relaxed text-apple-gray-700 mb-6 ${
                      isAnalogy
                        ? "bg-orange-50 border-l-4 border-orange-400 pl-6 py-4 rounded-r-apple"
                        : ""
                    }`}
                    {...props}
                  >
                    {children}
                  </p>
                );
              },
              // Strong/Bold text
              strong: ({ node, children, ...props }) => (
                <strong className="font-semibold text-apple-gray-900" {...props}>
                  {children}
                </strong>
              ),
              // Emphasis/Italic text
              em: ({ node, children, ...props }) => (
                <em className="italic text-apple-gray-600" {...props}>
                  {children}
                </em>
              ),
              // Code blocks - Apple-style with subtle background
              code: ({ node, className, children, ...props }: any) => {
                const isInline = !className;
                if (isInline) {
                  return (
                    <code
                      className="px-2 py-1 bg-apple-gray-100 text-apple-gray-800 rounded-md font-mono text-base"
                      {...props}
                    >
                      {children}
                    </code>
                  );
                }
                return (
                  <code
                    className="block bg-apple-gray-900 text-white p-6 rounded-apple-lg overflow-x-auto text-base font-mono my-8 leading-7 shadow-apple"
                    {...props}
                  >
                    {children}
                  </code>
                );
              },
              // Unordered lists
              ul: ({ node, children, ...props }) => (
                <ul
                  className="space-y-3 my-6 ml-8 list-disc marker:text-apple-gray-400"
                  {...props}
                >
                  {children}
                </ul>
              ),
              // Ordered lists
              ol: ({ node, children, ...props }) => (
                <ol
                  className="space-y-3 my-6 ml-8 list-decimal marker:text-apple-gray-600 marker:font-medium"
                  {...props}
                >
                  {children}
                </ol>
              ),
              // List items
              li: ({ node, children, ...props }) => (
                <li className="text-xl leading-relaxed text-apple-gray-700 pl-2" {...props}>
                  {children}
                </li>
              ),
              // Blockquotes - Apple-style elegant
              blockquote: ({ node, children, ...props }) => (
                <blockquote
                  className="border-l-4 border-apple-gray-300 pl-6 pr-4 py-4 my-8 text-xl italic text-apple-gray-600 bg-apple-gray-50 rounded-r-apple"
                  {...props}
                >
                  {children}
                </blockquote>
              ),
              // Tables - Apple-style clean
              table: ({ node, children, ...props }) => (
                <div className="overflow-x-auto my-8 rounded-apple-lg border border-apple-gray-200 shadow-apple">
                  <table className="min-w-full divide-y divide-apple-gray-200" {...props}>
                    {children}
                  </table>
                </div>
              ),
              thead: ({ node, children, ...props }) => (
                <thead className="bg-apple-gray-50" {...props}>
                  {children}
                </thead>
              ),
              th: ({ node, children, ...props }) => (
                <th
                  className="px-6 py-4 text-left text-base font-semibold text-apple-gray-900"
                  {...props}
                >
                  {children}
                </th>
              ),
              tbody: ({ node, children, ...props }) => (
                <tbody className="bg-white divide-y divide-apple-gray-200" {...props}>
                  {children}
                </tbody>
              ),
              tr: ({ node, children, ...props }) => (
                <tr className="hover:bg-apple-gray-50 transition-colors" {...props}>
                  {children}
                </tr>
              ),
              td: ({ node, children, ...props }) => (
                <td className="px-6 py-4 text-base text-apple-gray-700" {...props}>
                  {children}
                </td>
              ),
              // Horizontal rules
              hr: ({ node, ...props }) => (
                <hr className="my-12 border-t border-apple-gray-200" {...props} />
              ),
              // Links - Apple blue
              a: ({ node, children, ...props }) => (
                <a
                  className="text-apple-blue-500 hover:text-apple-blue-600 underline decoration-apple-blue-300 hover:decoration-apple-blue-500 transition-colors font-medium"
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
    </motion.div>
  );
}
