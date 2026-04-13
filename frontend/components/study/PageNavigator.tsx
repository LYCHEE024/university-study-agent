"use client";

interface PageNavigatorProps {
  totalPages: number;
  currentPage: number;
  onPageChange: (page: number) => void;
  maxGeneratedPage?: number;
}

export function PageNavigator({
  totalPages,
  currentPage,
  onPageChange,
  maxGeneratedPage,
}: PageNavigatorProps) {
  const pages = Array.from({ length: totalPages }, (_, i) => i + 1);

  return (
    <div style={{
      height: '100%',
      overflowY: 'auto',
      backgroundColor: '#f8fafc',
      display: 'flex',
      flexDirection: 'column',
    }}>
      {/* Compact Header */}
      <div style={{
        position: 'sticky',
        top: 0,
        background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
        color: '#1e293b',
        padding: '8px 4px',
        textAlign: 'center',
        zIndex: 10,
        borderBottom: '1px solid rgba(0,0,0,0.1)',
      }}>
        <div style={{ fontSize: '11px', fontWeight: 600, opacity: 0.8 }}>Page</div>
        <div style={{ fontSize: '16px', fontWeight: 800 }}>{currentPage}</div>
        <div style={{ fontSize: '10px', opacity: 0.7 }}>of {totalPages}</div>
      </div>

      {/* Compact Page List */}
      <div style={{
        flex: 1,
        padding: '4px',
        overflowY: 'auto',
      }}>
        {pages.map((page) => {
          const isActive = page === currentPage;
          const isLocked = maxGeneratedPage !== undefined && maxGeneratedPage > 0 && page > maxGeneratedPage;
          return (
            <button
              key={page}
              onClick={() => onPageChange(page)}
              style={{
                width: '100%',
                marginBottom: '3px',
                padding: '6px 4px',
                borderRadius: '4px',
                fontSize: '12px',
                fontWeight: isActive ? 700 : 500,
                border: isActive ? 'none' : '1px solid #e2e8f0',
                backgroundColor: isActive ? '#fbbf24' : isLocked ? '#f1f5f9' : '#ffffff',
                color: isActive ? '#1e293b' : isLocked ? '#cbd5e1' : '#64748b',
                cursor: 'pointer',
                transition: 'all 0.15s ease',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '4px',
                opacity: isLocked && !isActive ? 0.7 : 1,
              }}
            >
              {isActive && !isLocked && (
                <svg width="10" height="10" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                </svg>
              )}
              {isLocked && (
                <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                  <path d="M7 11V7a5 5 0 0 1 10 0v4" />
                </svg>
              )}
              <span>{page}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
