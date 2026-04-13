'use client';

import { motion } from 'framer-motion';
import { ReactNode } from 'react';
import { appleTransitions } from '@/lib/animations';

interface AppleCardProps {
  children: ReactNode;
  hover?: boolean;
  onClick?: () => void;
  className?: string;
  padding?: 'none' | 'sm' | 'md' | 'lg';
}

export function AppleCard({
  children,
  hover = false,
  onClick,
  className = '',
  padding = 'md',
}: AppleCardProps) {
  // Padding styles
  const paddingStyles = {
    none: '',
    sm: 'p-4',
    md: 'p-6',
    lg: 'p-8',
  };

  // Base styles
  const baseStyles = `
    bg-white
    rounded-2xl
    shadow-apple
    transition-all
    duration-[var(--apple-duration)]
    ease-[var(--apple-transition)]
    ${paddingStyles[padding]}
    ${onClick ? 'cursor-pointer' : ''}
    ${className}
  `.trim().replace(/\s+/g, ' ');

  const hoverAnimation = hover ? {
    y: -4,
    boxShadow: '0 12px 24px rgba(0, 0, 0, 0.12)',
  } : {};

  return (
    <motion.div
      className={baseStyles}
      onClick={onClick}
      whileHover={hover ? hoverAnimation : {}}
      transition={appleTransitions.smooth}
    >
      {children}
    </motion.div>
  );
}