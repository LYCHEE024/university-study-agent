'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAuth } from '@/context/AuthContext';
import { useLanguage } from '@/context/LanguageContext';

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const { t } = useLanguage();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await login(email, password);
      router.push('/library');
    } catch (err: any) {
      setError(err.message || t('Login failed', '登录失败'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh' }}>
      {/* Background */}
      <div style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundImage: 'url(/images/library-bg.jpg)',
        backgroundSize: 'cover',
        backgroundPosition: 'center',
        zIndex: -2,
      }} />
      <div style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(15, 23, 42, 0.9)',
        zIndex: -1,
      }} />

      <div style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '100px 24px 60px',
      }}>
        <div style={{
          width: '100%',
          maxWidth: '420px',
        }}>
          <div style={{
            backgroundColor: 'rgba(255, 255, 255, 0.05)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '16px',
            padding: '40px 32px',
            backdropFilter: 'blur(20px)',
          }}>
            <h1 style={{
              fontSize: '28px',
              fontWeight: 800,
              color: '#ffffff',
              marginBottom: '8px',
              textAlign: 'center',
            }}>
              {t('Welcome Back', '欢迎回来')}
            </h1>
            <p style={{
              color: 'rgba(255, 255, 255, 0.6)',
              textAlign: 'center',
              marginBottom: '32px',
              fontSize: '15px',
            }}>
              {t('Sign in to continue learning', '登录继续学习')}
            </p>

            {error && (
              <div style={{
                marginBottom: '20px',
                padding: '14px 16px',
                backgroundColor: 'rgba(239, 68, 68, 0.1)',
                border: '1px solid rgba(239, 68, 68, 0.25)',
                borderRadius: '10px',
              }}>
                <p style={{ color: '#ef4444', fontWeight: 500, fontSize: '14px', margin: 0 }}>{error}</p>
              </div>
            )}

            <form onSubmit={handleSubmit}>
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', color: 'rgba(255, 255, 255, 0.8)', fontSize: '14px', fontWeight: 600, marginBottom: '8px' }}>
                  {t('Email', '邮箱')}
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  style={{
                    width: '100%',
                    padding: '14px 16px',
                    backgroundColor: 'rgba(255, 255, 255, 0.05)',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    borderRadius: '10px',
                    color: '#ffffff',
                    fontSize: '15px',
                    outline: 'none',
                    boxSizing: 'border-box',
                  }}
                  placeholder={t('you@example.com', '你的邮箱@example.com')}
                />
              </div>

              <div style={{ marginBottom: '24px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <label style={{ color: 'rgba(255, 255, 255, 0.8)', fontSize: '14px', fontWeight: 600 }}>
                    {t('Password', '密码')}
                  </label>
                  <Link href="/forgot-password" style={{ color: '#fbbf24', fontSize: '13px', fontWeight: 500, textDecoration: 'none' }}>
                    {t('Forgot?', '忘记？')}
                  </Link>
                </div>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  style={{
                    width: '100%',
                    padding: '14px 16px',
                    backgroundColor: 'rgba(255, 255, 255, 0.05)',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    borderRadius: '10px',
                    color: '#ffffff',
                    fontSize: '15px',
                    outline: 'none',
                    boxSizing: 'border-box',
                  }}
                  placeholder="••••••••"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                style={{
                  width: '100%',
                  padding: '16px',
                  background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                  color: '#1e293b',
                  border: 'none',
                  borderRadius: '10px',
                  fontSize: '16px',
                  fontWeight: 700,
                  cursor: loading ? 'not-allowed' : 'pointer',
                  opacity: loading ? 0.7 : 1,
                }}
              >
                {loading ? t('Signing in...', '登录中...') : t('Sign In', '登录')}
              </button>
            </form>

            <p style={{ marginTop: '24px', textAlign: 'center', color: 'rgba(255, 255, 255, 0.6)', fontSize: '14px' }}>
              {t("Don't have an account?", '还没有账户？')}{' '}
              <Link href="/register" style={{ color: '#fbbf24', fontWeight: 600, textDecoration: 'none' }}>
                {t('Sign up', '注册')}
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
