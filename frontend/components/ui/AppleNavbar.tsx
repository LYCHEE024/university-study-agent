'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { useAuth } from '@/context/AuthContext';
import { useLanguage } from '@/context/LanguageContext';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export function AppleNavbar() {
  const { user, logout, isAuthenticated, token } = useAuth();
  const { language, toggleLanguage, t } = useLanguage();
  const [pageBalance, setPageBalance] = useState<number | null>(null);
  const [scrolled, setScrolled] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 50);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  useEffect(() => {
    if (!isAuthenticated || !token) return;

    const fetchBalance = () => {
      fetch(`${API_BASE_URL}/api/balance`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
        .then(res => res.ok ? res.json() : null)
        .then(data => data && setPageBalance(data.page_balance))
        .catch(() => {});
    };

    fetchBalance();
    const interval = setInterval(fetchBalance, 10000);
    return () => clearInterval(interval);
  }, [isAuthenticated, token]);

  // Close mobile menu on route change
  useEffect(() => {
    setMobileMenuOpen(false);
  }, []);

  const navLinkStyle = {
    color: 'rgba(255, 255, 255, 0.85)',
    textDecoration: 'none' as const,
    fontWeight: 500,
    fontSize: '15px',
    transition: 'color 0.2s',
  };

  return (
    <>
      <nav style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        height: '72px',
        backgroundColor: scrolled || mobileMenuOpen ? 'rgba(15, 23, 42, 0.95)' : 'rgba(15, 23, 42, 0.3)',
        backdropFilter: 'blur(20px)',
        WebkitBackdropFilter: 'blur(20px)',
        borderBottom: scrolled ? '1px solid rgba(255, 255, 255, 0.1)' : 'none',
        zIndex: 1000,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        transition: 'all 0.3s ease',
      }}>
        <div style={{
          width: '100%',
          maxWidth: '1200px',
          padding: '0 16px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}>
          {/* Logo */}
          <Link href="/" onClick={() => setMobileMenuOpen(false)} style={{
            fontSize: '20px',
            fontWeight: 800,
            background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            backgroundClip: 'text',
            textDecoration: 'none',
            letterSpacing: '-0.5px',
            flexShrink: 0,
          }}>
            Magic Learning
          </Link>

          {/* Desktop Nav Links */}
          <div className="desktop-nav" style={{ display: 'flex', alignItems: 'center', gap: '28px' }}>
            <Link href="/library" style={navLinkStyle}>{t('Library', '文库')}</Link>
            <Link href="/upload" style={navLinkStyle}>{t('Upload', '上传')}</Link>
            <Link href="/pricing" style={navLinkStyle}>{t('Pricing', '定价')}</Link>

            {user?.is_admin && (
              <Link href="/admin" style={{ ...navLinkStyle, color: '#fbbf24', fontWeight: 600 }}>Admin</Link>
            )}

            <button
              onClick={toggleLanguage}
              style={{
                padding: '6px 12px',
                backgroundColor: 'rgba(255, 255, 255, 0.1)',
                border: '1px solid rgba(255, 255, 255, 0.2)',
                borderRadius: '8px',
                cursor: 'pointer',
                fontWeight: 600,
                fontSize: '14px',
                color: '#ffffff',
                transition: 'all 0.2s',
              }}
            >
              {language === 'en' ? '中文' : 'EN'}
            </button>

            {isAuthenticated ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                {pageBalance !== null && (
                  <span style={{
                    padding: '6px 14px',
                    background: 'linear-gradient(135deg, rgba(251, 191, 36, 0.2), rgba(245, 158, 11, 0.2))',
                    border: '1px solid rgba(251, 191, 36, 0.4)',
                    color: '#fbbf24',
                    borderRadius: '20px',
                    fontWeight: 700,
                    fontSize: '13px',
                  }}>
                    {pageBalance} {t('pages', '页')}
                  </span>
                )}
                <span style={{ color: 'rgba(255, 255, 255, 0.85)', fontWeight: 500, fontSize: '14px' }}>
                  {user?.username}
                </span>
                <button
                  onClick={logout}
                  style={{
                    padding: '8px 16px',
                    backgroundColor: 'rgba(255, 255, 255, 0.1)',
                    border: '1px solid rgba(255, 255, 255, 0.2)',
                    borderRadius: '10px',
                    cursor: 'pointer',
                    fontWeight: 600,
                    fontSize: '13px',
                    color: '#ffffff',
                  }}
                >
                  {t('Logout', '退出')}
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <Link href="/login" style={navLinkStyle}>{t('Login', '登录')}</Link>
                <Link href="/register" style={{
                  padding: '8px 20px',
                  background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                  color: '#1e293b',
                  textDecoration: 'none',
                  borderRadius: '10px',
                  fontWeight: 700,
                  fontSize: '14px',
                  boxShadow: '0 4px 15px rgba(251, 191, 36, 0.3)',
                }}>
                  {t('Sign Up', '注册')}
                </Link>
              </div>
            )}
          </div>

          {/* Mobile: balance + hamburger */}
          <div className="mobile-nav-buttons" style={{ display: 'none', alignItems: 'center', gap: '10px' }}>
            {isAuthenticated && pageBalance !== null && (
              <span style={{
                padding: '4px 10px',
                background: 'rgba(251, 191, 36, 0.2)',
                border: '1px solid rgba(251, 191, 36, 0.4)',
                color: '#fbbf24',
                borderRadius: '16px',
                fontWeight: 700,
                fontSize: '12px',
              }}>
                {pageBalance}{t('pages', '页')}
              </span>
            )}
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              style={{
                padding: '8px',
                backgroundColor: 'transparent',
                border: 'none',
                cursor: 'pointer',
                display: 'flex',
                flexDirection: 'column',
                gap: mobileMenuOpen ? '0px' : '5px',
                alignItems: 'center',
                justifyContent: 'center',
                width: '36px',
                height: '36px',
              }}
              aria-label="Menu"
            >
              <span style={{
                display: 'block', width: '22px', height: '2px', backgroundColor: '#fff',
                borderRadius: '1px', transition: 'all 0.3s',
                transform: mobileMenuOpen ? 'rotate(45deg) translateY(1px)' : 'none',
              }} />
              {!mobileMenuOpen && (
                <span style={{
                  display: 'block', width: '22px', height: '2px', backgroundColor: '#fff',
                  borderRadius: '1px', transition: 'all 0.3s',
                }} />
              )}
              <span style={{
                display: 'block', width: '22px', height: '2px', backgroundColor: '#fff',
                borderRadius: '1px', transition: 'all 0.3s',
                transform: mobileMenuOpen ? 'rotate(-45deg) translateY(-1px)' : 'none',
              }} />
            </button>
          </div>
        </div>
      </nav>

      {/* Mobile Menu Dropdown */}
      {mobileMenuOpen && (
        <div style={{
          position: 'fixed',
          top: '72px',
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(15, 23, 42, 0.98)',
          backdropFilter: 'blur(20px)',
          WebkitBackdropFilter: 'blur(20px)',
          zIndex: 999,
          display: 'flex',
          flexDirection: 'column',
          padding: '24px',
          gap: '8px',
          overflowY: 'auto',
        }}>
          <Link href="/library" onClick={() => setMobileMenuOpen(false)} style={{
            color: '#fff', textDecoration: 'none', fontSize: '18px', fontWeight: 600,
            padding: '14px 16px', borderRadius: '12px',
            backgroundColor: 'rgba(255,255,255,0.05)',
          }}>
            {t('Library', '文库')}
          </Link>
          <Link href="/upload" onClick={() => setMobileMenuOpen(false)} style={{
            color: '#fff', textDecoration: 'none', fontSize: '18px', fontWeight: 600,
            padding: '14px 16px', borderRadius: '12px',
            backgroundColor: 'rgba(255,255,255,0.05)',
          }}>
            {t('Upload', '上传')}
          </Link>
          <Link href="/pricing" onClick={() => setMobileMenuOpen(false)} style={{
            color: '#fff', textDecoration: 'none', fontSize: '18px', fontWeight: 600,
            padding: '14px 16px', borderRadius: '12px',
            backgroundColor: 'rgba(255,255,255,0.05)',
          }}>
            {t('Pricing', '定价')}
          </Link>

          {user?.is_admin && (
            <Link href="/admin" onClick={() => setMobileMenuOpen(false)} style={{
              color: '#fbbf24', textDecoration: 'none', fontSize: '18px', fontWeight: 600,
              padding: '14px 16px', borderRadius: '12px',
              backgroundColor: 'rgba(251,191,36,0.1)',
            }}>
              Admin
            </Link>
          )}

          <div style={{ borderTop: '1px solid rgba(255,255,255,0.1)', margin: '8px 0' }} />

          <button
            onClick={() => { toggleLanguage(); setMobileMenuOpen(false); }}
            style={{
              padding: '14px 16px', backgroundColor: 'rgba(255,255,255,0.05)',
              border: 'none', borderRadius: '12px', cursor: 'pointer',
              color: '#fff', fontSize: '18px', fontWeight: 600, textAlign: 'left',
            }}
          >
            {language === 'en' ? '切换到中文' : 'Switch to English'}
          </button>

          <div style={{ borderTop: '1px solid rgba(255,255,255,0.1)', margin: '8px 0' }} />

          {isAuthenticated ? (
            <>
              <div style={{
                padding: '14px 16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              }}>
                <span style={{ color: 'rgba(255,255,255,0.7)', fontSize: '16px' }}>{user?.username}</span>
                {pageBalance !== null && (
                  <span style={{
                    padding: '6px 14px',
                    background: 'rgba(251, 191, 36, 0.2)',
                    border: '1px solid rgba(251, 191, 36, 0.4)',
                    color: '#fbbf24', borderRadius: '20px', fontWeight: 700, fontSize: '14px',
                  }}>
                    {pageBalance} {t('pages', '页')}
                  </span>
                )}
              </div>
              <button
                onClick={() => { logout(); setMobileMenuOpen(false); }}
                style={{
                  padding: '14px 16px', backgroundColor: 'rgba(239, 68, 68, 0.1)',
                  border: '1px solid rgba(239, 68, 68, 0.2)', borderRadius: '12px',
                  cursor: 'pointer', color: '#ef4444', fontSize: '16px', fontWeight: 600,
                  textAlign: 'left',
                }}
              >
                {t('Logout', '退出')}
              </button>
            </>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <Link href="/login" onClick={() => setMobileMenuOpen(false)} style={{
                color: '#fff', textDecoration: 'none', fontSize: '18px', fontWeight: 600,
                padding: '14px 16px', borderRadius: '12px', textAlign: 'center',
                backgroundColor: 'rgba(255,255,255,0.05)',
              }}>
                {t('Login', '登录')}
              </Link>
              <Link href="/register" onClick={() => setMobileMenuOpen(false)} style={{
                textDecoration: 'none', fontSize: '18px', fontWeight: 700,
                padding: '14px 16px', borderRadius: '12px', textAlign: 'center',
                background: 'linear-gradient(135deg, #fbbf24, #f59e0b)', color: '#1e293b',
              }}>
                {t('Sign Up', '注册')}
              </Link>
            </div>
          )}
        </div>
      )}

      {/* Responsive CSS */}
      <style>{`
        @media (max-width: 768px) {
          .desktop-nav { display: none !important; }
          .mobile-nav-buttons { display: flex !important; }
        }
        @media (min-width: 769px) {
          .desktop-nav { display: flex !important; }
          .mobile-nav-buttons { display: none !important; }
        }
      `}</style>
    </>
  );
}
