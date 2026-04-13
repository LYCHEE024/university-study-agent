"use client";

import { useState, useEffect } from "react";
import { Loader2 } from "lucide-react";
import { api } from "@/lib/api";

interface OriginalContentViewerProps {
  docId: string;
  currentPage: number;
  zoom?: number; // percentage, 100 = normal
}

export function OriginalContentViewer({
  docId,
  currentPage,
  zoom = 100,
}: OriginalContentViewerProps) {
  const [imageUrl, setImageUrl] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const url = api.getPageImage(docId, currentPage);
    setImageUrl(url);
  }, [docId, currentPage]);

  const handleImageLoad = () => {
    setLoading(false);
    setError(null);
  };

  const handleImageError = () => {
    setLoading(false);
    setError(`Failed to load image for page ${currentPage}`);
  };

  return (
    <div style={{
      height: '100%',
      width: '100%',
      backgroundColor: '#f1f5f9',
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
    }}>
      {/* Content area */}
      <div style={{
        flex: 1,
        overflow: 'auto',
        display: 'flex',
        alignItems: 'flex-start',
        justifyContent: 'center',
        padding: '16px',
      }}>
        {loading && (
          <div style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            backgroundColor: '#ffffff',
            zIndex: 10,
          }}>
            <div style={{ textAlign: 'center' }}>
              <Loader2 style={{ width: 32, height: 32, color: '#fbbf24', margin: '0 auto 8px' }} className="animate-spin" />
              <p style={{ fontSize: '14px', color: '#64748b' }}>Loading page {currentPage}...</p>
            </div>
          </div>
        )}

        {error && !loading && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            height: '100%',
            padding: '16px',
          }}>
            <div style={{ textAlign: 'center', maxWidth: '320px' }}>
              <p style={{ color: '#ef4444', fontWeight: 600, marginBottom: '8px' }}>Failed to Load Image</p>
              <p style={{ fontSize: '14px', color: '#64748b' }}>{error}</p>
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
            style={{
              display: loading ? 'none' : 'block',
              width: `${zoom}%`,
              maxWidth: `${zoom}%`,
              height: 'auto',
              objectFit: 'contain',
              boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
              borderRadius: '4px',
              backgroundColor: '#ffffff',
              transformOrigin: 'top center',
            }}
          />
        )}
      </div>
    </div>
  );
}
