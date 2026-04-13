"use client";

import { useState, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { PageNavigator } from "@/components/study/PageNavigator";
import { OriginalContentViewer } from "@/components/study/OriginalContentViewer";
import { GeneratedContentViewer } from "@/components/study/GeneratedContentViewer";
import { ChatPanel } from "@/components/study/ChatPanel";
import { useLanguage } from "@/context/LanguageContext";
import { useAuth } from "@/context/AuthContext";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function StudyPage() {
  const params = useParams();
  const router = useRouter();
  const { t } = useLanguage();
  const { isAuthenticated } = useAuth();
  const docId = params.docId as string;

  const uploadId = docId.replace("bilingual-comp-", "").replace("english-comp-", "");
  const [currentPage, setCurrentPage] = useState(1);
  const [selectedText, setSelectedText] = useState<string | null>(null);
  const [totalPages, setTotalPages] = useState(65);
  const [bannerDismissed, setBannerDismissed] = useState(false);
  const [maxGeneratedPage, setMaxGeneratedPage] = useState<number>(0);

  // Resize state
  const [navWidthPercent, setNavWidthPercent] = useState(5);
  const [pptWidthPercent, setPptWidthPercent] = useState(32);
  const [bottomHeight, setBottomHeight] = useState(280);
  const [isResizing, setIsResizing] = useState<string | null>(null);

  // Font size state (percentage: 100 = normal)
  const [magicFontSize, setMagicFontSize] = useState(100);
  const [originalZoom, setOriginalZoom] = useState(100);

  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const fetchMetadata = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/comprehensive-learning/${docId}`);
        const data = await response.json();

        if (data.total_pages) {
          setTotalPages(data.total_pages);
        } else if (data.metadata?.total_pages) {
          setTotalPages(data.metadata.total_pages);
        } else if (data.content) {
          const pageMatches = data.content.match(/## Page \d+:/g);
          if (pageMatches && pageMatches.length > 0) {
            const pageNumbers = pageMatches.map((match: string) => {
              const num = match.match(/\d+/);
              return num ? parseInt(num[0]) : 0;
            });
            setTotalPages(Math.max(...pageNumbers));
          }
        }
      } catch (error) {
        console.error("Error fetching document metadata:", error);
      }
    };
    fetchMetadata();
  }, [docId]);

  const handleTextSelect = (text: string) => {
    setSelectedText(text);
  };

  const handlePageChange = (page: number) => {
    setCurrentPage(page);
  };

  // Font size handlers
  const adjustMagicFontSize = (delta: number) => {
    setMagicFontSize(prev => Math.min(150, Math.max(70, prev + delta)));
  };

  const adjustOriginalZoom = (delta: number) => {
    setOriginalZoom(prev => Math.min(200, Math.max(50, prev + delta)));
  };

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!isResizing || !containerRef.current) return;

      const containerRect = containerRef.current.getBoundingClientRect();
      const containerWidth = containerRect.width;

      if (isResizing === "nav") {
        const newWidthPercent = ((e.clientX - containerRect.left) / containerWidth) * 100;
        if (newWidthPercent >= 3 && newWidthPercent <= 15) {
          setNavWidthPercent(newWidthPercent);
        }
      } else if (isResizing === "ppt") {
        const newWidthPercent = ((containerRect.right - e.clientX) / containerWidth) * 100;
        if (newWidthPercent >= 20 && newWidthPercent <= 50) {
          setPptWidthPercent(newWidthPercent);
        }
      } else if (isResizing === "bottom") {
        const newHeight = containerRect.bottom - e.clientY;
        if (newHeight >= 150 && newHeight <= 500) {
          setBottomHeight(newHeight);
        }
      }
    };

    const handleMouseUp = () => {
      setIsResizing(null);
      document.body.style.cursor = "default";
      document.body.style.userSelect = "auto";
    };

    if (isResizing) {
      document.body.style.cursor = isResizing === "bottom" ? "row-resize" : "col-resize";
      document.body.style.userSelect = "none";
      document.addEventListener("mousemove", handleMouseMove);
      document.addEventListener("mouseup", handleMouseUp);
    }

    return () => {
      document.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseup", handleMouseUp);
    };
  }, [isResizing]);

  const startResize = (handle: string) => {
    setIsResizing(handle);
  };

  // Font size control button component
  const FontSizeControls = ({
    value,
    onIncrease,
    onDecrease,
    color
  }: {
    value: number;
    onIncrease: () => void;
    onDecrease: () => void;
    color: string;
  }) => (
    <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
      <button
        onClick={onDecrease}
        style={{
          width: '24px',
          height: '24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: 'rgba(255,255,255,0.8)',
          border: `1px solid ${color}`,
          borderRadius: '4px',
          color: color,
          fontSize: '14px',
          fontWeight: 700,
          cursor: 'pointer',
        }}
      >
        −
      </button>
      <span style={{
        fontSize: '11px',
        color: color,
        fontWeight: 600,
        minWidth: '36px',
        textAlign: 'center',
      }}>
        {value}%
      </span>
      <button
        onClick={onIncrease}
        style={{
          width: '24px',
          height: '24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: 'rgba(255,255,255,0.8)',
          border: `1px solid ${color}`,
          borderRadius: '4px',
          color: color,
          fontSize: '14px',
          fontWeight: 700,
          cursor: 'pointer',
        }}
      >
        +
      </button>
    </div>
  );

  return (
    <div style={{
      height: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#f8fafc',
    }}>
      {/* Guest Banner */}
      {!isAuthenticated && !bannerDismissed && (
        <div style={{
          flexShrink: 0,
          backgroundColor: '#fef3c7',
          borderBottom: '1px solid #fcd34d',
          padding: '8px 24px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          zIndex: 20,
        }}>
          <p style={{ color: '#92400e', fontSize: '13px', margin: 0 }}>
            {t(
              'Your Magic Learning is temporary. Register to save it permanently.',
              '您的魔法学习是临时的。注册账户以永久保存。'
            )}
          </p>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginLeft: '16px', flexShrink: 0 }}>
            <Link
              href="/register"
              style={{
                padding: '6px 16px',
                backgroundColor: '#fbbf24',
                color: '#1e293b',
                fontSize: '13px',
                fontWeight: 600,
                borderRadius: '20px',
                textDecoration: 'none',
              }}
            >
              {t('Register', '注册')}
            </Link>
            <button
              onClick={() => setBannerDismissed(true)}
              style={{
                background: 'none',
                border: 'none',
                color: '#92400e',
                cursor: 'pointer',
                padding: '4px',
              }}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>
        </div>
      )}

      {/* Header */}
      <header style={{
        backgroundColor: 'rgba(255, 255, 255, 0.9)',
        backdropFilter: 'blur(12px)',
        borderBottom: '1px solid #e2e8f0',
        padding: '10px 16px',
        flexShrink: 0,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <button
            onClick={() => router.push("/library")}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              background: 'none',
              border: 'none',
              color: '#64748b',
              fontSize: '14px',
              fontWeight: 500,
              cursor: 'pointer',
            }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polyline points="15 18 9 12 15 6" />
            </svg>
            <span>{t('Back', '返回')}</span>
          </button>
          <div style={{ width: '1px', height: '20px', backgroundColor: '#e2e8f0' }} />
          <h1 style={{ fontSize: '16px', fontWeight: 700, color: '#1e293b', margin: 0 }}>
            {t('Magic Learning', '魔法学习')}
          </h1>
        </div>
        <div style={{
          fontSize: '13px',
          fontWeight: 600,
          color: '#64748b',
          backgroundColor: '#f1f5f9',
          padding: '6px 14px',
          borderRadius: '20px',
        }}>
          {t('Page', '第')} {currentPage} / {totalPages}
        </div>
      </header>

      {/* Main Content */}
      <div ref={containerRef} style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* Top Section */}
        <div style={{ display: 'flex', overflow: 'hidden', height: `calc(100% - ${bottomHeight}px)` }}>
          {/* Navigation Bar */}
          <div style={{
            flexShrink: 0,
            backgroundColor: '#ffffff',
            borderRight: '1px solid #e2e8f0',
            width: `${navWidthPercent}%`,
            minWidth: '50px',
          }}>
            <PageNavigator
              totalPages={totalPages}
              currentPage={currentPage}
              onPageChange={handlePageChange}
              maxGeneratedPage={maxGeneratedPage}
            />
          </div>

          {/* Resize Handle - Navigation */}
          <div
            style={{
              width: '4px',
              backgroundColor: '#fbbf24',
              cursor: 'col-resize',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'background-color 0.2s',
            }}
            onMouseDown={() => startResize("nav")}
            onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f59e0b'}
            onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#fbbf24'}
          />

          {/* Magic Learning Content */}
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            backgroundColor: '#ffffff',
            borderRight: '1px solid #e2e8f0',
            overflow: 'hidden',
            minWidth: 0,
            width: `${100 - navWidthPercent - pptWidthPercent}%`,
            position: 'relative',
          }}>
            <div style={{
              backgroundColor: '#fef3c7',
              borderBottom: '1px solid #fcd34d',
              padding: '6px 16px',
              flexShrink: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}>
              <h2 style={{ fontSize: '13px', fontWeight: 600, color: '#92400e', margin: 0 }}>
                {t('Magic Learning Content', '魔法学习内容')} - {t('Page', '第')} {currentPage}
              </h2>
            </div>
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <GeneratedContentViewer
                docId={docId}
                currentPage={currentPage}
                onTextSelect={handleTextSelect}
                fontSize={magicFontSize}
                uploadId={uploadId}
                onMaxGeneratedPage={setMaxGeneratedPage}
              />
            </div>
            {/* Floating Font Size Controls */}
            <div style={{
              position: 'absolute',
              bottom: '16px',
              right: '16px',
              backgroundColor: 'rgba(254, 243, 199, 0.95)',
              border: '1px solid #fcd34d',
              borderRadius: '8px',
              padding: '8px 12px',
              boxShadow: '0 2px 8px rgba(0,0,0,0.15)',
              zIndex: 10,
            }}>
              <FontSizeControls
                value={magicFontSize}
                onIncrease={() => adjustMagicFontSize(10)}
                onDecrease={() => adjustMagicFontSize(-10)}
                color="#92400e"
              />
            </div>
          </div>

          {/* Resize Handle - PPT */}
          <div
            style={{
              width: '4px',
              backgroundColor: '#a78bfa',
              cursor: 'col-resize',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              transition: 'background-color 0.2s',
            }}
            onMouseDown={() => startResize("ppt")}
            onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#8b5cf6'}
            onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#a78bfa'}
          />

          {/* Original PPT Content */}
          <div style={{
            flexShrink: 0,
            display: 'flex',
            flexDirection: 'column',
            backgroundColor: '#ffffff',
            width: `${pptWidthPercent}%`,
            position: 'relative',
          }}>
            <div style={{
              backgroundColor: '#ede9fe',
              borderBottom: '1px solid #c4b5fd',
              padding: '6px 16px',
              flexShrink: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}>
              <h2 style={{ fontSize: '13px', fontWeight: 600, color: '#5b21b6', margin: 0 }}>
                {t('Original Content', '原始内容')} - {t('Page', '第')} {currentPage}
              </h2>
            </div>
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <OriginalContentViewer
                docId={docId}
                currentPage={currentPage}
                zoom={originalZoom}
              />
            </div>
            {/* Floating Zoom Controls */}
            <div style={{
              position: 'absolute',
              bottom: '16px',
              right: '16px',
              backgroundColor: 'rgba(237, 233, 254, 0.95)',
              border: '1px solid #c4b5fd',
              borderRadius: '8px',
              padding: '8px 12px',
              boxShadow: '0 2px 8px rgba(0,0,0,0.15)',
              zIndex: 10,
            }}>
              <FontSizeControls
                value={originalZoom}
                onIncrease={() => adjustOriginalZoom(20)}
                onDecrease={() => adjustOriginalZoom(-20)}
                color="#5b21b6"
              />
            </div>
          </div>
        </div>

        {/* Resize Handle - Bottom */}
        <div
          style={{
            height: '4px',
            backgroundColor: '#34d399',
            cursor: 'row-resize',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            transition: 'background-color 0.2s',
          }}
          onMouseDown={() => startResize("bottom")}
          onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#10b981'}
          onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#34d399'}
        />

        {/* Bottom Section - Chat */}
        <div style={{
          flexShrink: 0,
          display: 'flex',
          flexDirection: 'column',
          backgroundColor: '#ffffff',
          borderTop: '1px solid #e2e8f0',
          height: `${bottomHeight}px`,
        }}>
          <div style={{
            backgroundColor: '#d1fae5',
            borderBottom: '1px solid #6ee7b7',
            padding: '8px 16px',
            flexShrink: 0,
          }}>
            <h2 style={{ fontSize: '13px', fontWeight: 600, color: '#065f46', margin: 0 }}>
              {t('Magic Tutor', '魔法导师')}
            </h2>
          </div>
          <div style={{ flex: 1, overflow: 'hidden' }}>
            <ChatPanel
              docId={docId}
              uploadId={uploadId}
              selectedText={selectedText}
              currentPage={currentPage}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
