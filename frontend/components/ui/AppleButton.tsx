'use client';

import { motion } from 'framer-motion';
import { ReactNode } from 'react';
import { appleTransitions } from '@/lib/animations';

interface AppleButtonProps {
  variant?: 'primary' | 'secondary' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  icon?: ReactNode;
  fullWidth?: boolean;
  type?: 'button' | 'submit' | 'reset';
  className?: string;
}

export function AppleButton({
  variant = 'primary',
  size = 'md',
  children,
  onClick,
  disabled = false,
  icon,
  fullWidth = false,
  type = 'button',
  className = '',
}: AppleButtonProps) {
  // Variant styles
  const variantStyles = {
    primary: 'bg-apple-blue-500 text-white hover:bg-apple-blue-600 active:bg-apple-blue-700',
    secondary: 'bg-apple-gray-100 text-apple-gray-900 hover:bg-apple-gray-200 active:bg-apple-gray-300',
    ghost: 'bg-transparent text-apple-blue-500 hover:bg-apple-gray-100 active:bg-apple-gray-200',
  };

  // Size styles
  const sizeStyles = {
    sm: 'px-4 py-2 text-sm rounded-lg',
    md: 'px-6 py-3 text-base rounded-xl',
    lg: 'px-8 py-4 text-lg rounded-2xl',
  };

  // Disabled styles
  const disabledStyles = 'opacity-40 cursor-not-allowed pointer-events-none';

  // Base styles
  const baseStyles = `
    font-medium
    transition-all
    duration-[var(--apple-duration)]
    ease-[var(--apple-transition)]
    flex
    items-center
    justify-center
    gap-2
    select-none
    ${fullWidth ? 'w-full' : ''}
    ${variantStyles[variant]}
    ${sizeStyles[size]}
    ${disabled ? disabledStyles : ''}
    ${className}
  `.trim().replace(/\s+/g, ' ');

  return (
    <motion.button
      type={type}
      onClick={disabled ? undefined : onClick}
      disabled={disabled}
      className={baseStyles}
      whileHover={disabled ? {} : { scale: 1.02 }}
      whileTap={disabled ? {} : { scale: 0.98 }}
      transition={appleTransitions.quick}
    >
      {icon && <span className="flex-shrink-0">{icon}</span>}
      <span>{children}</span>
    </motion.button>
  );
}