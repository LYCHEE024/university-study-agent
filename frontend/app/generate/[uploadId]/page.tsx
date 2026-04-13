'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { useLanguage } from '@/context/LanguageContext';
import { useAuth } from '@/context/AuthContext';

interface GenerationProgress {
  status: 'pending' | 'processing' | 'completed' | 'failed';
  current_page?: number;
  total_pages?: number;
  estimated_time_left?: number;
  message?: string;
  doc_id?: string;
}

interface PageBalance {
  page_balance: number;
  total_pages_used: number;
}

interface UploadInfo {
  total_slides?: number;
  filename?: string;
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function GeneratePage() {
  const router = useRouter();
  const params = useParams();
  const { t } = useLanguage();
  const { isAuthenticated, token } = useAuth();
  const uploadId = params.uploadId as string;

  const [progress, setProgress] = useState<GenerationProgress>({
    status: 'pending',
    message: t('Initializing generation...', '初始化生成中...')
  });
  const [error, setError] = useState<string | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [isCancelling, setIsCancelling] = useState(false);
  const [selectedLanguage, setSelectedLanguage] = useState<'zh-bilingual' | 'en' | null>(null);
  const [partialGeneration, setPartialGeneration] = useState<{
    pagesGenerated: number;
    totalPages: number;
    pagesRemaining: number;
  } | null>(null);

  const [pageBalance, setPageBalance] = useState<PageBalance | null>(null);
  const [uploadInfo, setUploadInfo] = useState<UploadInfo | null>(null);
  const [loadingBalance, setLoadingBalance] = useState(true);
  const [insufficientPages, setInsufficientPages] = useState(false);
  const [balanceUpdatedMsg, setBalanceUpdatedMsg] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      setLoadingBalance(true);
      try {
        if (isAuthenticated && token) {
          const balanceRes = await fetch(`${API_BASE_URL}/api/balance`, {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          if (balanceRes.ok) {
            const balanceData = await balanceRes.json();
            setPageBalance(balanceData);
          }
        }

        const uploadRes = await fetch(`${API_BASE_URL}/api/upload/${uploadId}/info`);
        if (uploadRes.ok) {
          const uploadData = await uploadRes.json();
          setUploadInfo(uploadData);

          if (pageBalance && uploadData.total_slides) {
            setInsufficientPages(pageBalance.page_balance < uploadData.total_slides);
          }
        }
      } catch (err) {
        console.error('Error fetching data:', err);
      } finally {
        setLoadingBalance(false);
      }
    };

    fetchData();
  }, [uploadId, isAuthenticated, token]);

  useEffect(() => {
    if (pageBalance && uploadInfo?.total_slides) {
      setInsufficientPages(pageBalance.page_balance < uploadInfo.total_slides);
    }
  }, [pageBalance, uploadInfo]);

