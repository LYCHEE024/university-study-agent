// Toggle panel — click again to close
if (document.getElementById('xhs-collector-panel')) {
  document.getElementById('xhs-collector-panel').remove();
  document.getElementById('xhs-collector-overlay').remove();
} else {
  injectPanel();
}

function injectPanel() {
  function q(sel) { return document.querySelector(sel); }
  function qa(sel) { return Array.from(document.querySelectorAll(sel)); }
  function txt(sel) { const el = q(sel); return el ? el.innerText.trim() : ''; }

  // ── Extract ───────────────────────────────────────────────
  const title = txt('#detail-title') || txt('[class*="title"]') || txt('h1') || '';

  const descEl = q('#detail-desc') || q('[class*="desc"]') || q('[class*="content"]');
  const body = descEl ? descEl.innerText.trim() : '';

  const tags = qa('a[href*="/search_result"]').map(a => a.innerText.trim()).filter(Boolean);
  const tagLine = tags.join(' ');

  const seen = new Set();

  function extractSrc(img) {
    return (img.src || img.dataset.src || '').split('!')[0];
  }

  // ── Strategy 1: target images inside the post slideshow/swiper ──
  // XHS renders post images in a swiper carousel. Targeting those directly
  // avoids avatar images regardless of CDN URL patterns.
  const slideSels = [
    '[class*="swiper-slide"]',
    '[class*="slide-item"]',
    '[class*="note-slide"]',
    '[class*="image-slide"]',
    '[class*="slides-content"]',
  ];
  let imgs = [];
  for (const sel of slideSels) {
    const slides = qa(sel).filter(el =>
      !el.closest('[class*="avatar"], [class*="comment"], [class*="user-info"]')
    );
    if (!slides.length) continue;
    slides.forEach(slide => {
      const img = slide.querySelector('img');
      if (!img) return;
      const src = extractSrc(img);
      if (!src || !src.startsWith('http') || seen.has(src)) return;
      seen.add(src);
      imgs.push(src);
    });
    if (imgs.length) break;  // found images in this container
  }

  // ── Strategy 2: fallback — URL-based filter ───────────────────────────────
  // XHS CDN subdomains:
  //   sns-webpic-qc.xhscdn.com  → post content images  ✓
  //   sns-avatar-qc.xhscdn.com  → user avatars          ✗
  if (!imgs.length) {
    imgs = qa('img')
      .filter(img => {
        const src = extractSrc(img);
        if (!src.includes('sns-webpic') && !src.includes('ci.xiaohongshu.com')) return false;
        if (src.includes('avatar')) return false;
        if (img.closest('[class*="avatar"], [class*="user-info"], [class*="author"], [class*="follow"], [class*="comment"]')) return false;
        const w = img.naturalWidth || img.width || 0;
        const h = img.naturalHeight || img.height || 0;
        if (w < 300 || h < 300) return false;
        return true;
      })
      .map(extractSrc)
      .filter(src => {
        if (!src || !src.startsWith('http') || seen.has(src)) return false;
        seen.add(src); return true;
      });
  }

  const likes    = txt('[class*="like"] [class*="count"]')    || txt('.like-wrapper .count')    || '';
  const collects = txt('[class*="collect"] [class*="count"]') || txt('.collect-wrapper .count') || '';
  const comments = txt('[class*="comment"] [class*="count"]') || txt('.comment-wrapper .count') || '';
  const url      = location.href;

  const clipText =
    `【标题】\n${title}\n\n【正文】\n${body}\n\n【标签】\n${tagLine}\n\n` +
    `【数据】\n👍 ${likes}  🔖 ${collects}  💬 ${comments}\n\n【链接】\n${url}`;

  // ── UI ────────────────────────────────────────────────────
  const overlay = document.createElement('div');
  overlay.id = 'xhs-collector-overlay';
  overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:2147483646;';

  const panel = document.createElement('div');
  panel.id = 'xhs-collector-panel';
  panel.style.cssText = `
    position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);
    width:500px;max-width:94vw;max-height:82vh;overflow-y:auto;
    background:#fff;border-radius:16px;padding:22px;
    z-index:2147483647;font-family:-apple-system,sans-serif;
    box-shadow:0 10px 48px rgba(0,0,0,.25);
  `;

  function row(label, val) {
    if (!val) return '';
    return `<div style="margin-bottom:14px">
      <div style="font-size:11px;color:#aaa;margin-bottom:3px;">${label}</div>
      <div style="font-size:14px;color:#222;line-height:1.7;white-space:pre-wrap;word-break:break-all;">${val}</div>
    </div>`;
  }

  const thumbs = imgs.map(u =>
    `<img src="${u}" style="width:70px;height:70px;object-fit:cover;border-radius:6px;border:1px solid #eee;margin:3px;" onerror="this.style.display='none'"/>`
  ).join('');

  const imgSection = imgs.length ? `
    <div style="margin-bottom:14px">
      <div style="font-size:11px;color:#aaa;margin-bottom:6px;">图片预览（${imgs.length}张）</div>
      <div>${thumbs}</div>
    </div>` : '';

  const dlBtn = '';

  panel.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
      <span style="font-size:16px;font-weight:bold;">📋 帖子采集</span>
      <button id="xhs-close" style="background:none;border:none;font-size:20px;cursor:pointer;color:#999;">✕</button>
    </div>
    ${row('标题', title)}
    ${row('正文', body)}
    ${row('标签', tagLine)}
    ${row('数据', `👍 ${likes}  🔖 ${collects}  💬 ${comments}`)}
    ${imgSection}
    ${dlBtn}
    <button id="xhs-save" style="width:100%;padding:12px;background:#ff2442;color:#fff;border:none;border-radius:8px;font-size:15px;font-weight:bold;cursor:pointer;margin-bottom:8px;">
      💾 保存到数据库
    </button>
    <div style="display:flex;gap:8px;">
      <button id="xhs-copy" style="flex:1;padding:10px;background:#f5f5f5;color:#222;border:none;border-radius:8px;font-size:13px;font-weight:bold;cursor:pointer;">
        复制文案
      </button>
      <button id="xhs-opendb" style="flex:1;padding:10px;background:#f5f5f5;color:#222;border:none;border-radius:8px;font-size:13px;font-weight:bold;cursor:pointer;">
        打开数据库 →
      </button>
    </div>
  `;

  document.body.appendChild(overlay);
  document.body.appendChild(panel);

  function close() { overlay.remove(); panel.remove(); }
  document.getElementById('xhs-close').onclick = close;
  overlay.onclick = close;

  // ── Save to database (background fetches images) ─────────
  document.getElementById('xhs-save').onclick = function () {
    const btn = this;
    btn.textContent = '⏳ 保存中...';
    btn.disabled = true;
    const postData = {
      id: Date.now().toString(),
      savedAt: new Date().toISOString(),
      url, title, body, tags, tagLine,
      likes, collects, comments, images: imgs
    };
    chrome.runtime.sendMessage({ action: 'savePost', data: postData }, (res) => {
      if (res?.ok) {
        btn.textContent = `✅ 已保存！图片后台加载中…`;
      } else {
        btn.textContent = '❌ 保存失败';
        btn.disabled = false;
      }
    });
  };

  // ── Open database ─────────────────────────────────────────
  document.getElementById('xhs-opendb').onclick = function () {
    chrome.runtime.sendMessage({ action: 'openDatabase' });
  };

  // ── Copy text ─────────────────────────────────────────────
  document.getElementById('xhs-copy').onclick = function () {
    navigator.clipboard.writeText(clipText).then(() => {
      this.textContent = '✅ 已复制';
      setTimeout(() => { this.textContent = '复制文案'; }, 2000);
    });
  };
}

