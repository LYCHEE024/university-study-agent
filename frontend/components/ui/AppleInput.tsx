'use client';

import { motion } from 'framer-motion';
import { ReactNode, KeyboardEvent } from 'react';

interface AppleInputProps {
  type?: 'text' | 'search' | 'email' | 'password' | 'number';
  placeholder?: string;
  value: string;
  onChange: (value: string) => void;
  onEnter?: () => void;
  icon?: ReactNode;
  disabled?: boolean;
  fullWidth?: boolean;
  className?: string;
}

export function AppleInput({
  type = 'text',
  placeholder,
  value,
  onChange,
  onEnter,
  icon,
  disabled = false,
  fullWidth = false,
  className = '',
}: AppleInputProps) {
  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && onEnter) {
      onEnter();
    }
  };

  // Base styles
  const baseStyles = `
    bg-apple-gray-100
    text-apple-gray-900
    placeholder:text-apple-gray-500
    rounded-xl
    px-4
    py-3
    text-base
    border-2
    border-transparent
    focus:border-apple-blue-500
    focus:bg-white
    focus:outline-none
    transition-all
    duration-[var(--apple-duration)]
    ease-[var(--apple-transition)]
    disabled:opacity-40
    disabled:cursor-not-allowed
    ${fullWidth ? 'w-full' : ''}
    ${icon ? 'pl-12' : ''}
    ${className}
  `.trim().replace(/\s+/g, ' ');

  return (
    <div className={`relative ${fullWidth ? 'w-full' : ''}`}>
      {icon && (
        <div className="absolute left-4 top-1/2 -translate-y-1/2 text-apple-gray-500">
          {icon}
        </div>
      )}
      <motion.input
        type={type}
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        disabled={disabled}
        className={baseStyles}
        whileFocus={{ scale: 1.01 }}
      />
    </div>
  );
}