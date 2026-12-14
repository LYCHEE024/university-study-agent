// Prevent duplicate panels
if (document.getElementById('xhs-collector-panel')) {
  document.getElementById('xhs-collector-panel').remove();
  document.getElementById('xhs-collector-overlay').remove();
} else {
  injectPanel();
}

function injectPanel() {
  // ── Helpers ──────────────────────────────────────────────
  function q(sel) { return document.querySelector(sel); }
  function qa(sel) { return Array.from(document.querySelectorAll(sel)); }
  function txt(sel) { const el = q(sel); return el ? el.innerText.trim() : ''; }

  // ── Extract title ─────────────────────────────────────────
  const title =
    txt('#detail-title') ||
    txt('[class*="title"]') ||
    txt('h1') || '';

  // ── Extract body ──────────────────────────────────────────
  const descEl =
    q('#detail-desc') ||
    q('[class*="desc"]') ||
    q('[class*="content"]');
  const body = descEl ? descEl.innerText.trim() : '';

  // ── Extract hashtags ──────────────────────────────────────
  const tags = qa('a[href*="/search_result"]')
    .map(a => a.innerText.trim())
    .filter(Boolean);
  const tagLine = tags.join(' ');

  // ── Extract images ────────────────────────────────────────
  const seen = new Set();
  const imgs = qa(
    '.swiper-slide img, [class*="slide"] img, [class*="image-container"] img, img[src*="xhscdn"], img[src*="sns-webpic"]'
  )
    .map(img => (img.src || img.dataset.src || '').split('!')[0])
    .filter(src => {
      if (!src || !src.startsWith('http') || seen.has(src)) return false;
      seen.add(src);
      return true;
    });

  // ── Extract stats ─────────────────────────────────────────
  const likes    = txt('[class*="like"] [class*="count"]')    || txt('.like-wrapper .count')    || '';
  const collects = txt('[class*="collect"] [class*="count"]') || txt('.collect-wrapper .count') || '';
  const comments = txt('[class*="comment"] [class*="count"]') || txt('.comment-wrapper .count') || '';

  // ── Clipboard text ────────────────────────────────────────
  const clipText =
    `【标题】\n${title}\n\n` +
    `【正文】\n${body}\n\n` +
    `【标签】\n${tagLine}\n\n` +
    `【数据】\n👍 ${likes}  🔖 ${collects}  💬 ${comments}\n\n` +
    `【图片链接】\n${imgs.join('\n')}`;

  // ── Build UI ──────────────────────────────────────────────
  const overlay = document.createElement('div');
  overlay.id = 'xhs-collector-overlay';
  overlay.style.cssText = `
    position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:2147483646;
  `;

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

  const dlBtn = imgs.length ? `
    <button id="xhs-dl" style="width:100%;padding:11px;background:#222;color:#fff;border:none;border-radius:8px;font-size:14px;font-weight:bold;cursor:pointer;margin-bottom:10px;">
      ⬇️ 一键下载全部图片（${imgs.length}张）
    </button>` : '';

  panel.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;">
      <span style="font-size:16px;font-weight:bold;">📋 帖子采集结果</span>
      <button id="xhs-close" style="background:none;border:none;font-size:20px;cursor:pointer;color:#999;line-height:1;">✕</button>
    </div>
    ${row('标题', title)}
    ${row('正文', body)}
    ${row('标签', tagLine)}
    ${row('数据', `👍 ${likes}  🔖 ${collects}  💬 ${comments}`)}
    ${imgSection}
    ${dlBtn}
    <button id="xhs-copy" style="width:100%;padding:11px;background:#ff2442;color:#fff;border:none;border-radius:8px;font-size:14px;font-weight:bold;cursor:pointer;">
      复制全部文案
    </button>
  `;

  document.body.appendChild(overlay);
  document.body.appendChild(panel);

  // ── Close ─────────────────────────────────────────────────
  function close() { overlay.remove(); panel.remove(); }
  document.getElementById('xhs-close').onclick = close;
  overlay.onclick = close;

  // ── Download all images ───────────────────────────────────
  if (imgs.length) {
    document.getElementById('xhs-dl').onclick = function () {
      const btn = this;
      btn.textContent = `⏳ 下载中...`;
      btn.disabled = true;
      chrome.runtime.sendMessage(
        { action: 'downloadImages', urls: imgs, title },
        (res) => {
          btn.textContent = `✅ 已发送 ${res?.count || imgs.length} 张到下载文件夹`;
        }
      );
    };
  }

  // ── Copy text ─────────────────────────────────────────────
  document.getElementById('xhs-copy').onclick = function () {
    const btn = this;
    navigator.clipboard.writeText(clipText).then(() => {
      btn.textContent = '✅ 已复制！';
      setTimeout(() => { btn.textContent = '复制全部文案'; }, 2000);
    });
  };
}
