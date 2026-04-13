'use client';

import { motion } from 'framer-motion';
import { useState } from 'react';

interface GenerationMessageProps {
  pageCount: number;
  estimatedMinutes: number;
}

export function GenerationMessage({ pageCount, estimatedMinutes }: GenerationMessageProps) {
  const [showDetails, setShowDetails] = useState(false);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="bg-white rounded-2xl shadow-apple-lg p-8 max-w-2xl mx-auto"
    >
      {/* Main Message */}
      <div className="text-center mb-6">
        <div className="w-16 h-16 bg-apple-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <span className="text-3xl">🎓</span>
        </div>
        <h2 className="text-2xl font-semibold text-apple-gray-900 mb-2">
          Creating Your Magic Learning Experience
        </h2>
        <p className="text-apple-gray-600">
          Your {pageCount}-page document is being transformed into comprehensive learning material.
        </p>
      </div>

      {/* Time Estimate */}
      <div className="bg-apple-blue-50 rounded-xl p-4 mb-6">
        <div className="flex items-center justify-between">
          <span className="text-apple-gray-700 font-medium">Estimated time:</span>
          <span className="text-apple-blue-600 font-semibold text-lg">
            ~{estimatedMinutes} minutes
          </span>
        </div>
      </div>

      {/* Why It Takes Time */}
      <div className="space-y-3 mb-6">
        <div className="flex items-start gap-3">
          <div className="w-6 h-6 bg-green-100 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
            <span className="text-green-600 text-sm">✓</span>
          </div>
          <div>
            <p className="text-apple-gray-900 font-medium">High-quality OCR extraction</p>
            <p className="text-sm text-apple-gray-600">
              Extracting text from every page with advanced OCR technology
            </p>
          </div>
        </div>

        <div className="flex items-start gap-3">
          <div className="w-6 h-6 bg-green-100 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
            <span className="text-green-600 text-sm">✓</span>
          </div>
          <div>
            <p className="text-apple-gray-900 font-medium">Semantic analysis</p>
            <p className="text-sm text-apple-gray-600">
              Analyzing relationships between pages and grouping related content
            </p>
          </div>
        </div>

        <div className="flex items-start gap-3">
          <div className="w-6 h-6 bg-green-100 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
            <span className="text-green-600 text-sm">✓</span>
          </div>
          <div>
            <p className="text-apple-gray-900 font-medium">AI-powered explanations</p>
            <p className="text-sm text-apple-gray-600">
              Generating detailed bilingual explanations for every concept
            </p>
          </div>
        </div>

        <div className="flex items-start gap-3">
          <div className="w-6 h-6 bg-green-100 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
            <span className="text-green-600 text-sm">✓</span>
          </div>
          <div>
            <p className="text-apple-gray-900 font-medium">Context-aware learning</p>
            <p className="text-sm text-apple-gray-600">
              Creating comprehensive study materials that help you truly understand
            </p>
          </div>
        </div>
      </div>

      {/* Quality Message */}
      <div className="border-t border-apple-gray-200 pt-6">
        <p className="text-center text-apple-gray-700">
          <span className="font-semibold">Quality takes time, but it's worth the wait!</span>
          <br />
          <span className="text-sm">
            We're creating learning materials that meet our high standards to truly help you succeed.
          </span>
        </p>
      </div>

      {/* Technical Details (Collapsible) */}
      <button
        onClick={() => setShowDetails(!showDetails)}
        className="w-full mt-4 text-sm text-apple-blue-500 hover:text-apple-blue-600 transition-colors"
      >
        {showDetails ? 'Hide' : 'Show'} technical details
      </button>

      {showDetails && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          className="mt-4 p-4 bg-apple-gray-50 rounded-xl text-sm text-apple-gray-600"
        >
          <p className="mb-2">
            <strong>Processing pipeline:</strong>
          </p>
          <ul className="list-disc list-inside space-y-1 ml-2">
            <li>OCR extraction: ~2-3 seconds per page</li>
            <li>Semantic analysis: ~30 seconds for entire document</li>
            <li>Tranche processing: Pages grouped into ~30-page batches</li>
            <li>LLM generation: ~10-15 seconds per page (parallel processing)</li>
            <li>Quality validation: Ensuring accuracy and completeness</li>
          </ul>
          <p className="mt-3 text-xs">
            <strong>Note:</strong> Generation time varies based on document complexity,
            number of figures/tables, and current server load.
          </p>
        </motion.div>
      )}
    </motion.div>
  );
}
