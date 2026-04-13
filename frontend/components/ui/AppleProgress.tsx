'use client';

import { motion } from 'framer-motion';
import { appleTransitions } from '@/lib/animations';

interface AppleProgressProps {
  value?: number; // 0-100
  status?: 'idle' | 'processing' | 'completed' | 'error';
  message?: string;
  animated?: boolean;
  showPercentage?: boolean;
}

export function AppleProgress({
  value = 0,
  status = 'processing',
  message,
  animated = true,
  showPercentage = true,
}: AppleProgressProps) {
  // Status colors
  const statusColors = {
    idle: 'bg-apple-gray-300',
    processing: 'bg-apple-blue-500',
    completed: 'bg-green-500',
    error: 'bg-red-500',
  };

  // Status icons
  const statusIcons = {
    idle: null,
    processing: (
      <motion.div
        className="w-5 h-5 border-2 border-apple-blue-500 border-t-transparent rounded-full"
        animate={{ rotate: 360 }}
        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
      />
    ),
    completed: (
      <svg className="w-5 h-5 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
      </svg>
    ),
    error: (
      <svg className="w-5 h-5 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
      </svg>
    ),
  };

  const clampedValue = Math.min(100, Math.max(0, value));

  return (
    <div className="w-full space-y-3">
      {/* Progress bar */}
      <div className="relative w-full h-2 bg-apple-gray-200 rounded-full overflow-hidden">
        <motion.div
          className={`h-full ${statusColors[status]} rounded-full`}
          initial={{ width: 0 }}
          animate={{ width: `${clampedValue}%` }}
          transition={animated ? appleTransitions.smooth : { duration: 0 }}
        />
      </div>

      {/* Status and message */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {statusIcons[status]}
          {message && (
            <span className="text-sm text-apple-gray-700">{message}</span>
          )}
        </div>
        {showPercentage && (
          <span className="text-sm font-medium text-apple-gray-900">
            {Math.round(clampedValue)}%
          </span>
        )}
      </div>
    </div>
  );
}