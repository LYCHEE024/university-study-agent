'use client';

import { motion } from 'framer-motion';
import { ReactNode } from 'react';
import { appleTransitions } from '@/lib/animations';

interface Tab {
  id: string;
  label: string;
  content: ReactNode;
}

interface AppleTabsProps {
  tabs: Tab[];
  activeTab: string;
  onChange: (tabId: string) => void;
}

export function AppleTabs({ tabs, activeTab, onChange }: AppleTabsProps) {
  return (
    <div className="w-full">
      {/* Tab buttons */}
      <div className="flex gap-2 border-b border-apple-gray-200 mb-6">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => onChange(tab.id)}
            className={`
              relative
              px-6
              py-3
              text-base
              font-medium
              transition-colors
              duration-[var(--apple-duration)]
              ${
                activeTab === tab.id
                  ? 'text-apple-blue-500'
                  : 'text-apple-gray-600 hover:text-apple-gray-900'
              }
            `.trim().replace(/\s+/g, ' ')}
          >
            {tab.label}
            {activeTab === tab.id && (
              <motion.div
                className="absolute bottom-0 left-0 right-0 h-0.5 bg-apple-blue-500"
                layoutId="activeTab"
                transition={appleTransitions.smooth}
              />
            )}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div>
        {tabs.map((tab) => (
          <div key={tab.id} className={activeTab === tab.id ? 'block' : 'hidden'}>
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={appleTransitions.quick}
            >
              {tab.content}
            </motion.div>
          </div>
        ))}
      </div>
    </div>
  );
}