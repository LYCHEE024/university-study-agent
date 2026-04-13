"use client";

import Link from "next/link";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";

export default function Home() {
  const { isAuthenticated } = useAuth();
  const { t } = useLanguage();

  return (
    <div style={{ minHeight: '100vh' }}>
      {/* Full Page Background */}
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
        backgroundColor: 'rgba(15, 23, 42, 0.88)',
        zIndex: -1,
      }} />

      {/* Hero Section */}
      <section style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
      }}>
        <div style={{
          maxWidth: '750px',
          margin: '0 auto',
          padding: '120px 24px 80px',
          textAlign: 'center',
        }}>
          {/* Badge */}
          <div style={{
            display: 'inline-block',
            padding: '8px 20px',
            background: 'rgba(251, 191, 36, 0.12)',
            border: '1px solid rgba(251, 191, 36, 0.25)',
            color: '#fbbf24',
            borderRadius: '20px',
            fontSize: '13px',
            fontWeight: 600,
            marginBottom: '24px',
            letterSpacing: '0.5px',
          }}>
            {t('For University Students', '专为大学生打造')}
          </div>

          {/* Title */}
          <h1 style={{
            fontSize: '52px',
            fontWeight: 800,
            color: '#ffffff',
            marginBottom: '20px',
            lineHeight: 1.15,
          }}>
            {t("Can't Understand Your Lectures?", '课件看不懂？')}
            <span style={{
              display: 'block',
              marginTop: '8px',
              background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
              backgroundClip: 'text',
            }}>
              {t('We Make It Crystal Clear', '我们帮你彻底搞懂')}
            </span>
          </h1>

          {/* Subtitle - More engaging */}
          <p style={{
            fontSize: '18px',
            color: 'rgba(255, 255, 255, 0.85)',
            marginBottom: '32px',
            maxWidth: '600px',
            margin: '0 auto 32px',
            lineHeight: 1.8,
          }}>
            {t(
              "Magic Learning transforms your confusing PPT slides into detailed bilingual study notes — with real examples, clear explanations, and a tutor ready to answer your questions 24/7.",
              "Magic Learning 将你看不懂的PPT课件，转化为详细的双语学习笔记——配有真实案例、清晰解释，还有专业助教随时解答你的疑问。"
            )}
          </p>

          {/* CTA Buttons */}
          <div className="hero-cta" style={{ display: 'flex', gap: '14px', justifyContent: 'center', marginBottom: '32px', flexWrap: 'wrap' }}>
            {isAuthenticated ? (
              <>
                <Link href="/upload" style={{
                  padding: '16px 36px',
                  background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                  color: '#1e293b',
                  textDecoration: 'none',
                  borderRadius: '10px',
                  fontWeight: 700,
                  fontSize: '16px',
                }}>
                  {t('Upload Now', '立即上传')}
                </Link>
                <Link href="/library" style={{
                  padding: '16px 36px',
                  backgroundColor: 'rgba(255, 255, 255, 0.08)',
                  color: '#ffffff',
                  textDecoration: 'none',
                  borderRadius: '10px',
                  fontWeight: 600,
                  fontSize: '16px',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                }}>
                  {t('My Library', '我的文库')}
                </Link>
              </>
            ) : (
              <>
                <Link href="/register" style={{
                  padding: '16px 36px',
                  background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                  color: '#1e293b',
                  textDecoration: 'none',
                  borderRadius: '10px',
                  fontWeight: 700,
                  fontSize: '16px',
                }}>
                  {t('Try 30 Pages Free', '免费试用30页')}
                </Link>
                <Link href="/login" style={{
                  padding: '16px 36px',
                  backgroundColor: 'rgba(255, 255, 255, 0.08)',
                  color: '#ffffff',
                  textDecoration: 'none',
                  borderRadius: '10px',
                  fontWeight: 600,
                  fontSize: '16px',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                }}>
                  {t('Sign In', '登录')}
                </Link>
              </>
            )}
          </div>

          {/* Social Proof */}
          <p style={{
            color: 'rgba(255, 255, 255, 0.5)',
            fontSize: '14px',
          }}>
            {t('No credit card required · Works with any subject', '无需信用卡 · 适用于任何学科')}
          </p>
        </div>
      </section>

      {/* What is Magic Learning Section */}
      <section style={{ padding: '60px 24px 30px' }}>
        <div style={{ maxWidth: '800px', margin: '0 auto', textAlign: 'center' }}>
          <h2 style={{
            fontSize: '32px',
            fontWeight: 800,
            color: '#ffffff',
            marginBottom: '20px',
          }}>
            {t('What is Magic Learning?', '什么是 Magic Learning？')}
          </h2>
          <p style={{
            fontSize: '17px',
            color: 'rgba(255, 255, 255, 0.75)',
            lineHeight: 1.9,
            maxWidth: '700px',
            margin: '0 auto',
          }}>
            {t(
              "We know the struggle: professors upload slides full of jargon, formulas, and concepts that make zero sense. You spend hours Googling, still confused. Magic Learning solves this — upload your slides, and we generate comprehensive study notes in Chinese with English terms preserved, plus real-world examples that actually make sense. It's like having a brilliant senior student explain everything to you.",
              "我们懂你的痛苦：教授上传的课件充满术语、公式和难以理解的概念。你花几个小时搜索，还是一头雾水。Magic Learning 解决这个问题——上传课件，我们生成详细的中文学习笔记并保留英文术语，配有真正能理解的实际案例。就像有一个学霸学长给你一对一讲解。"
            )}
          </p>
        </div>
      </section>

      {/* How It Works Section */}
      <section style={{ padding: '30px 24px' }}>
        <div style={{ maxWidth: '900px', margin: '0 auto' }}>
          <h2 style={{
            fontSize: '28px',
            fontWeight: 700,
            textAlign: 'center',
            marginBottom: '40px',
            color: '#ffffff',
          }}>
            {t('How It Works', '使用流程')}
          </h2>

          {/* Workflow */}
          <div style={{
            display: 'flex',
            alignItems: 'stretch',
            justifyContent: 'center',
            gap: '12px',
            marginBottom: '24px',
            flexWrap: 'wrap',
          }}>
            {/* Step 1 */}
            <div style={{
              flex: 1,
              minWidth: '180px',
              maxWidth: '260px',
              padding: '28px 20px',
              backgroundColor: 'rgba(255, 255, 255, 0.06)',
              borderRadius: '12px',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              textAlign: 'center',
            }}>
              <div style={{ color: '#fbbf24', fontSize: '11px', fontWeight: 700, marginBottom: '12px', letterSpacing: '1.5px' }}>
                STEP 1
              </div>
              <div style={{ color: '#ffffff', fontWeight: 700, fontSize: '20px', marginBottom: '10px' }}>
                {t('Upload', '上传')}
              </div>
              <div style={{ color: 'rgba(255,255,255,0.65)', fontSize: '14px', lineHeight: 1.6 }}>
                {t('Drop your PPT or PDF lecture slides', '上传你的PPT或PDF课件')}
              </div>
            </div>

            <div className="step-arrow" style={{ display: 'flex', alignItems: 'center', color: 'rgba(255,255,255,0.25)', fontSize: '28px', padding: '0 4px' }}>→</div>

            {/* Step 2 */}
            <div style={{
              flex: 1,
              minWidth: '180px',
              maxWidth: '260px',
              padding: '28px 20px',
              backgroundColor: 'rgba(251, 191, 36, 0.1)',
              borderRadius: '12px',
              border: '1px solid rgba(251, 191, 36, 0.25)',
              textAlign: 'center',
            }}>
              <div style={{ color: '#fbbf24', fontSize: '11px', fontWeight: 700, marginBottom: '12px', letterSpacing: '1.5px' }}>
                STEP 2
              </div>
              <div style={{ color: '#ffffff', fontWeight: 700, fontSize: '20px', marginBottom: '10px' }}>
                {t('Transform', '转化')}
              </div>
              <div style={{ color: 'rgba(255,255,255,0.65)', fontSize: '14px', lineHeight: 1.6 }}>
                {t('Generates detailed bilingual notes with examples', '生成详细双语笔记，配有实例解析')}
              </div>
            </div>

            <div className="step-arrow" style={{ display: 'flex', alignItems: 'center', color: 'rgba(255,255,255,0.25)', fontSize: '28px', padding: '0 4px' }}>→</div>

            {/* Step 3 */}
            <div style={{
              flex: 1,
              minWidth: '180px',
              maxWidth: '260px',
              padding: '28px 20px',
              backgroundColor: 'rgba(255, 255, 255, 0.06)',
              borderRadius: '12px',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              textAlign: 'center',
            }}>
              <div style={{ color: '#fbbf24', fontSize: '11px', fontWeight: 700, marginBottom: '12px', letterSpacing: '1.5px' }}>
                STEP 3
              </div>
              <div style={{ color: '#ffffff', fontWeight: 700, fontSize: '20px', marginBottom: '10px' }}>
                {t('Master', '掌握')}
              </div>
              <div style={{ color: 'rgba(255,255,255,0.65)', fontSize: '14px', lineHeight: 1.6 }}>
                {t('Study notes + ask questions anytime', '阅读笔记，随时提问')}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* What You Get Section */}
      <section style={{ padding: '30px 24px' }}>
        <div style={{ maxWidth: '750px', margin: '0 auto' }}>
          <h2 style={{
            fontSize: '28px',
            fontWeight: 700,
            textAlign: 'center',
            marginBottom: '32px',
            color: '#ffffff',
          }}>
            {t('What You Actually Get', '你将获得什么')}
          </h2>

          <div className="feature-grid" style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(2, 1fr)',
            gap: '16px',
          }}>
            {[
              {
                title: t('Bilingual Notes', '双语笔记'),
                desc: t('Chinese explanations with English terms — perfect for exams', '中文解释保留英文术语——完美应对考试'),
              },
              {
                title: t('Real Examples', '真实案例'),
                desc: t('Complex concepts explained with everyday analogies', '用生活类比解释复杂概念'),
              },
              {
                title: t('24/7 Q&A', '全天问答'),
                desc: t("Stuck on something? Ask anytime, get instant answers", '有疑问？随时提问，即刻解答'),
              },
              {
                title: t('Original Slides', '原始课件'),
                desc: t('View notes side-by-side with your original slides', '笔记与原课件对照查看'),
              },
            ].map((item, i) => (
              <div key={i} style={{
                padding: '20px',
                backgroundColor: 'rgba(255, 255, 255, 0.04)',
                borderRadius: '10px',
                border: '1px solid rgba(255, 255, 255, 0.08)',
              }}>
                <div style={{ color: '#fbbf24', fontWeight: 700, fontSize: '15px', marginBottom: '6px' }}>
                  {item.title}
                </div>
                <div style={{ color: 'rgba(255, 255, 255, 0.6)', fontSize: '14px', lineHeight: 1.5 }}>
                  {item.desc}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section style={{ padding: '30px 24px 40px' }}>
        <div style={{ maxWidth: '550px', margin: '0 auto' }}>
          <h2 style={{
            fontSize: '28px',
            fontWeight: 700,
            textAlign: 'center',
            marginBottom: '8px',
            color: '#ffffff',
          }}>
            {t('Simple Pricing', '简单定价')}
          </h2>
          <p style={{
            textAlign: 'center',
            color: 'rgba(255, 255, 255, 0.5)',
            marginBottom: '24px',
            fontSize: '15px',
          }}>
            {t('Start free. Pay only when you need more.', '免费开始，按需付费。')}
          </p>

          {/* Pricing Rows */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {/* Free Trial */}
            <div className="pricing-row" style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '18px 22px',
              backgroundColor: 'rgba(34, 197, 94, 0.08)',
              borderRadius: '10px',
              border: '1px solid rgba(34, 197, 94, 0.2)',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                <span style={{ color: '#22c55e', fontSize: '11px', fontWeight: 700, letterSpacing: '0.5px' }}>
                  {t('START HERE', '从这开始')}
                </span>
                <span style={{ color: '#ffffff', fontWeight: 600, fontSize: '16px' }}>
                  {t('Free Trial', '免费试用')}
                </span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <span style={{ color: '#ffffff', fontWeight: 700, fontSize: '20px' }}>
                  30 {t('pages', '页')}
                </span>
                {!isAuthenticated && (
                  <Link href="/register" style={{
                    padding: '10px 20px',
                    backgroundColor: 'rgba(34, 197, 94, 0.15)',
                    border: '1px solid rgba(34, 197, 94, 0.35)',
                    color: '#22c55e',
                    textDecoration: 'none',
                    borderRadius: '8px',
                    fontWeight: 700,
                    fontSize: '14px',
                  }}>
                    {t('Start Free', '免费开始')}
                  </Link>
                )}
              </div>
            </div>

            {/* Paid */}
            <div className="pricing-row" style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '18px 22px',
              backgroundColor: 'rgba(251, 191, 36, 0.08)',
              borderRadius: '10px',
              border: '1px solid rgba(251, 191, 36, 0.2)',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
                <span style={{ color: '#fbbf24', fontSize: '11px', fontWeight: 700, letterSpacing: '0.5px' }}>
                  {t('NEED MORE', '需要更多')}
                </span>
                <span style={{ color: '#ffffff', fontWeight: 600, fontSize: '16px' }}>
                  {t('Page Pack', '页面包')}
                </span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <span style={{ color: '#fbbf24', fontWeight: 700, fontSize: '20px' }}>
                  ¥39.9 <span style={{ fontSize: '14px', fontWeight: 500, color: 'rgba(255,255,255,0.5)' }}>/ 100{t('pages', '页')}</span>
                </span>
                <Link href="/pricing" style={{
                  padding: '10px 20px',
                  background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
                  color: '#1e293b',
                  textDecoration: 'none',
                  borderRadius: '8px',
                  fontWeight: 700,
                  fontSize: '14px',
                }}>
                  {t('Buy', '购买')}
                </Link>
              </div>
            </div>
          </div>

          <p style={{
            textAlign: 'center',
            color: 'rgba(255, 255, 255, 0.45)',
            marginTop: '16px',
            fontSize: '13px',
          }}>
            {t('Pages never expire · Q&A always free · Works with any subject', '页面永不过期 · 问答永久免费 · 适用任何学科')}
          </p>
        </div>
      </section>

      {/* Final CTA */}
      {!isAuthenticated && (
        <section style={{ padding: '40px 24px', textAlign: 'center' }}>
          <div style={{
            maxWidth: '500px',
            margin: '0 auto',
            padding: '40px 32px',
            backgroundColor: 'rgba(251, 191, 36, 0.08)',
            border: '1px solid rgba(251, 191, 36, 0.2)',
            borderRadius: '16px',
          }}>
            <h2 style={{ fontSize: '26px', fontWeight: 700, color: '#ffffff', marginBottom: '12px' }}>
              {t('Stop Struggling with Slides', '别再为课件发愁了')}
            </h2>
            <p style={{ color: 'rgba(255, 255, 255, 0.65)', marginBottom: '24px', fontSize: '15px', lineHeight: 1.6 }}>
              {t('Join thousands of students who finally understand their lectures.', '加入成千上万终于看懂课件的同学。')}
            </p>
            <Link href="/register" style={{
              display: 'inline-block',
              padding: '14px 32px',
              background: 'linear-gradient(135deg, #fbbf24, #f59e0b)',
              color: '#1e293b',
              textDecoration: 'none',
              borderRadius: '10px',
              fontWeight: 700,
              fontSize: '15px',
            }}>
              {t('Get 30 Free Pages', '获取30页免费额度')}
            </Link>
          </div>
        </section>
      )}

      {/* Service Hours Banner */}
      <section style={{
        padding: '24px',
        margin: '0 24px 0',
      }}>
        <div style={{
          maxWidth: '700px',
          margin: '0 auto',
          padding: '20px 24px',
          backgroundColor: 'rgba(59, 130, 246, 0.08)',
          border: '1px solid rgba(59, 130, 246, 0.2)',
          borderRadius: '12px',
          display: 'flex',
          gap: '16px',
          alignItems: 'flex-start',
        }}>
          <div style={{ fontSize: '24px', flexShrink: 0, lineHeight: 1 }}>🕐</div>
          <div>
            <div style={{ color: '#60a5fa', fontSize: '15px', fontWeight: 700, marginBottom: '6px' }}>
              {t('Top-Up Service Hours (Hong Kong Team)', '充值服务时间（香港团队）')}
            </div>
            <div style={{ color: 'rgba(255, 255, 255, 0.7)', fontSize: '14px', lineHeight: 1.7 }}>
              {t(
                'Orders placed between 8:00 AM – 8:00 PM (Hong Kong time, GMT+8) will be processed immediately. Orders outside this window will be processed the next day.',
                '每日 8:00 – 20:00（香港时间 GMT+8）期间的订单即时处理，其他时间的订单将在次日处理。'
              )}
            </div>
            <div style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '13px', marginTop: '8px' }}>
              {t('Questions? Email us: ', '有问题请联系: ')}
              <a href="mailto:lyzgyh97@gmail.com" style={{ color: '#60a5fa', textDecoration: 'none' }}>lyzgyh97@gmail.com</a>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer style={{
        padding: '28px 24px',
        borderTop: '1px solid rgba(255, 255, 255, 0.06)',
        textAlign: 'center',
      }}>
        <div style={{ fontWeight: 700, color: '#fbbf24', marginBottom: '6px', fontSize: '15px' }}>
          Magic Learning
        </div>
        <div style={{ fontSize: '12px', color: 'rgba(255, 255, 255, 0.4)' }}>
          © 2025 · <a href="mailto:lyzgyh97@gmail.com" style={{ color: 'rgba(255, 255, 255, 0.4)' }}>lyzgyh97@gmail.com</a>
        </div>
      </footer>

      <style>{`
        @media (max-width: 640px) {
          h1 { font-size: 32px !important; }
          h2 { font-size: 22px !important; }
          .hero-cta a { width: 100%; text-align: center; padding: 14px 24px !important; }
          .hero-cta { flex-direction: column; align-items: stretch; }
          .feature-grid { grid-template-columns: 1fr !important; }
          .step-arrow { display: none !important; }
          .pricing-row { flex-direction: column !important; gap: 12px !important; align-items: flex-start !important; }
          .pricing-row > div:last-child { width: 100%; justify-content: space-between; }
        }
      `}</style>
    </div>
  );
}
