'use client';

import { motion } from 'framer-motion';
import { useState, DragEvent, ChangeEvent, useRef } from 'react';
import { appleTransitions } from '@/lib/animations';

interface AppleDropzoneProps {
  onDrop: (file: File) => void;
  accept?: string;
  maxSize?: number; // in bytes
  disabled?: boolean;
}

export function AppleDropzone({
  onDrop,
  accept = '.pdf,.ppt,.pptx,.doc,.docx',
  maxSize = 100 * 1024 * 1024, // 100MB default
  disabled = false,
}: AppleDropzoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (!disabled) {
      setIsDragging(true);
    }
  };

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const validateFile = (file: File): string | null => {
    if (maxSize && file.size > maxSize) {
      return `File size exceeds ${Math.round(maxSize / 1024 / 1024)}MB limit`;
    }

    if (accept) {
      const extensions = accept.split(',').map(ext => ext.trim());
      const fileExt = '.' + file.name.split('.').pop()?.toLowerCase();
      if (!extensions.includes(fileExt)) {
        return `File type not supported. Accepted: ${accept}`;
      }
    }

    return null;
  };

  const handleFile = (file: File) => {
    const validationError = validateFile(file);
    if (validationError) {
      setError(validationError);
      return;
    }

    setError(null);
    onDrop(file);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);

    if (disabled) return;

    const files = Array.from(e.dataTransfer.files);
    if (files.length > 0) {
      handleFile(files[0]);
    }
  };

  const handleFileInput = (e: ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      handleFile(files[0]);
    }
  };

  const handleClick = () => {
    if (!disabled && fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  return (
    <div className="w-full">
      <motion.div
        className={`
          relative
          border-2
          border-dashed
          rounded-2xl
          p-12
          text-center
          transition-all
          duration-[var(--apple-duration)]
          ease-[var(--apple-transition)]
          cursor-pointer
          ${isDragging ? 'border-apple-blue-500 bg-apple-blue-50' : 'border-apple-gray-300 bg-apple-gray-50'}
          ${disabled ? 'opacity-50 cursor-not-allowed' : 'hover:border-apple-blue-400 hover:bg-apple-blue-50/50'}
        `.trim().replace(/\s+/g, ' ')}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={handleClick}
        whileHover={disabled ? {} : { scale: 1.01 }}
        transition={appleTransitions.quick}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept={accept}
          onChange={handleFileInput}
          disabled={disabled}
          className="hidden"
        />

        {/* Upload icon */}
        <div className="mb-4 flex justify-center">
          <svg
            className={`w-16 h-16 ${isDragging ? 'text-apple-blue-500' : 'text-apple-gray-400'}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
            />
          </svg>
        </div>

        {/* Text */}
        <div className="space-y-2">
          <p className="text-xl font-medium text-apple-gray-900">
            {isDragging ? 'Drop your file here' : 'Drag and drop your file'}
          </p>
          <p className="text-sm text-apple-gray-600">
            or click to browse
          </p>
          <p className="text-xs text-apple-gray-500">
            Accepted: {accept} • Max size: {Math.round(maxSize / 1024 / 1024)}MB
          </p>
        </div>
      </motion.div>

      {/* Error message */}
      {error && (
        <motion.div
          className="mt-4 p-4 bg-red-50 border border-red-200 rounded-xl"
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={appleTransitions.quick}
        >
          <p className="text-sm text-red-600">{error}</p>
        </motion.div>
      )}
    </div>
  );
}