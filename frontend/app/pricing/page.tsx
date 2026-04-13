"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { useLanguage } from "@/context/LanguageContext";
import { useAuth } from "@/context/AuthContext";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface PageBalance {
  page_balance: number;
  total_pages_used: number;
  total_pages_purchased: number;
}

interface PendingOrder {
  order_id: string;
  order_code: string;
  amount: number;
  pages: number;
  status: string;
}

type OrderStep = "idle" | "showing_code" | "claimed" | "verified";

export default function PricingPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const { isAuthenticated, token } = useAuth();
  const [balance, setBalance] = useState<PageBalance | null>(null);
  const [loading, setLoading] = useState(true);

  // Order flow state
  const [orderStep, setOrderStep] = useState<OrderStep>("idle");
  const [pendingOrder, setPendingOrder] = useState<PendingOrder | null>(null);
  const [creatingOrder, setCreatingOrder] = useState(false);
  const [claimingPaid, setClaimingPaid] = useState(false);
  const [orderError, setOrderError] = useState<string | null>(null);
  const pollRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    if (isAuthenticated && token) {
      fetchBalance();
    } else {
      setLoading(false);
    }
  }, [isAuthenticated, token]);

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  const fetchBalance = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/balance`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const data = await response.json();
        setBalance(data);
      }
    } catch (error) {
      console.error('Failed to fetch balance:', error);
    } finally {
      setLoading(false);
    }
  };

  const createOrder = async () => {
    setCreatingOrder(true);
    setOrderError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/orders/create`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({ pages: 100 }),
      });
      if (response.ok) {
        const data = await response.json();
        setPendingOrder(data);
        setOrderStep("showing_code");
      } else {
        const errData = await response.json().catch(() => null);
        setOrderError(errData?.detail || t('Failed to create order', '创建订单失败'));
      }
    } catch (error) {
      console.error('Failed to create order:', error);
      setOrderError(t('Network error, please try again', '网络错误，请重试'));
    } finally {
      setCreatingOrder(false);
    }
  };

  const claimPaid = async () => {
    if (!pendingOrder) return;
    setClaimingPaid(true);
    setOrderError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/orders/${pendingOrder.order_id}/claim`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({ transaction_note: pendingOrder.order_code }),
      });
      if (response.ok) {
        setOrderStep("claimed");
        startPolling();
      } else {
        const errData = await response.json().catch(() => null);
        setOrderError(errData?.detail || t('Failed to submit payment claim', '提交支付凭证失败'));
      }
    } catch (error) {
      console.error('Failed to claim payment:', error);
      setOrderError(t('Network error, please try again', '网络错误，请重试'));
    } finally {
      setClaimingPaid(false);
    }
  };

  const startPolling = () => {
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      if (!pendingOrder) return;
      try {
        const response = await fetch(`${API_BASE_URL}/api/orders/status/${pendingOrder.order_id}`, {
          headers: { 'Authorization': `Bearer ${token}` },
        });
        if (response.ok) {
          const data = await response.json();
          if (data.status === "verified") {
            setOrderStep("verified");
            setBalance(prev => prev ? { ...prev, page_balance: data.page_balance } : prev);
            if (pollRef.current) clearInterval(pollRef.current);
          }
        }
      } catch (error) {
        console.error('Poll error:', error);
      }
    }, 10000);
  };

  const resetOrder = () => {
    setOrderStep("idle");
    setPendingOrder(null);
    if (pollRef.current) clearInterval(pollRef.current);
    fetchBalance();
  };

  const hasBalance = balance && balance.page_balance > 0;

  return (
    <div style={{ minHeight: '100vh' }}>
      {/* Background */}
      <div style={{
        position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
        backgroundImage: 'url(/images/library-bg.jpg)', backgroundSize: 'cover', backgroundPosition: 'center', zIndex: -2,
      }} />
      <div style={{
        position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
        backgroundColor: 'rgba(15, 23, 42, 0.9)', zIndex: -1,
      }} />

      <div style={{ padding: '100px 24px 60px', maxWidth: '700px', margin: '0 auto' }}>
        {/* Header */}
        <div style={{ textAlign: 'center', marginBottom: '40px' }}>
          <h1 style={{ fontSize: '36px', fontWeight: 800, color: '#ffffff', marginBottom: '12px' }}>
            {t('Pricing', '定价')}
          </h1>
          <p style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '16px' }}>
            {t('Simple pricing, no surprises', '简单定价，没有隐藏费用')}
          </p>
        </div>

        {/* Current Balance */}
        {isAuthenticated && balance && (
          <div style={{
            backgroundColor: 'rgba(251, 191, 36, 0.1)',
            border: '1px solid rgba(251, 191, 36, 0.25)',
            borderRadius: '12px', padding: '20px 24px', marginBottom: '32px',
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          }}>
            <div>
              <div style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '14px', marginBottom: '4px' }}>
                {t('Your Balance', '你的余额')}
              </div>
              <div style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '13px' }}>
                {t('Used:', '已使用:')} {balance.total_pages_used} {t('pages', '页')}
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
              <div style={{ color: '#fbbf24', fontSize: '32px', fontWeight: 800 }}>
                {balance.page_balance} <span style={{ fontSize: '16px', fontWeight: 500 }}>{t('pages', '页')}</span>
              </div>
              {hasBalance && (
                <button
                  onClick={() => router.push('/upload')}
                  style={{
                    padding: '10px 20px',
                    background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                    border: 'none', borderRadius: '8px', color: '#1e293b',
                    fontSize: '14px', fontWeight: 700, cursor: 'pointer',
                  }}
                >
                  {t('Use Now', '立即使用')}
                </button>
              )}
            </div>
          </div>
        )}

        {/* Pricing Flow */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginBottom: '40px' }}>

          {/* Step 1: Free Trial */}
          <div style={{
            backgroundColor: 'rgba(34, 197, 94, 0.08)',
            border: '2px solid rgba(34, 197, 94, 0.3)',
            borderRadius: '16px', padding: '28px', position: 'relative',
          }}>
            <div style={{
              position: 'absolute', top: '-12px', left: '24px',
              backgroundColor: '#22c55e', color: '#ffffff',
              padding: '4px 16px', borderRadius: '20px', fontSize: '12px', fontWeight: 700,
            }}>
              {t('STEP 1', '第一步')}
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', marginTop: '8px' }}>
              <div>
                <h3 style={{ color: '#22c55e', fontSize: '22px', fontWeight: 800, margin: 0 }}>
                  {t('Free Trial', '免费试用')}
                </h3>
                <p style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '14px', marginTop: '6px', marginBottom: 0 }}>
                  {t('Register and get 30 free pages instantly', '注册即获30页免费额度')}
                </p>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ color: '#ffffff', fontSize: '36px', fontWeight: 800 }}>30</div>
                <div style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '14px' }}>
                  {t('FREE pages', '免费页')}
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '16px', marginBottom: '20px', flexWrap: 'wrap' }}>
              {[
                t('All features included', '包含所有功能'),
                t('No credit card required', '无需信用卡'),
                t('Never expires', '永不过期'),
              ].map((feature, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#22c55e" strokeWidth="3">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                  <span style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '13px' }}>{feature}</span>
                </div>
              ))}
            </div>

            {!isAuthenticated ? (
              <button
                onClick={() => router.push('/register')}
                style={{
                  width: '100%', padding: '16px',
                  background: 'linear-gradient(135deg, #22c55e, #16a34a)',
                  border: 'none', borderRadius: '12px', color: '#ffffff',
                  fontSize: '17px', fontWeight: 700, cursor: 'pointer',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '10px',
                }}
              >
                {t('Start Free Trial - Register Now', '开始免费试用 - 立即注册')}
              </button>
            ) : hasBalance ? (
              <button
                onClick={() => router.push('/upload')}
                style={{
                  width: '100%', padding: '16px',
                  background: 'linear-gradient(135deg, #22c55e, #16a34a)',
                  border: 'none', borderRadius: '12px', color: '#ffffff',
                  fontSize: '17px', fontWeight: 700, cursor: 'pointer',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '10px',
                }}
              >
                {t('Upload Document & Start Learning', '上传文档开始学习')}
              </button>
            ) : (
              <div style={{
                width: '100%', padding: '16px',
                backgroundColor: 'rgba(34, 197, 94, 0.15)',
                border: '1px solid rgba(34, 197, 94, 0.3)',
                borderRadius: '12px', color: '#22c55e',
                fontSize: '15px', fontWeight: 600, textAlign: 'center',
              }}>
                {t('Free trial used - Top up below to continue', '免费试用已用完 - 请在下方充值')}
              </div>
            )}
          </div>

          {/* Arrow */}
          <div style={{ display: 'flex', justifyContent: 'center', padding: '8px 0' }}>
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,0.3)" strokeWidth="2">
              <line x1="12" y1="5" x2="12" y2="19" />
              <polyline points="19 12 12 19 5 12" />
            </svg>
          </div>

          {/* Step 2: Top Up with Order Code Flow */}
          <div style={{
            backgroundColor: 'rgba(251, 191, 36, 0.1)',
            border: '2px solid rgba(251, 191, 36, 0.3)',
            borderRadius: '16px', padding: '28px', position: 'relative',
          }}>
            <div style={{
              position: 'absolute', top: '-12px', left: '24px',
              backgroundColor: '#fbbf24', color: '#1e293b',
              padding: '4px 16px', borderRadius: '20px', fontSize: '12px', fontWeight: 700,
            }}>
              {t('STEP 2', '第二步')}
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', marginTop: '8px' }}>
              <div>
                <h3 style={{ color: '#fbbf24', fontSize: '22px', fontWeight: 800, margin: 0 }}>
                  {t('Top Up Pages', '充值页面')}
                </h3>
                <p style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '14px', marginTop: '6px', marginBottom: 0 }}>
                  {t('Need more? Top up anytime', '需要更多？随时充值')}
                </p>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ color: '#fbbf24', fontSize: '28px', fontWeight: 800 }}>¥39.9</div>
                <div style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '14px' }}>
                  / 100 {t('pages', '页')}
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', gap: '16px', marginBottom: '20px', flexWrap: 'wrap' }}>
              {[
                t('Pages never expire', '页面永不过期'),
                t('Top up anytime', '随时可充值'),
                t('Instant activation', '即时到账'),
              ].map((feature, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" strokeWidth="3">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                  <span style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '13px' }}>{feature}</span>
                </div>
              ))}
            </div>

            {/* Order Flow States */}
            {!isAuthenticated ? (
              <button
                onClick={() => router.push('/login')}
                style={{
                  width: '100%', padding: '16px',
                  background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                  border: 'none', borderRadius: '12px', color: '#1e293b',
                  fontSize: '17px', fontWeight: 700, cursor: 'pointer',
                }}
              >
                {t('Login to Buy Pages', '登录后购买页面')}
              </button>
            ) : orderStep === "idle" ? (
              <>
              <button
                onClick={createOrder}
                disabled={creatingOrder}
                style={{
                  width: '100%', padding: '16px',
                  background: creatingOrder ? 'rgba(251, 191, 36, 0.3)' : 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                  border: 'none', borderRadius: '12px', color: '#1e293b',
                  fontSize: '17px', fontWeight: 700,
                  cursor: creatingOrder ? 'not-allowed' : 'pointer',
                }}
              >
                {creatingOrder
                  ? t('Creating Order...', '正在创建订单...')
                  : t('Buy 100 Pages - ¥39.9', '购买100页 - ¥39.9')}
              </button>
              {orderError && (
                <div style={{
                  marginTop: '12px', padding: '12px 16px',
                  backgroundColor: 'rgba(239, 68, 68, 0.1)',
                  border: '1px solid rgba(239, 68, 68, 0.3)',
                  borderRadius: '8px', color: '#ef4444', fontSize: '14px', fontWeight: 600,
                }}>
                  {orderError}
                </div>
              )}
              </>
            ) : orderStep === "showing_code" && pendingOrder ? (
              <div>
                {/* Order Code Display */}
                <div style={{
                  backgroundColor: 'rgba(255, 255, 255, 0.1)',
                  border: '2px dashed rgba(251, 191, 36, 0.5)',
                  borderRadius: '12px', padding: '24px', textAlign: 'center', marginBottom: '16px',
                }}>
                  <div style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '14px', marginBottom: '8px' }}>
                    {t('Your Order Code', '你的订单码')}
                  </div>
                  <div style={{
                    color: '#fbbf24', fontSize: '48px', fontWeight: 900,
                    letterSpacing: '8px', fontFamily: 'monospace',
                  }}>
                    {pendingOrder.order_code}
                  </div>
                  <div style={{
                    color: '#ef4444', fontSize: '14px', fontWeight: 700, marginTop: '12px',
                  }}>
                    {t('Include this code in Alipay payment note!', '请在支付宝转账备注中填写此码！')}
                  </div>
                </div>

                {/* QR + Instructions side by side */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '16px' }}>
                  <div style={{ textAlign: 'center' }}>
                    <div style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '14px', marginBottom: '8px' }}>
                      {t('Alipay', '支付宝')}
                    </div>
                    <div style={{
                      width: '160px', height: '160px',
                      backgroundColor: 'rgba(255, 255, 255, 0.1)',
                      borderRadius: '12px', margin: '0 auto',
                      display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden',
                    }}>
                      <img
                        src="/images/alipay-qr.png"
                        alt="Alipay QR Code"
                        style={{ width: '100%', height: '100%', objectFit: 'contain' }}
                        onError={(e) => { e.currentTarget.style.display = 'none'; }}
                      />
                    </div>
                    <div style={{ color: '#fbbf24', fontSize: '18px', fontWeight: 700, marginTop: '8px' }}>
                      ¥{pendingOrder.amount}
                    </div>
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', justifyContent: 'center' }}>
                    {[
                      t('1. Scan QR with Alipay', '1. 用支付宝扫码'),
                      t(`2. Pay ¥${pendingOrder.amount}`, `2. 支付 ¥${pendingOrder.amount}`),
                      t(`3. Put "${pendingOrder.order_code}" in note`, `3. 备注填写 "${pendingOrder.order_code}"`),
                      t('4. Click "I\'ve Paid" below', '4. 点击下方"我已支付"'),
                    ].map((step, i) => (
                      <div key={i} style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '13px' }}>
                        {step}
                      </div>
                    ))}
                  </div>
                </div>

                {/* I've Paid button */}
                <button
                  onClick={claimPaid}
                  disabled={claimingPaid}
                  style={{
                    width: '100%', padding: '16px',
                    background: claimingPaid ? 'rgba(34, 197, 94, 0.3)' : 'linear-gradient(135deg, #22c55e, #16a34a)',
                    border: 'none', borderRadius: '12px', color: '#ffffff',
                    fontSize: '17px', fontWeight: 700,
                    cursor: claimingPaid ? 'not-allowed' : 'pointer', marginBottom: '8px',
                  }}
                >
                  {claimingPaid
                    ? t('Submitting...', '提交中...')
                    : t("I've Paid", '我已支付')}
                </button>
                <button
                  onClick={resetOrder}
                  style={{
                    width: '100%', padding: '10px',
                    background: 'transparent', border: '1px solid rgba(255,255,255,0.15)',
                    borderRadius: '8px', color: 'rgba(255,255,255,0.5)',
                    fontSize: '13px', cursor: 'pointer',
                  }}
                >
                  {t('Cancel', '取消')}
                </button>
                {orderError && (
                  <div style={{
                    marginTop: '12px', padding: '12px 16px',
                    backgroundColor: 'rgba(239, 68, 68, 0.1)',
                    border: '1px solid rgba(239, 68, 68, 0.3)',
                    borderRadius: '8px', color: '#ef4444', fontSize: '14px', fontWeight: 600,
                  }}>
                    {orderError}
                  </div>
                )}
              </div>
            ) : orderStep === "claimed" ? (
              <div style={{
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                border: '1px solid rgba(59, 130, 246, 0.3)',
                borderRadius: '12px', padding: '24px', textAlign: 'center',
              }}>
                <div style={{
                  width: '48px', height: '48px', borderRadius: '50%',
                  border: '3px solid #3b82f6', borderTopColor: 'transparent',
                  margin: '0 auto 16px',
                  animation: 'spin 1s linear infinite',
                }} />
                <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
                <div style={{ color: '#3b82f6', fontSize: '18px', fontWeight: 700, marginBottom: '8px' }}>
                  {t('Waiting for Verification...', '等待验证中...')}
                </div>
                <div style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '14px' }}>
                  {t('Admin will verify your payment shortly. This page auto-updates.',
                    '管理员会尽快验证您的支付，此页面会自动更新。')}
                </div>
                {pendingOrder && (
                  <div style={{ color: 'rgba(255, 255, 255, 0.4)', fontSize: '13px', marginTop: '12px' }}>
                    {t('Order code:', '订单码:')} <span style={{ color: '#fbbf24', fontFamily: 'monospace' }}>{pendingOrder.order_code}</span>
                  </div>
                )}
              </div>
            ) : orderStep === "verified" ? (
              <div style={{
                backgroundColor: 'rgba(34, 197, 94, 0.1)',
                border: '1px solid rgba(34, 197, 94, 0.3)',
                borderRadius: '12px', padding: '24px', textAlign: 'center',
              }}>
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#22c55e" strokeWidth="2.5" style={{ margin: '0 auto 12px', display: 'block' }}>
                  <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                  <polyline points="22 4 12 14.01 9 11.01" />
                </svg>
                <div style={{ color: '#22c55e', fontSize: '18px', fontWeight: 700, marginBottom: '8px' }}>
                  {t('Payment Verified!', '支付已验证！')}
                </div>
                <div style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '14px', marginBottom: '16px' }}>
                  {pendingOrder?.pages} {t('pages added to your account', '页已充值到您的账户')}
                </div>
                <button
                  onClick={() => { resetOrder(); router.push('/upload'); }}
                  style={{
                    padding: '12px 32px',
                    background: 'linear-gradient(135deg, #22c55e, #16a34a)',
                    border: 'none', borderRadius: '10px', color: '#ffffff',
                    fontSize: '15px', fontWeight: 700, cursor: 'pointer',
                  }}
                >
                  {t('Start Learning', '开始学习')}
                </button>
              </div>
            ) : null}
          </div>
        </div>

        {/* Contact */}
        <div style={{ textAlign: 'center', marginTop: '32px' }}>
          <p style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '14px' }}>
            {t('Questions?', '有问题？')} <a href="mailto:lyzgyh97@icloud.com" style={{ color: '#fbbf24', textDecoration: 'none' }}>lyzgyh97@icloud.com</a>
          </p>
        </div>
      </div>
    </div>
  );
}