  // Poll balance every 10s when authenticated
  useEffect(() => {
    if (!isAuthenticated || !token) return;

    const interval = setInterval(async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/api/balance`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.ok) {
          const data = await res.json();
          if (!pageBalance || data.page_balance !== pageBalance.page_balance) {
            setPageBalance(data);
            if (pageBalance && data.page_balance > pageBalance.page_balance) {
              setBalanceUpdatedMsg(true);
              setTimeout(() => setBalanceUpdatedMsg(false), 5000);
            }
          }
        }
      } catch (err) {
        console.error('Balance poll error:', err);
      }
    }, 10000);

    return () => clearInterval(interval);
  }, [isAuthenticated, token, pageBalance]);

  useEffect(() => {
    if (!uploadId || !selectedLanguage) return;

    let eventSource: EventSource | null = null;
    let pollInterval: NodeJS.Timeout | null = null;
    let isCleaningUp = false;

    const startGeneration = async () => {
      try {
        const token = localStorage.getItem('access_token');
        const response = await fetch(`${API_BASE_URL}/api/generate`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
          },
          body: JSON.stringify({
            upload_id: uploadId,
            week_number: 1,
            subject: null,
            language: selectedLanguage,
          }),
        });

        if (!response.ok) {
          const errData = await response.json().catch(() => ({}));
          if (response.status === 402) {
            throw new Error(errData.detail || '页面余额为0，请先充值。');
          } else if (response.status === 401) {
            throw new Error('请先登录');
          }
          throw new Error(errData.detail || '启动生成失败');
        }

        const data = await response.json();

        // Track partial generation info
        if (data.pages_remaining && data.pages_remaining > 0) {
          setPartialGeneration({
            pagesGenerated: data.pages_generated,
            totalPages: data.total_pages,
            pagesRemaining: data.pages_remaining,
          });
        }

        // Immediately update displayed balance from the generate response
        if (data.new_balance !== undefined && data.new_balance !== null) {
          setPageBalance(prev => prev ? { ...prev, page_balance: data.new_balance } : prev);
        }

        if (!data.job_id) {
          throw new Error(t('No job_id returned from server', '服务器未返回job_id'));
        }

        setJobId(data.job_id);
        await new Promise(resolve => setTimeout(resolve, 500));

        const updateProgress = (statusData: any) => {
          if (isCleaningUp) return;

          let mappedStatus: 'pending' | 'processing' | 'completed' | 'failed' = 'processing';
          if (statusData.status === 'PENDING') mappedStatus = 'pending';
          else if (statusData.status === 'PROCESSING') mappedStatus = 'processing';
          else if (statusData.status === 'DONE') mappedStatus = 'completed';
          else if (statusData.status === 'FAILED') mappedStatus = 'failed';

          setProgress({
            status: mappedStatus,
            current_page: statusData.progress,
            total_pages: 100,
            message: statusData.current_step || t('Processing...', '处理中...'),
            doc_id: statusData.doc_id
          });

          if (statusData.status === 'DONE' && statusData.doc_id) {
            if (!isAuthenticated) {
              sessionStorage.setItem('guest_doc_id', statusData.doc_id);
              sessionStorage.setItem('guest_upload_id', uploadId);
            }
            setTimeout(() => {
              if (!isCleaningUp) {
                router.push(`/study/${statusData.doc_id}`);
              }
            }, 2000);
          }

          if (statusData.status === 'FAILED') {
            let errorMessage = statusData.error_message || t('Generation failed', '生成失败');
            if (statusData.error_message === 'Cancelled by user') {
              errorMessage = t('Generation cancelled by user', '用户取消生成');
            }
            setError(errorMessage);
          }
        };

        const startPolling = () => {
          if (pollInterval) return;
          pollInterval = setInterval(async () => {
            if (isCleaningUp) {
              if (pollInterval) clearInterval(pollInterval);
              return;
            }
            try {
              const statusResponse = await fetch(`${API_BASE_URL}/api/job/${data.job_id}/status`);
              if (statusResponse.ok) {
                const statusData = await statusResponse.json();
                updateProgress(statusData);
                if (statusData.status === 'DONE' || statusData.status === 'FAILED') {
                  if (pollInterval) {
                    clearInterval(pollInterval);
                    pollInterval = null;
                  }
                }
              }
            } catch (pollErr) {
              console.error('Error polling job status:', pollErr);
            }
          }, 3000);
        };

        try {
          eventSource = new EventSource(`${API_BASE_URL}/api/logs/${data.job_id}`);
          eventSource.onmessage = (event) => {
            try {
              const sseData = JSON.parse(event.data);
              updateProgress(sseData);
            } catch (err) {
              console.error('Error parsing SSE data:', err);
            }
          };
          eventSource.onerror = () => {
            if (eventSource) {
              eventSource.close();
              eventSource = null;
            }
            startPolling();
          };
        } catch (sseErr) {
          startPolling();
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : '启动生成失败');
      }
    };

    startGeneration();

    return () => {
      isCleaningUp = true;
      if (eventSource) eventSource.close();
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [uploadId, router, selectedLanguage]);

  const getProgressPercentage = () => {
    if (!progress.current_page || !progress.total_pages) return 0;
    return Math.round((progress.current_page / progress.total_pages) * 100);
  };

  const handleCancel = async () => {
    if (!jobId || isCancelling) return;
    if (!confirm(t('Are you sure you want to cancel this generation?', '您确定要取消此生成吗？'))) return;

    setIsCancelling(true);
    try {
      const response = await fetch(`${API_BASE_URL}/api/cancel/${jobId}`, { method: 'POST' });
      if (response.ok) {
        setError(t('Generation cancelled by user', '用户取消生成'));
        setProgress({ ...progress, status: 'failed' });
      } else {
        throw new Error(t('Failed to cancel generation', '取消生成失败'));
      }
    } catch (err) {
      alert(t('Failed to cancel generation. Please try again.', '取消生成失败。请重试。'));
    } finally {
      setIsCancelling(false);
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
        padding: '24px',
      }}>
        <div style={{ maxWidth: '600px', width: '100%' }}>
          <div style={{
            backgroundColor: 'rgba(255, 255, 255, 0.05)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            borderRadius: '16px',
            padding: '40px 32px',
            backdropFilter: 'blur(20px)',
          }}>

            {/* Language Selection */}
            {!selectedLanguage ? (
              <div style={{ textAlign: 'center' }}>
                <h1 style={{ fontSize: '28px', fontWeight: 800, color: '#ffffff', marginBottom: '12px' }}>
                  {t('Choose Output Language', '选择输出语言')}
                </h1>
                <p style={{ fontSize: '15px', color: 'rgba(255, 255, 255, 0.6)', marginBottom: '28px' }}>
                  {t('Select the language format for your Magic Learning document', '请选择魔法学习文档的语言格式')}
                </p>

                {/* Top-up QR Code + Balance Info - always visible */}
                <div style={{
                  marginBottom: '24px',
                  padding: '20px',
                  backgroundColor: 'rgba(234, 179, 8, 0.08)',
                  border: '1px solid rgba(234, 179, 8, 0.2)',
                  borderRadius: '12px',
                  textAlign: 'left',
                }}>
                  {/* Balance info if available */}
                  {pageBalance && (
                    <div style={{ marginBottom: '12px' }}>
                      <p style={{ color: pageBalance.page_balance > 0 ? '#22c55e' : '#ef4444', fontWeight: 700, fontSize: '15px', margin: '0 0 4px 0' }}>
                        {t('Page Balance', '页面余额')}: {pageBalance.page_balance} {t('pages', '页')}
                      </p>
                      {uploadInfo?.total_slides && (
                        <p style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '13px', margin: 0 }}>
                          {t('Document requires', '文档需要')}: {uploadInfo.total_slides} {t('pages', '页')}
                          {insufficientPages && pageBalance.page_balance > 0 && (
                            <span style={{ color: '#fbbf24' }}> — 可先生成前{pageBalance.page_balance}页</span>
                          )}
                          {pageBalance.page_balance <= 0 && (
                            <span style={{ color: '#ef4444' }}> — 请先充值再生成</span>
                          )}
                        </p>
                      )}
                    </div>
                  )}

                  {/* QR code - always shown */}
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '16px',
                    padding: '12px',
                    backgroundColor: 'rgba(255, 255, 255, 0.03)',
                    borderRadius: '10px',
                  }}>
                    <img
                      src="/images/alipay-qr.png"
                      alt="Alipay QR Code"
                      style={{ width: '130px', height: '130px', borderRadius: '8px', background: '#fff', padding: '4px' }}
                    />
                    <div>
                      <p style={{ color: '#fbbf24', fontWeight: 700, fontSize: '16px', margin: '0 0 6px 0' }}>
                        用支付宝扫码充值
                      </p>
                      <p style={{ color: 'rgba(255, 255, 255, 0.8)', fontSize: '14px', margin: '0 0 4px 0' }}>
                        ¥39.9 = 100页
                      </p>
                      <p style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '12px', margin: 0 }}>
                        备注填写注册邮箱
                      </p>
                    </div>
                  </div>

                  {balanceUpdatedMsg && (
                    <div style={{
                      marginTop: '10px',
                      padding: '8px 12px',
                      backgroundColor: 'rgba(34, 197, 94, 0.15)',
                      border: '1px solid rgba(34, 197, 94, 0.3)',
                      borderRadius: '6px',
                    }}>
                      <p style={{ color: '#22c55e', fontWeight: 600, fontSize: '13px', margin: 0 }}>
                        充值成功！余额已更新
                      </p>
                    </div>
                  )}
                </div>

                {/* Language Options */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginBottom: '24px' }}>
                  <button
                    onClick={() => !(pageBalance && pageBalance.page_balance <= 0) && setSelectedLanguage('zh-bilingual')}
                    disabled={!!(pageBalance && pageBalance.page_balance <= 0)}
                    style={{
                      padding: '20px',
                      backgroundColor: (pageBalance && pageBalance.page_balance <= 0) ? 'rgba(255, 255, 255, 0.02)' : 'rgba(251, 191, 36, 0.1)',
                      border: `1px solid ${(pageBalance && pageBalance.page_balance <= 0) ? 'rgba(255, 255, 255, 0.05)' : 'rgba(251, 191, 36, 0.25)'}`,
                      borderRadius: '12px',
                      textAlign: 'left',
                      cursor: (pageBalance && pageBalance.page_balance <= 0) ? 'not-allowed' : 'pointer',
                      opacity: (pageBalance && pageBalance.page_balance <= 0) ? 0.5 : 1,
                      transition: 'all 0.2s ease',
                    }}
                  >
                    <div style={{ fontSize: '24px', marginBottom: '8px' }}>🇨🇳</div>
                    <div style={{ color: '#ffffff', fontWeight: 700, fontSize: '16px', marginBottom: '4px' }}>
                      {t('Chinese + English', '中文 + 英文术语')}
                    </div>
                    <div style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '13px' }}>
                      {t('Chinese explanations with English technical terms', '中文讲解，括号内附英文专业术语')}
                    </div>
                    {insufficientPages && pageBalance && pageBalance.page_balance > 0 && uploadInfo?.total_slides && (
                      <div style={{ color: '#fbbf24', fontSize: '12px', marginTop: '8px' }}>
                        将生成前{pageBalance.page_balance}页（共{uploadInfo.total_slides}页）
                      </div>
                    )}
                  </button>

                  <button
                    onClick={() => !(pageBalance && pageBalance.page_balance <= 0) && setSelectedLanguage('en')}
                    disabled={!!(pageBalance && pageBalance.page_balance <= 0)}
                    style={{
                      padding: '20px',
                      backgroundColor: (pageBalance && pageBalance.page_balance <= 0) ? 'rgba(255, 255, 255, 0.02)' : 'rgba(255, 255, 255, 0.05)',
                      border: `1px solid ${(pageBalance && pageBalance.page_balance <= 0) ? 'rgba(255, 255, 255, 0.05)' : 'rgba(255, 255, 255, 0.1)'}`,
                      borderRadius: '12px',
                      textAlign: 'left',
                      cursor: (pageBalance && pageBalance.page_balance <= 0) ? 'not-allowed' : 'pointer',
                      opacity: (pageBalance && pageBalance.page_balance <= 0) ? 0.5 : 1,
                      transition: 'all 0.2s ease',
                    }}
                  >
                    <div style={{ fontSize: '24px', marginBottom: '8px' }}>🇬🇧</div>
                    <div style={{ color: '#ffffff', fontWeight: 700, fontSize: '16px', marginBottom: '4px' }}>
                      {t('English Only', '纯英文')}
                    </div>
                    <div style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '13px' }}>
                      {t('Full English explanations with no Chinese', '全英文讲解，无中文内容')}
                    </div>
                    {insufficientPages && pageBalance && pageBalance.page_balance > 0 && uploadInfo?.total_slides && (
                      <div style={{ color: '#fbbf24', fontSize: '12px', marginTop: '8px' }}>
                        将生成前{pageBalance.page_balance}页（共{uploadInfo.total_slides}页）
                      </div>
                    )}
                  </button>
                </div>

                <button
                  onClick={() => router.push('/library')}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '12px 24px',
                    backgroundColor: 'transparent',
                    border: '1px solid rgba(255, 255, 255, 0.15)',
                    borderRadius: '8px',
                    color: 'rgba(255, 255, 255, 0.7)',
                    fontSize: '14px',
                    fontWeight: 500,
                    cursor: 'pointer',
                  }}
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <line x1="19" y1="12" x2="5" y2="12" />
                    <polyline points="12 19 5 12 12 5" />
                  </svg>
                  {t('Back to Library', '返回文库')}
                </button>
              </div>
            ) : (
              <>
                {/* Generation Progress */}
                <div style={{ textAlign: 'center', marginBottom: '32px' }}>
                  <h1 style={{ fontSize: '28px', fontWeight: 800, color: '#ffffff', marginBottom: '12px' }}>
                    {t('Generating Magic Learning', '生成魔法学习中')}
                  </h1>
                  <p style={{ fontSize: '15px', color: 'rgba(255, 255, 255, 0.6)' }}>
                    {t('Please wait while we process your document', '请稍候，我们正在处理您的文档')}
                  </p>
                </div>

                {/* Notice */}
                <div style={{
                  marginBottom: '28px',
                  padding: '16px 20px',
                  backgroundColor: 'rgba(234, 179, 8, 0.1)',
                  border: '1px solid rgba(234, 179, 8, 0.25)',
                  borderRadius: '10px',
                }}>
                  <p style={{ color: '#fbbf24', fontWeight: 700, fontSize: '14px', marginBottom: '6px' }}>
                    {t('Important: Generation takes time', '重要提示：生成需要时间')}
                  </p>
                  <p style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '13px', margin: 0 }}>
                    {t('A 60-page document typically takes about 28 minutes. Please do not close this page.', '一个60页的文档通常需要约28分钟。请不要关闭此页面。')}
                  </p>
                </div>

                {/* Partial Generation Notice */}
                {partialGeneration && partialGeneration.pagesRemaining > 0 && (
                  <div style={{
                    marginBottom: '28px',
                    padding: '16px 20px',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    border: '1px solid rgba(59, 130, 246, 0.25)',
                    borderRadius: '10px',
                  }}>
                    <p style={{ color: '#60a5fa', fontWeight: 700, fontSize: '14px', marginBottom: '6px' }}>
                      部分生成
                    </p>
                    <p style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '13px', marginBottom: '12px' }}>
                      正在生成前{partialGeneration.pagesGenerated}页（共{partialGeneration.totalPages}页）。剩余{partialGeneration.pagesRemaining}页需要充值后生成。
                    </p>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                      <img
                        src="/images/alipay-qr.png"
                        alt="Alipay QR Code"
                        style={{ width: '100px', height: '100px', borderRadius: '8px', background: '#fff', padding: '4px' }}
                      />
                      <div>
                        <p style={{ color: '#60a5fa', fontWeight: 700, fontSize: '13px', margin: '0 0 4px 0' }}>
                          用支付宝扫码支付
                        </p>
                        <p style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '12px', margin: 0 }}>
                          ¥39.9 = 100页，备注填写注册邮箱
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* Status Icon */}
                <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '28px' }}>
                  {progress.status === 'completed' ? (
                    <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="#22c55e" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                      <polyline points="22 4 12 14.01 9 11.01" />
                    </svg>
                  ) : error ? (
                    <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="#ef4444" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <circle cx="12" cy="12" r="10" />
                      <line x1="15" y1="9" x2="9" y2="15" />
                      <line x1="9" y1="9" x2="15" y2="15" />
                    </svg>
                  ) : (
                    <div style={{
                      width: '64px',
                      height: '64px',
                      border: '4px solid rgba(251, 191, 36, 0.3)',
                      borderTopColor: '#fbbf24',
                      borderRadius: '50%',
                      animation: 'spin 1s linear infinite',
                    }} />
                  )}
                </div>

                {/* Progress Bar */}
                {!error && progress.status !== 'completed' && (
                  <div style={{ marginBottom: '28px' }}>
                    <div style={{
                      height: '8px',
                      backgroundColor: 'rgba(255, 255, 255, 0.1)',
                      borderRadius: '4px',
                      overflow: 'hidden',
                      marginBottom: '12px',
                    }}>
                      <div style={{
                        height: '100%',
                        width: `${getProgressPercentage()}%`,
                        background: 'linear-gradient(90deg, #fbbf24, #f59e0b)',
                        borderRadius: '4px',
                        transition: 'width 0.3s ease',
                      }} />
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '13px' }}>
                        {progress.message}
                      </span>
                      <span style={{ color: '#fbbf24', fontWeight: 700, fontSize: '14px' }}>
                        {getProgressPercentage()}%
                      </span>
                    </div>
                  </div>
                )}

                {/* Error Message */}
                {error && (
                  <div style={{
                    marginBottom: '24px',
                    padding: '14px 16px',
                    backgroundColor: 'rgba(239, 68, 68, 0.1)',
                    border: '1px solid rgba(239, 68, 68, 0.25)',
                    borderRadius: '10px',
                    textAlign: 'center',
                  }}>
                    <p style={{ color: '#ef4444', fontWeight: 600, fontSize: '14px', margin: 0 }}>{error}</p>
                  </div>
                )}

                {/* Success Message */}
                {progress.status === 'completed' && (
                  <div style={{
                    marginBottom: '24px',
                    padding: '14px 16px',
                    backgroundColor: 'rgba(34, 197, 94, 0.1)',
                    border: '1px solid rgba(34, 197, 94, 0.25)',
                    borderRadius: '10px',
                    textAlign: 'center',
                  }}>
                    <p style={{ color: '#22c55e', fontWeight: 600, fontSize: '14px', margin: 0 }}>
                      {t('Generation completed! Redirecting to study page...', '生成完成！正在跳转到学习页面...')}
                    </p>
                  </div>
                )}

                {/* Action Buttons */}
                <div style={{ display: 'flex', gap: '12px' }}>
                  <button
                    onClick={() => router.push('/library')}
                    style={{
                      flex: 1,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: '8px',
                      padding: '14px',
                      backgroundColor: 'transparent',
                      border: '1px solid rgba(255, 255, 255, 0.15)',
                      borderRadius: '10px',
                      color: 'rgba(255, 255, 255, 0.7)',
                      fontSize: '15px',
                      fontWeight: 600,
                      cursor: 'pointer',
                    }}
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <line x1="19" y1="12" x2="5" y2="12" />
                      <polyline points="12 19 5 12 12 5" />
                    </svg>
                    {t('Back', '返回')}
                  </button>

                  {(progress.status === 'processing' || progress.status === 'pending') && !error && jobId && (
                    <button
                      onClick={handleCancel}
                      disabled={isCancelling}
                      style={{
                        flex: 1,
                        padding: '14px',
                        backgroundColor: 'rgba(239, 68, 68, 0.1)',
                        border: '1px solid rgba(239, 68, 68, 0.25)',
                        borderRadius: '10px',
                        color: '#ef4444',
                        fontSize: '15px',
                        fontWeight: 600,
                        cursor: isCancelling ? 'not-allowed' : 'pointer',
                        opacity: isCancelling ? 0.7 : 1,
                      }}
                    >
                      {isCancelling ? t('Cancelling...', '取消中...') : t('Cancel', '取消')}
                    </button>
                  )}

                  {progress.status === 'completed' && progress.doc_id && (
                    <button
                      onClick={() => router.push(`/study/${progress.doc_id}`)}
                      style={{
                        flex: 1,
                        padding: '14px',
                        background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                        border: 'none',
                        borderRadius: '10px',
                        color: '#1e293b',
                        fontSize: '15px',
                        fontWeight: 700,
                        cursor: 'pointer',
                      }}
                    >
                      {t('View Magic Learning', '查看魔法学习')}
                    </button>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
