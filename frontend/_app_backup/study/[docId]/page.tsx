"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { PageNavigator } from "@/components/study/PageNavigator";
import { OriginalContentViewer } from "@/components/study/OriginalContentViewer";
import { GeneratedContentViewer } from "@/components/study/GeneratedContentViewer";
import { ChatPanel } from "@/components/chat/ChatPanel";
import { ChevronLeft } from "lucide-react";

export default function StudyPage() {
  const params = useParams();
  const router = useRouter();
  const docId = params.docId as string;
  const uploadId = docId.replace(/^(bilingual|english)-comp-/, "");

  const [currentPage, setCurrentPage] = useState(1);
  const [selectedText, setSelectedText] = useState<string | null>(null);
  const [totalPages, setTotalPages] = useState(65);

  // Debug logging
  useEffect(() => {
    console.log("=== STUDY PAGE MOUNTED ===");
    console.log("Doc ID:", docId);
    console.log("Upload ID:", uploadId);
    console.log("Initial page:", currentPage);
  }, []);

  useEffect(() => {
    console.log("=== PAGE CHANGED ===");
    console.log("New current page:", currentPage);
  }, [currentPage]);

  const handleTextSelect = (text: string) => {
    console.log("=== TEXT SELECTED ===", text);
    setSelectedText(text);
  };

  const handlePageChange = (page: number) => {
    console.log("=== PAGE CHANGE REQUESTED ===");
    console.log("From:", currentPage, "To:", page);
    setCurrentPage(page);
  };

  console.log("=== RENDER ===", "Current page:", currentPage);

  return (
    <div className="h-screen flex flex-col bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-4 py-3 flex-shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => router.push("/library")}
              className="flex items-center gap-2 text-gray-600 hover:text-gray-900"
            >
              <ChevronLeft className="w-5 h-5" />
              <span>Back to Library</span>
            </button>
            <div className="h-6 w-px bg-gray-300" />
            <h1 className="text-xl font-bold text-gray-900">
              Magic Learning Study Interface [v2.0 - NEW LAYOUT]
            </h1>
          </div>
          <div className="text-sm text-gray-600">
            Page {currentPage} of {totalPages}
          </div>
        </div>
      </header>

      {/* Main Content - 50/50 Split */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Section (50%) - 3 Horizontal Panels */}
        <div className="h-1/2 flex border-b-2 border-gray-400">
          {/* Navigation Bar (5%) */}
          <div className="w-[5%] min-w-[60px] border-r border-gray-300 bg-gray-100">
            <PageNavigator
              totalPages={totalPages}
              currentPage={currentPage}
              onPageChange={handlePageChange}
            />
          </div>

          {/* Magic Learning Content (65%) */}
          <div className="w-[65%] border-r border-gray-300 flex flex-col">
            <div className="bg-blue-50 border-b border-blue-200 px-4 py-2 flex-shrink-0">
              <h2 className="text-sm font-semibold text-blue-900">
                📚 Magic Learning Content (Page: {currentPage})
              </h2>
            </div>
            <div className="flex-1 overflow-hidden">
              <GeneratedContentViewer
                docId={docId}
                currentPage={currentPage}
                onTextSelect={handleTextSelect}
              />
            </div>
          </div>

          {/* Magic Tutor Chat (30%) */}
          <div className="w-[30%] flex flex-col">
            <div className="bg-green-50 border-b border-green-200 px-4 py-2 flex-shrink-0">
              <h2 className="text-sm font-semibold text-green-900">
                🤖 Magic Tutor
              </h2>
            </div>
            <div className="flex-1 overflow-hidden">
              <ChatPanel
                docId={docId}
                uploadId={uploadId}
                selectedText={selectedText}
                currentPage={currentPage}
              />
            </div>
          </div>
        </div>

        {/* Bottom Section (50%) - Original PPT/PDF */}
        <div className="h-1/2 flex flex-col">
          <div className="bg-purple-50 border-b border-purple-200 px-4 py-2 flex-shrink-0">
            <h2 className="text-sm font-semibold text-purple-900">
              📄 Original Content (Page {currentPage})
            </h2>
          </div>
          <div className="flex-1 overflow-hidden">
            <OriginalContentViewer docId={docId} currentPage={currentPage} />
          </div>
        </div>
      </div>
    </div>
  );
}
