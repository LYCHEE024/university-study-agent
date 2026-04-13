'use client';

import { useState, useEffect, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import { useLanguage } from '@/context/LanguageContext';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { t } = useLanguage();

  const token = searchParams.get('token') || '';
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    if (!token) {
      setError(t('Invalid reset link. Please request a new one.', '无效的重置链接，请重新申请。'));
    }
  }, [token]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (newPassword !== confirmPassword) {
      setError(t('Passwords do not match', '密码不匹配'));
      return;
    }
    if (newPassword.length < 8) {
      setError(t('Password must be at least 8 characters', '密码必须至少8个字符'));
      return;
    }

    setLoading(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/auth/reset-password`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token, new_password: newPassword }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || t('Reset failed', '重置失败'));
      }

      setSuccess(true);
      setTimeout(() => router.push('/login'), 3000);
    } catch (err: any) {
      setError(err.message || t('Something went wrong. Please try again.', '出现错误，请重试。'));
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
              {t('Reset Password', '重置密码')}
            </h1>
            <p style={{
              color: 'rgba(255, 255, 255, 0.6)',
              textAlign: 'center',
              marginBottom: '32px',
              fontSize: '15px',
            }}>
              {t('Enter your new password below.', '在下方输入您的新密码。')}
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

            {success ? (
              <div style={{
                padding: '20px',
                backgroundColor: 'rgba(34, 197, 94, 0.1)',
                border: '1px solid rgba(34, 197, 94, 0.25)',
                borderRadius: '10px',
                textAlign: 'center',
              }}>
                <div style={{ fontSize: '48px', marginBottom: '16px' }}>&#10003;</div>
                <p style={{ color: '#22c55e', fontWeight: 700, fontSize: '18px', marginBottom: '12px' }}>
                  {t('Password Reset Successfully!', '密码重置成功！')}
                </p>
                <p style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '14px' }}>
                  {t('Redirecting to login page...', '正在跳转到登录页面...')}
                </p>
              </div>
            ) : (
              <form onSubmit={handleSubmit}>
                <div style={{ marginBottom: '20px' }}>
                  <label style={{ display: 'block', color: 'rgba(255, 255, 255, 0.8)', fontSize: '14px', fontWeight: 600, marginBottom: '8px' }}>
                    {t('New Password', '新密码')}
                  </label>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    required
                    disabled={!token}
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
                  <p style={{ marginTop: '6px', fontSize: '12px', color: 'rgba(255, 255, 255, 0.4)' }}>
                    {t('At least 8 characters', '至少8个字符')}
                  </p>
                </div>

                <div style={{ marginBottom: '24px' }}>
                  <label style={{ display: 'block', color: 'rgba(255, 255, 255, 0.8)', fontSize: '14px', fontWeight: 600, marginBottom: '8px' }}>
                    {t('Confirm New Password', '确认新密码')}
                  </label>
                  <input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    required
                    disabled={!token}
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
                  disabled={loading || !token}
                  style={{
                    width: '100%',
                    padding: '16px',
                    background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                    color: '#1e293b',
                    border: 'none',
                    borderRadius: '10px',
                    fontSize: '16px',
                    fontWeight: 700,
                    cursor: loading || !token ? 'not-allowed' : 'pointer',
                    opacity: loading || !token ? 0.7 : 1,
                  }}
                >
                  {loading
                    ? t('Resetting...', '重置中...')
                    : t('Reset Password', '重置密码')}
                </button>
              </form>
            )}

            <p style={{ marginTop: '24px', textAlign: 'center', color: 'rgba(255, 255, 255, 0.6)', fontSize: '14px' }}>
              <Link href="/forgot-password" style={{ color: '#fbbf24', fontWeight: 600, textDecoration: 'none' }}>
                {t('Request a new reset link', '重新申请重置链接')}
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: '#0f172a' }}>
        <div style={{ width: '32px', height: '32px', border: '3px solid rgba(251, 191, 36, 0.3)', borderTopColor: '#fbbf24', borderRadius: '50%', animation: 'spin 1s linear infinite' }} />
      </div>
    }>
      <ResetPasswordForm />
    </Suspense>
  );
}
