'use client';

import { motion, AnimatePresence } from 'framer-motion';
import { ReactNode, useEffect } from 'react';
import { appleTransitions } from '@/lib/animations';

interface AppleSidebarProps {
  isOpen: boolean;
  onClose: () => void;
  children: ReactNode;
  side?: 'left' | 'right';
  title?: string;
  width?: string;
}

export function AppleSidebar({
  isOpen,
  onClose,
  children,
  side = 'right',
  title,
  width = 'w-96',
}: AppleSidebarProps) {
  // Prevent body scroll when sidebar is open
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }
    return () => {
      document.body.style.overflow = 'unset';
    };
  }, [isOpen]);

  const sidebarVariants = {
    hidden: { x: side === 'right' ? '100%' : '-100%' },
    visible: { x: 0 },
    exit: { x: side === 'right' ? '100%' : '-100%' },
  };

  const overlayVariants = {
    hidden: { opacity: 0 },
    visible: { opacity: 1 },
    exit: { opacity: 0 },
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            className="fixed inset-0 bg-black/40 backdrop-blur-sm z-40"
            variants={overlayVariants}
            initial="hidden"
            animate="visible"
            exit="exit"
            transition={appleTransitions.quick}
            onClick={onClose}
          />

          {/* Sidebar */}
          <motion.div
            className={`
              fixed
              top-0
              ${side === 'right' ? 'right-0' : 'left-0'}
              h-full
              ${width}
              bg-white
              shadow-apple-lg
              z-50
              flex
              flex-col
            `.trim().replace(/\s+/g, ' ')}
            variants={sidebarVariants}
            initial="hidden"
            animate="visible"
            exit="exit"
            transition={appleTransitions.spring}
          >
            {/* Header */}
            {title && (
              <div className="flex items-center justify-between px-6 py-4 border-b border-apple-gray-200">
                <h2 className="text-2xl font-semibold text-apple-gray-900">{title}</h2>
                <button
                  onClick={onClose}
                  className="text-apple-gray-500 hover:text-apple-gray-900 transition-colors"
                >
                  <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
            )}

            {/* Content */}
            <div className="flex-1 overflow-y-auto p-6">
              {children}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}