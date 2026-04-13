'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useLanguage } from '@/context/LanguageContext';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function ForgotPasswordPage() {
  const { t } = useLanguage();
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/auth/forgot-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
      });

      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error(data?.detail || t('Failed to send reset link', '发送重置链接失败'));
      }

      setSubmitted(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('Something went wrong. Please try again.', '出现错误，请重试。'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh' }}>
      {/* Background */}
      <div style={{
        position: 'fixed',
        top: 0, left: 0, right: 0, bottom: 0,
        backgroundImage: 'url(/images/library-bg.jpg)',
        backgroundSize: 'cover',
        backgroundPosition: 'center',
        zIndex: -2,
      }} />
      <div style={{
        position: 'fixed',
        top: 0, left: 0, right: 0, bottom: 0,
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
        <div style={{ width: '100%', maxWidth: '420px' }}>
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
              {t('Forgot Password', '忘记密码')}
            </h1>
            <p style={{
              color: 'rgba(255, 255, 255, 0.6)',
              textAlign: 'center',
              marginBottom: '32px',
              fontSize: '15px',
            }}>
              {t('Enter your email to receive a password reset link', '输入您的邮箱以接收密码重置链接')}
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

            {!submitted ? (
              <form onSubmit={handleSubmit}>
                <div style={{ marginBottom: '24px' }}>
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
                    placeholder={t('you@example.com', '您的邮箱@example.com')}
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
                  {loading
                    ? t('Sending...', '发送中...')
                    : t('Send Reset Link', '发送重置链接')}
                </button>
              </form>
            ) : (
              <div>
                <div style={{
                  marginBottom: '24px',
                  padding: '20px',
                  backgroundColor: 'rgba(34, 197, 94, 0.1)',
                  border: '1px solid rgba(34, 197, 94, 0.25)',
                  borderRadius: '10px',
                  textAlign: 'center',
                }}>
                  <div style={{ fontSize: '48px', marginBottom: '16px' }}>📧</div>
                  <p style={{ color: '#22c55e', fontWeight: 700, fontSize: '18px', marginBottom: '12px' }}>
                    {t('Check Your Email', '查看您的邮箱')}
                  </p>
                  <p style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '14px', marginBottom: '8px' }}>
                    {t(
                      'We sent a password reset link to:',
                      '我们已发送密码重置链接至：'
                    )}
                  </p>
                  <p style={{ color: '#fbbf24', fontWeight: 600, fontSize: '15px', marginBottom: '16px' }}>
                    {email}
                  </p>
                  <p style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '13px' }}>
                    {t(
                      'The link will expire in 1 hour. Check your spam folder if you don\'t see it.',
                      '链接将在1小时后过期。如果没看到邮件，请检查垃圾邮件文件夹。'
                    )}
                  </p>
                </div>

              </div>
            )}

            <p style={{ marginTop: '24px', textAlign: 'center', color: 'rgba(255, 255, 255, 0.6)', fontSize: '14px' }}>
              {t('Remember your password?', '想起密码了？')}{' '}
              <Link href="/login" style={{ color: '#fbbf24', fontWeight: 600, textDecoration: 'none' }}>
                {t('Sign in', '登录')}
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
