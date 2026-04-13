"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, ChevronLeft, ChevronRight, Loader2 } from "lucide-react";
import { AppleButton } from "@/components/ui/AppleButton";
import { api } from "@/lib/api";

interface OriginalPPTModalProps {
  isOpen: boolean;
  onClose: () => void;
  docId: string;
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
}

export function OriginalPPTModal({
  isOpen,
  onClose,
  docId,
  currentPage,
  totalPages,
  onPageChange,
}: OriginalPPTModalProps) {
  const [imageUrl, setImageUrl] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Generate image URL when page changes (UNCHANGED BUSINESS LOGIC)
  useEffect(() => {
    if (!isOpen) return;

    setLoading(true);
    setError(null);

    const url = api.getPageImage(docId, currentPage);
    setImageUrl(url);

    console.log("=== IMAGE LOADING ===");
    console.log("Doc ID:", docId);
    console.log("Page:", currentPage);
    console.log("Generated URL:", url);
  }, [docId, currentPage, isOpen]);

  const handleImageLoad = () => {
    console.log("✓ Image loaded successfully:", imageUrl);
    setLoading(false);
    setError(null);
  };

  const handleImageError = (e: React.SyntheticEvent<HTMLImageElement, Event>) => {
    console.error("=== IMAGE LOAD ERROR ===");
    console.error("URL:", imageUrl);
    console.error("Doc ID:", docId);
    console.error("Page:", currentPage);
    console.error("Image src:", e.currentTarget.src);
    setLoading(false);
    setError(`Failed to load image for page ${currentPage}`);
  };

  const handlePrevPage = () => {
    if (currentPage > 1) {
      onPageChange(currentPage - 1);
    }
  };

  const handleNextPage = () => {
    if (currentPage < totalPages) {
      onPageChange(currentPage + 1);
    }
  };

  const handleKeyDown = (e: KeyboardEvent) => {
    if (!isOpen) return;

    if (e.key === "Escape") {
      onClose();
    } else if (e.key === "ArrowLeft") {
      handlePrevPage();
    } else if (e.key === "ArrowRight") {
      handleNextPage();
    }
  };

  useEffect(() => {
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, currentPage]);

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
            className="fixed inset-0 bg-black/95 z-50"
            onClick={onClose}
          />

          {/* Modal Content */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
            className="fixed inset-0 z-50 flex items-center justify-center p-8"
          >
            {/* Close Button */}
            <div className="absolute top-6 right-6">
              <AppleButton
                variant="ghost"
                size="md"
                onClick={onClose}
                className="bg-white/10 hover:bg-white/20 text-white backdrop-blur-xl"
              >
                <X className="w-5 h-5" />
              </AppleButton>
            </div>

            {/* Page Counter */}
            <div className="absolute top-6 left-1/2 transform -translate-x-1/2">
              <div className="bg-white/10 backdrop-blur-xl rounded-apple px-6 py-3">
                <span className="text-white font-medium">
                  Page {currentPage} of {totalPages}
                </span>
              </div>
            </div>

            {/* Image Container */}
            <div className="relative w-full h-full flex items-center justify-center">
              {loading && (
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="text-center">
                    <Loader2 className="h-12 w-12 animate-spin text-white mx-auto mb-4" />
                    <p className="text-white text-lg">Loading page {currentPage}...</p>
                  </div>
                </div>
              )}

              {error && !loading && (
                <div className="text-center max-w-md">
                  <p className="text-red-400 font-semibold text-lg mb-2">Failed to Load Image</p>
                  <p className="text-white/70 text-sm mb-4">{error}</p>
                  <div className="bg-white/10 backdrop-blur-xl p-4 rounded-apple">
                    <p className="text-xs font-mono text-white/60 break-all">{imageUrl}</p>
                  </div>
                </div>
              )}

              {imageUrl && (
                <img
                  key={`${docId}-${currentPage}-${imageUrl}`}
                  src={imageUrl}
                  alt={`Page ${currentPage}`}
                  onLoad={handleImageLoad}
                  onError={handleImageError}
                  className="max-w-full max-h-full object-contain shadow-apple-lg"
                  style={{ display: loading ? "none" : "block" }}
                />
              )}
            </div>

            {/* Navigation Controls */}
            <div className="absolute bottom-8 left-1/2 transform -translate-x-1/2">
              <div className="flex items-center gap-4 bg-white/10 backdrop-blur-xl rounded-apple-lg px-6 py-3">
                <AppleButton
                  variant="ghost"
                  size="md"
                  onClick={handlePrevPage}
                  disabled={currentPage === 1}
                  className="text-white hover:bg-white/20 disabled:opacity-30"
                >
                  <ChevronLeft className="w-5 h-5" />
                </AppleButton>

                <span className="text-white font-medium min-w-[100px] text-center">
                  {currentPage} / {totalPages}
                </span>

                <AppleButton
                  variant="ghost"
                  size="md"
                  onClick={handleNextPage}
                  disabled={currentPage === totalPages}
                  className="text-white hover:bg-white/20 disabled:opacity-30"
                >
                  <ChevronRight className="w-5 h-5" />
                </AppleButton>
              </div>
            </div>

            {/* Keyboard Hints */}
            <div className="absolute bottom-8 right-8">
              <div className="bg-white/10 backdrop-blur-xl rounded-apple px-4 py-2">
                <p className="text-white/60 text-xs">
                  <kbd className="bg-white/20 px-2 py-1 rounded">←</kbd>{" "}
                  <kbd className="bg-white/20 px-2 py-1 rounded">→</kbd> Navigate{" "}
                  <kbd className="bg-white/20 px-2 py-1 rounded">ESC</kbd> Close
                </p>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
