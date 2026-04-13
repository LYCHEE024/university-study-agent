"use client";

import { motion, AnimatePresence } from "framer-motion";
import { X } from "lucide-react";
import { AppleButton } from "@/components/ui/AppleButton";
import { AppleCard } from "@/components/ui/AppleCard";

interface PageSidebarProps {
  isOpen: boolean;
  onClose: () => void;
  totalPages: number;
  currentPage: number;
  onPageChange: (page: number) => void;
}

export function PageSidebar({
  isOpen,
  onClose,
  totalPages,
  currentPage,
  onPageChange,
}: PageSidebarProps) {
  const pages = Array.from({ length: totalPages }, (_, i) => i + 1);

  const handlePageClick = (page: number) => {
    onPageChange(page);
    onClose();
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

          {/* Sidebar */}
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{
              type: "spring",
              damping: 30,
              stiffness: 300,
            }}
            className="fixed right-0 top-0 h-full w-80 bg-white shadow-apple-lg z-50 flex flex-col"
          >
            {/* Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-apple-gray-200 flex-shrink-0">
              <h2 className="text-xl font-semibold text-apple-gray-900">Pages</h2>
              <AppleButton variant="ghost" size="md" onClick={onClose}>
                <X className="w-5 h-5" />
              </AppleButton>
            </div>

            {/* Page Grid */}
            <div className="flex-1 overflow-y-auto p-4 space-y-2">
              {pages.map((page) => {
                const isActive = page === currentPage;
                return (
                  <motion.div
                    key={page}
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: page * 0.01, duration: 0.2 }}
                  >
                    <AppleCard
                      hover
                      onClick={() => handlePageClick(page)}
                      className={`cursor-pointer transition-all ${
                        isActive
                          ? "ring-2 ring-apple-blue-500 bg-apple-blue-50"
                          : "hover:bg-apple-gray-50"
                      }`}
                    >
                      <div className="flex items-center gap-3 p-3">
                        <div
                          className={`w-12 h-12 rounded-apple flex items-center justify-center flex-shrink-0 ${
                            isActive
                              ? "bg-apple-blue-500 text-white"
                              : "bg-apple-gray-100 text-apple-gray-600"
                          }`}
                        >
                          <span className="text-sm font-semibold">{page}</span>
                        </div>
                        <div className="flex-1 min-w-0">
                          <p
                            className={`text-sm font-medium ${
                              isActive ? "text-apple-blue-900" : "text-apple-gray-900"
                            }`}
                          >
                            Page {page}
                          </p>
                          <p className="text-xs text-apple-gray-600 mt-0.5">
                            {page === currentPage ? "Current page" : `Go to page ${page}`}
                          </p>
                        </div>
                        {isActive && (
                          <div className="flex-shrink-0">
                            <svg
                              className="w-5 h-5 text-apple-blue-500"
                              fill="currentColor"
                              viewBox="0 0 20 20"
                            >
                              <path
                                fillRule="evenodd"
                                d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                                clipRule="evenodd"
                              />
                            </svg>
                          </div>
                        )}
                      </div>
                    </AppleCard>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}